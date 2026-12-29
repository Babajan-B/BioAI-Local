"""Optional experimental adapter for the installed Magnitude HTTP service.

The workstation never installs Magnitude or downloads its models implicitly.
Only IDs representing local weights from the loopback catalog are selectable.
"""
import hashlib
import os
import re

BASE = "http://127.0.0.1:10100/inference/v1"
PREFIX = "mag-"
PROFILE_PATTERN = r"mag-[0-9a-f]{24}"


def enabled():
    return os.getenv("BIOAI_ENABLE_MAGNITUDE") == "1"


def profile_id(model_id):
    return PREFIX + hashlib.sha256(model_id.encode()).hexdigest()[:24]


def local_id(model_id):
    # Reject generic/hosted aliases and remote URLs. Exact IDs are still checked
    # against the installed runtime's catalog on every request.
    return isinstance(model_id, str) and len(model_id) <= 1024 and bool(
        re.fullmatch(r"hf:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/[A-Za-z0-9_./+~-]+\.gguf", model_id, re.I)
        or re.fullmatch(r"local:[A-Za-z0-9_.+~ -]+:[0-9a-f]{6,128}", model_id, re.I)
    ) and ".." not in model_id


def positive_int(value):
    return value if type(value) is int and value > 0 else None


def discover(http_json):
    if not enabled():
        return {}
    data = http_json(BASE + "/models", timeout=3)
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise ValueError("Unexpected Magnitude model catalog.")
    models = {}
    for row in data["data"]:
        if not isinstance(row, dict):
            continue
        model_id = row.get("id")
        if not local_id(model_id) or any(row.get(key) for key in ("remote_host", "remote_model", "hosted", "cloud")):
            continue
        stem = model_id.split("/")[-1].removesuffix(".gguf") if model_id.startswith("hf:") else model_id.split(":")[1]
        pid = profile_id(model_id)
        name = row.get("name")
        provider = row.get("top_provider")
        provider = provider if isinstance(provider, dict) else {}
        params = row.get("supported_parameters")
        params = params if isinstance(params, list) else []
        structured_output = "response_format" in params and "structured_outputs" in params
        reasoning = row.get("reasoning")
        reasoning = reasoning if isinstance(reasoning, dict) else {}
        efforts = reasoning.get("supported_efforts")
        code_reasoning_none = ("reasoning_effort" in params and isinstance(efforts,list)
                               and "none" in efforts and not reasoning.get("mandatory"))
        context = positive_int(row.get("context_length")) or positive_int(provider.get("context_length"))
        max_completion = positive_int(provider.get("max_completion_tokens"))
        models[pid] = {"id": pid, "engine": "magnitude", "model": model_id, "label": name if isinstance(name, str) and name.strip() else stem,
                       "role": "Experimental local Magnitude model", "context": context, "installed": True,
                       "max_completion": max_completion, "structured_output": structured_output,
                       "code_reasoning_none": code_reasoning_none,
                       "actual_bytes": None, "digest": None,
                       "validation": "Discovered; live benchmarking pending"}
    return models


def complete(http_json, payload, timeout):
    # Use the documented API; enable schema output only when the live catalog
    # advertises support. Independently validate all generated scripts.
    req = {"model": payload["model"], "messages": payload["messages"],
           "max_tokens": payload["options"]["num_predict"], "stream": False}
    if payload.get("magnitude_structured_output") and "format" in payload:
        req["response_format"] = {"type": "json_schema", "json_schema": {
            "name": "bioai_code", "strict": True, "schema": payload["format"]}}
        if payload.get("magnitude_code_reasoning_none"):
            req["reasoning_effort"] = "none"
    result = http_json(BASE + "/chat/completions", req, timeout=timeout)
    try:
        choice = result["choices"][0]
        message = choice["message"]
        content = message["content"]
        if message.get("tool_calls") or choice.get("finish_reason") == "tool_calls" or (
            isinstance(content, str) and re.search(r"<\s*(?:tool_call|function(?:=|\b))", content, re.I)
        ):
            raise ValueError("Magnitude attempted to call a tool. BioAI-Local never executes model-generated tool calls. Try a different prompt or model.")
        if content is None and choice.get("finish_reason") == "length":
            content = ""
        if not isinstance(content, str):
            raise TypeError
    except (KeyError, IndexError, TypeError):
        raise ValueError("Magnitude did not return a final text response.") from None
    usage = result.get("usage") or {}
    count = usage.get("completion_tokens")
    if not isinstance(count, int) or count < 0:
        count = None
    return {"message": {"content": content}, "done_reason": choice.get("finish_reason"),
            "eval_count": count or 0, "eval_duration": 0,
            "token_count_available": count is not None}
