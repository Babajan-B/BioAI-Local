# BioAI-Local

[![License: MIT](https://img.shields.io/badge/License-MIT-087e82.svg)](LICENSE)

**A local-first AI research workstation for bioinformatics and biomedical research.**

BioAI-Local integrates local language models with scientific literature retrieval, document evidence, reproducible code drafting, deterministic sequence analysis and scientific visualization in one browser-based workstation. It is designed for researchers who want to evaluate AI on their own computers without sending research inputs to cloud LLMs.

## Development preview: hybrid inference

The v0.4.0 development preview adds experimental support for Magnitude alongside Ollama. See the [hybrid inference setup and validation guide](docs/HYBRID-INFERENCE.md). This is not part of the public v0.3.0 release.

## How it works

![Animated BioAI-Local research workflow](bioai/static/workflow-wide.webp)

The animated homepage illustrates four paths from input to output. All results require researcher review. The Model Manager identifies installed models and gives hardware-aware download recommendations.

| Module | What it does | Output |
|---|---|---|
| Research assistant | Ask questions through a selected local LLM | Formatted responses and runtime metrics |
| Literature search | Retrieve public PubMed records | PMID, title, abstract and local abstract saving |
| Document RAG | Lexical BM25 retrieval over local PDF, TXT, Markdown and CSV | Evidence passages and locally generated answers |
| Code Studio | Draft Python, R and Bash scripts | Downloadable drafts, Python syntax checks, review warnings |
| Sequence analysis | Deterministic DNA FASTA summaries and VCF ALT counts | GC content, lengths, ambiguous bases, variant counts, JSON |
| Scientific charts | Plot numerical CSV data | Bar, line and scatter charts, downloadable PNG |
| Model manager | Detect weights, recommend models, compare responses sequentially | Model identifiers, digests, latency and token throughput |

The application does not execute generated scripts or carry out clinical diagnosis, variant pathogenicity classification, raw-read pipelines, medical image interpretation or generative illustration. RAG currently uses BM25, not vector embeddings. Image-capable LLMs are used for text only in this release.

## Install on your own computer

### Prerequisites

- Python 3.11–3.13.
- [Ollama](https://ollama.com/download) installed from the official provider and available on your PATH. An existing runtime on the normal port 11434 can coexist with the isolated workstation, but avoid simultaneous inference.
- macOS Apple Silicon, Windows or Linux. A MacBook Pro with 18 GB unified memory is the primary pilot device. Larger machines can use larger models; CPU-only inference may be slow.
- Internet for dependency installation and model downloads. Allow approximately 20 GB of free disk for a fresh 16–18 GiB starter setup, including download margin and storage reserve.

### macOS / Linux

Download or clone this repository and open Terminal in its root folder.

```bash
bash scripts/install.sh
.venv/bin/bioai workstation
```

Open **http://127.0.0.1:8765/**. The installer creates a Python environment and, when Ollama is available, automatically provisions the recommended starter models. If Ollama is not installed yet, install it and run `.venv/bin/bioai setup-models` before launching.

### Windows (PowerShell)

```powershell
.\scripts\install.ps1
.\.venv\Scripts\bioai.exe workstation
```

If PowerShell blocks scripts, use the following instead of changing global execution policy:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\bioai.exe setup-models
.\.venv\Scripts\bioai.exe workstation
```

Open the same local URL. Windows and Linux launch compatibility is implemented; Windows end-to-end validation remains pending.

### Custom model setup

Stop the workstation before installing additional weights. These commands use the project-local Ollama model directory, not a separate desktop runtime.

```bash
.venv/bin/bioai setup-models --dry-run         # View capacity recommendations without downloading
.venv/bin/bioai setup-models                   # Install missing starter models
.venv/bin/bioai setup-models --model qwen35-4b  # Install one compatible candidate
.venv/bin/bioai setup-models --all-compatible  # Opt in to compatible optional candidates
```

Use the corresponding `.\.venv\Scripts\bioai.exe` command on Windows. Review optional model licenses and terms before downloading. Existing verified local weights are reused. Downloads run sequentially, skip incompatible models, retain at least 5 GB of free storage according to estimates and allow 25% additional space for model size variation. Actual registry sizes may change; the application does not delete any user's files automatically.

For installation without models: `bash scripts/install.sh --no-models` or `.\scripts\install.ps1 -NoModels`. Launch the non-LLM tools with `.venv/bin/bioai serve` (Windows: corresponding executable). For an existing manually configured Ollama service, only use a loopback, cloud-disabled runtime.

## Releases and Python packages

[Release v0.3.0 — Research Preview](https://github.com/Babajan-B/BioAI-Local/releases/tag/v0.3.0) · Published 28 December 2026 · MIT License

Choose the full source archive for the complete workstation, or a Python distribution for an existing Python environment.

| Download | Format / size | Purpose |
|---|---|---|
| [Full source ZIP](https://github.com/Babajan-B/BioAI-Local/archive/refs/tags/v0.3.0.zip) | ZIP | Complete workstation, installers, examples and documentation (recommended) |
| [Full source archive](https://github.com/Babajan-B/BioAI-Local/archive/refs/tags/v0.3.0.tar.gz) | TAR.GZ | Alternative full source download |
| [Python wheel](https://github.com/Babajan-B/BioAI-Local/releases/download/v0.3.0/bioai_local-0.3.0-py3-none-any.whl) | WHL · 371 KB | Platform-independent Python application package with bundled web assets |
| [Python source distribution](https://github.com/Babajan-B/BioAI-Local/releases/download/v0.3.0/bioai_local-0.3.0.tar.gz) | TAR.GZ · 380 KB | Build or install the Python package from source |
| [SHA256SUMS](https://github.com/Babajan-B/BioAI-Local/releases/download/v0.3.0/SHA256SUMS) | Text | SHA-256 checksums for verifying Python package downloads |

### Install from a Python package

Create and activate a Python 3.11–3.13 virtual environment in a dedicated project folder. Download a package above, then install it (choose one):

```bash
python -m pip install bioai_local-0.3.0-py3-none-any.whl
# Or install the Python source distribution:
python -m pip install bioai_local-0.3.0.tar.gz
```

Install Ollama separately from its official website, then use:

```bash
bioai setup-models --dry-run
bioai setup-models
bioai workstation
```

Open http://127.0.0.1:8765/. Package dependencies and model weights are downloaded separately. The wheel does not include the example datasets or installer scripts; use the full source archive for those. With no local LLM, use `bioai serve` for deterministic analysis and other non-LLM tools.

### Package validation and distribution

The [release package build](https://github.com/Babajan-B/BioAI-Local/actions/runs/52275777592) completed successfully: both distributions were built, metadata checks passed, the wheel was installed, bundled web assets were checked and the offline benchmark passed. The workflow also generated SHA-256 checksums and attached all three package artifacts to the release.

For local package development, install the build tool with `python -m pip install build` and run `python -m build` from the source directory; output goes to `dist/`. The [package release workflow](.github/workflows/package-release.yml) automates these checks for future releases.

Python packages are hosted as GitHub release assets, not on public PyPI or the GitHub Packages registry. Repository access is required while the repository is private. Model weights, credentials and research data are not bundled.

## Hardware-aware model selection

Available total memory, operating system, architecture and free disk are detected locally. Apple Silicon uses unified memory; dedicated GPU VRAM and real accelerator performance are **not measured** by the setup planner. Recommendations are conservative estimates, not guarantees. Requests are serialized by the workstation; separate runtimes may retain loaded weights. Unload idle models when memory is limited. If memory detection fails, automatic downloads are not attempted.

| Model | Download estimate | Suggested system memory | Automatic starter? | Intended research role |
|---|---:|---:|---|---|
| Qwen3 4B | 2.5 GB | 8 GiB+ | Yes | General scientific questions |
| Spark X2.6 4B Q4 | 3.5 GB | 8 GiB+ | Yes | Compact coding and research candidate |
| Qwen3 8B | 5.2 GB | 16 GiB+ | Yes | More capable reasoning and coding candidate |
| Qwen3 14B | 9.3 GB | 32 GiB+ | Yes | Higher-memory comparison |
| LFM3 1.7B | 1.1 GB | 8 GiB+ | Optional | Structured extraction candidate |
| Qwen3.5 4B | 3.3 GB | 8 GiB+ | Optional | Lightweight alternative |
| Qwen3.5 9B | 6.6 GB | 16 GiB+ | Optional | Research reasoning candidate |
| Gemma 4 12B | 7.7 GB | 24 GiB+ | Optional | Scientific text candidate |
| Qwen4 35B-A3B | 37 GB | 64 GiB+ | Optional | High-memory/HPC candidate |

These are quantized Ollama tags, not necessarily their original full-precision sizes. On a fresh 18 GiB Mac with sufficient disk, the default set is Qwen3 4B, Spark X2.6 4B and Qwen3 8B (about 11.2 GB of weights). For limited disk space the planner reduces the selection. Users can see all candidates in Model Manager, along with installation status, recommendations and setup commands.

Ternary Bonsai, MiniCPM5 and Ornith remain visible as separate-runtime integration candidates. They are not auto-downloaded and are not claimed to work in this MVP. See [model registry, upstream links and licensing](docs/MODELS.md). No model weights are bundled or redistributed. General-purpose LLMs are not clinically validated or proven superior to cloud models.

## Try the workstation

All included examples are synthetic, not patient data.

1. **Research assistant:** ask “Calculate the GC content of ATGCGCGTAA.” Expected result: 50%. The workstation independently computes this value and flags ambiguous or disagreeing model output.
2. **Documents:** upload `examples/research_note.txt`; search “treatment mean” and inspect evidence references.
3. **Sequence analysis:** upload `examples/synthetic.fasta`; verify sequence length, 50% GC for synthetic_A and two ambiguous bases. Upload `examples/synthetic.vcf`; expect three SNVs and one indel.
4. **Code Studio:** request a Python script for FASTA sequence summaries. Inspect the draft, syntax status, assumptions and dependencies before use.
5. **Scientific charts:** paste `examples/synthetic.csv` and choose group/value for a bar chart.
6. **Literature:** search public terms such as “BRCA1 DNA repair review” and inspect original publications.
7. **Model Manager:** compare available models sequentially with the same question. Export JSON for an independent review.

## Architecture and privacy

Browser UI → FastAPI loopback service → local Ollama runtime, SQLite evidence library and deterministic Python analysis. The dedicated launcher binds Ollama to 127.0.0.1:11435 by default and disables cloud features; the browser service binds to 127.0.0.1:8765. Project-local weights, library data, logs and runtime files are in `.local/`, excluded from Git. The launcher stops only the Ollama process it starts.

- Model downloads and public PubMed searches are online operations. Never include identifying information in literature queries.
- Patient documents, prompts and variants are not sent to external LLM services by the application. No clinical use is authorized; obtain institutional data-security approval before using real patient data.
- Document contents are stored locally in SQLite. Application-level encryption is not provided. Use an encrypted drive and restricted account. OS backups, swap, browser history and runtime logs are outside application control.
- The local service is not authenticated. Do not expose it publicly or use it on an untrusted shared machine. Shared HPC operation needs separate administrative approval, isolation and validation.
- Generated text, citations and scripts can be incorrect. Always verify against original evidence and established bioinformatics tools.

## Validation and benchmarking

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/bioai benchmark
# With the dedicated workstation running, use its runtime port:
BIOAI_OLLAMA_PORT=11435 .venv/bin/bioai benchmark --profile pro --live --output benchmark-local.json
```

The offline smoke benchmark tests retrieval and a simple GC calculation. The live benchmark records a model digest, response time, tokens and generation speed for a fixed prompt. These are not scientific accuracy benchmarks.

MacBook Pro pilot: Qwen3 4B, Qwen3 8B and Spark X2.6 4B weights were detected locally; earlier pilots included successful and unsuccessful responses. For example, the earlier single-run GC test showed a truncated 4B response and an incorrect 8B response. These observations do not rank the models. See [validation history](docs/VALIDATION.md), [macOS pilot](docs/MACOS-PILOT.md) and [benchmark plan](docs/BENCHMARK.md). The GitHub Actions test workflow completed successfully for the preceding v0.3.0 commit on its macOS, Linux and Windows Python 3.11/3.12 matrix. Comparative scientific accuracy, live PubMed performance and HPC deployment remain to be validated.

## Research roadmap

- Expand controlled benchmarking on public synthetic and reference bioinformatics datasets.
- Quantify accuracy, latency, throughput, peak resource use and failure modes against deterministic baselines and cloud models.
- Extend workflows to reference-aware variant annotation, transcriptomics and single-cell analysis, external workflow engines and optional vector retrieval.
- Test deployment on laptop, workstation and HPC resources under appropriate data governance.
- Pursue a methods paper once independent benchmarking and reproducibility are sufficient.

## Project credit and license

**Developed by Dr Babajan Banaganapalli**  
Associate Professor, King Abdulaziz University | Clinical Bioinformatics, Genetics and Biomedical AI

BioAI-Local is a research prototype for the bioinformatics community. The project code is licensed under the [MIT License](LICENSE), which permits use, modification and redistribution subject to its copyright and license-notice requirements; third-party dependencies and model weights are governed by their respective upstream licenses. The repository must not contain patient data, credentials, local model weights or runtime databases.

For research collaboration, propose transparent benchmarks and reproducible evaluation protocols. Please report issues and include non-sensitive examples only.
