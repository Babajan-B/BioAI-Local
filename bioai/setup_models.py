"""Hardware-aware, allowlisted local model provisioning (no inference during download)."""
import ctypes
import json
import re
from functools import lru_cache
import os
import platform
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

from . import core

GIB = 1024**3
GB = 10**9
RESERVE = 5 * GB
STARTER = ("lite", "spark", "pro", "hpc")
# Optional candidates are never silently downloaded; their integration is unbenchmarked.
ORDER = ("lite", "spark", "pro", "hpc", "lfm3", "qwen35-4b", "qwen35-9b", "gemma4-12b", "qwen4")

@lru_cache(maxsize=1)
def physical_memory():
    try:
        if sys.platform == "darwin":
            try:
                return int(subprocess.check_output(["/usr/sbin/sysctl", "-n", "hw.memsize"], stderr=subprocess.DEVNULL, timeout=3))
            except (OSError, ValueError, subprocess.SubprocessError):
                # Some sandboxed macOS sessions restrict sysctl. Extract only RAM;
                # never expose the serial number, UUID or other profiler fields.
                data=json.loads(subprocess.check_output(["/usr/sbin/system_profiler","SPHardwareDataType","-json"],stderr=subprocess.DEVNULL,timeout=5))
                value=data["SPHardwareDataType"][0]["physical_memory"]
                match=re.fullmatch(r"([0-9.]+)\s*(GB|TB)",value,re.I)
                return int(float(match[1])*GIB*(1024 if match[2].upper()=="TB" else 1)) if match else None
        if sys.platform == "win32":
            class MemoryStatus(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [(n, ctypes.c_uint64) for n in ("total","available","page_total","page_available","virtual_total","virtual_available","extended")]
            value = MemoryStatus()
            value.length = ctypes.sizeof(value)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
                return int(value.total)
            return None
        return int(os.sysconf("SC_PHYS_PAGES")) * int(os.sysconf("SC_PAGE_SIZE"))
    except (OSError, ValueError, AttributeError, KeyError, IndexError, TypeError, subprocess.SubprocessError):
        return None

def model_dir():
    return Path(os.environ.get("OLLAMA_MODELS", str(Path.cwd()/".local"/"models"))).expanduser().resolve()

def hardware(path=None):
    path = Path(path or model_dir())
    while not path.exists() and path != path.parent:
        path = path.parent
    memory = physical_memory()
    machine = platform.machine()
    system = platform.system()
    return {"os":system, "architecture":machine, "ram_gib":round(memory/GIB,1) if memory else None,
            "free_disk_gb":round(shutil.disk_usage(path).free/GB,2),
            "acceleration_hint":"Apple Silicon unified memory; Metal availability depends on Ollama" if system=="Darwin" and machine in ("arm64","aarch64") else "CPU/GPU offload depends on Ollama, GPU drivers and VRAM; not measured"}

def model_plan(hw, installed, expanded=False):
    """Conservative capacity estimate, with explicit headroom and no deletion."""
    remaining = int(hw["free_disk_gb"] * GB) - RESERVE
    rows = []
    for key in ORDER:
        p = core.PROFILES[key]
        present = core.is_local_weight(installed.get(p["model"]))
        # Upper estimates include margin for registry/quantization changes and download staging.
        estimate = p["weights_gb"]
        required = int(estimate * GB * 1.25) if estimate else None
        ram_ok = hw["ram_gib"] is not None and hw["ram_gib"] >= p["ram_gb"]
        eligible = ram_ok and required is not None and required <= remaining
        selected = not present and eligible and (key in STARTER or expanded)
        if selected:
            remaining -= required
        reason = ("Installed" if present else "Memory not detected" if hw["ram_gib"] is None else
                  "Above recommended memory tier" if not ram_ok else "Insufficient disk headroom" if not eligible else
                  "Recommended download" if selected else "Optional candidate; review upstream terms")
        rows.append({"id":key,"model":p["model"],"label":p["label"],"installed":present,
                     "ram_gib":p["ram_gb"],"download_gb":estimate,"required_disk_gb":round(required/GB,2) if required else None,
                     "compatible":ram_ok,"selected":selected,"reason":reason})
    return {"hardware":hw,"models":rows,"selected":[r["id"] for r in rows if r["selected"]],
            "estimated_download_gb":round(sum(r["download_gb"] for r in rows if r["selected"]),2),
            "reserved_disk_gb":5}

def project_root():
    return Path.cwd().resolve()

def dedicated_env(root):
    root = Path(root)
    local = root/".local"
    for name in ("ollama-home","models","data","matplotlib"):
        (local/name).mkdir(parents=True,exist_ok=True)
    port = int(os.environ.get("BIOAI_OLLAMA_PORT","11435"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid dedicated Ollama port.")
    env = dict(os.environ, OLLAMA_MODELS=str(local/"models"), OLLAMA_NO_CLOUD="1",
               OLLAMA_HOST=f"127.0.0.1:{port}", BIOAI_OLLAMA_PORT=str(port),
               BIOAI_DATA_DIR=str(local/"data"), MPLCONFIGDIR=str(local/"matplotlib"))
    # Ollama uses HOME on Unix; use an isolated profile on Windows too.
    env["HOME"] = str(local/"ollama-home")
    if sys.platform=="win32":
        env["USERPROFILE"] = str(local/"ollama-home")
    return env, f"http://127.0.0.1:{port}"

def discover(url):
    return {m["name"]:m for m in core.http_json(url+"/api/tags",timeout=3).get("models",[])}

@contextmanager
def dedicated_server(root):
    env,url=dedicated_env(root)
    executable=shutil.which("ollama")
    if not executable:
        raise RuntimeError("Ollama is required for model downloads. Install it from https://ollama.com/download, then rerun setup. Non-AI modules remain usable.")
    try:
        discover(url)
    except (OSError,ValueError):
        pass
    else:
        raise RuntimeError("The dedicated Ollama port is already in use. Stop the BioAI-Local launcher before provisioning; no existing server was stopped.")
    with open(Path(root)/".local"/"ollama.log","ab") as log:
        server=subprocess.Popen([executable,"serve"],env=env,stdout=log,stderr=log)
        try:
            for _ in range(30):
                if server.poll() is not None:
                    raise RuntimeError("Ollama startup failed; see .local/ollama.log.")
                try:
                    discover(url)
                    break
                except (OSError,ValueError):
                    time.sleep(1)
            else:
                raise RuntimeError("Ollama startup timed out; see .local/ollama.log.")
            yield env,url,executable
        finally:
            if server.poll() is None:
                server.terminate()
                try: server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()

def provision(root, expanded=False, dry_run=False, only=None):
    import json
    path=Path(root)/".local"/"models"
    hw=hardware(path)
    if dry_run:
        try:
            existing=discover("http://127.0.0.1:"+str(int(os.getenv("BIOAI_OLLAMA_PORT","11435"))))
        except (OSError,ValueError):
            existing={}
        print(json.dumps(model_plan(hw,existing,expanded),indent=2))
        return
    with dedicated_server(root) as (env,url,exe):
        installed=discover(url)
        plan=model_plan(hw,installed,expanded)
        if only:
            if only not in core.PROFILES:
                raise ValueError("Unknown model profile.")
            # Individual selection is explicit; do not charge other planned downloads against it.
            row=next(r for r in model_plan(hw,installed,False)["models"] if r["id"]==only)
            if row["installed"]:
                print(row["label"]+" already installed."); return
            if not row["compatible"] or row["required_disk_gb"] is None or hw["free_disk_gb"] < row["required_disk_gb"]+5:
                raise RuntimeError("Model exceeds the recommended memory or available disk capacity.")
            plan={"selected":[only],"estimated_download_gb":row["download_gb"],"hardware":hw}
        print(json.dumps(plan,indent=2),flush=True)
        if not plan["selected"]:
            print("No additional models selected. Check hardware and disk recommendations.")
            return
        failed=[]
        for key in plan["selected"]:
            p=core.PROFILES[key]
            # Re-evaluate real free disk immediately before each download.
            if hardware(path)["free_disk_gb"] < p["weights_gb"]*1.25+5:
                print("Skipped "+p["label"]+": insufficient disk headroom.",flush=True)
                failed.append(key);continue
            print("Downloading "+p["label"]+" via Ollama...",flush=True)
            result=subprocess.run([exe,"pull",p["model"]],env=env,check=False)
            if result.returncode or not core.is_local_weight(discover(url).get(p["model"])):
                failed.append(key)
                print("Download failed or local weights could not be verified: "+p["label"],flush=True)
            else:
                print("Installed "+p["label"],flush=True)
        if failed:
            raise RuntimeError("Some models were skipped or failed: "+", ".join(failed)+". Rerun setup when ready.")

def launch(root,port=8765):
    with dedicated_server(root) as (env,url,exe):
        return subprocess.run([sys.executable,"-m","bioai.cli","serve","--port",str(port)],env=env,check=False).returncode
