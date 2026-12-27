# Validation record (2026-12-27)

Execution environment: Linux x86_64, Python 3.12.16. This is not the target M3 Pro hardware.

- Editable package installation succeeded with already installed Python dependencies.
- 13/13 automated tests passed.
- JavaScript syntax check passed.
- Offline benchmark: retrieval returned a matching source, and expected GC arithmetic passed. Exact wall time is recorded in benchmark-offline.json.
- Real Ollama inference: not tested; no Ollama executable/service was available, and the live benchmark reported connection refused. Local request schema and remote model rejection were tested with mocks.
- Real PubMed search: attempted with a non-identifying public query; blocked by this execution environment's DNS/network access. PubMed parser and consent gate passed with fixtures/mocks.
- macOS/Windows installation and hardware memory/latency: not yet tested. GitHub Actions matrix supplied but not executed.
- No patient data used, no public repository created, no model weights bundled.


### v0.2.0 local pilot

Both installed Qwen3 tags were queried on the same synthetic DNA sequence (ATGCGCGTAA; G=3, C=2, expected GC=50%). Qwen3 4B reported 50% but its output was truncated at 1,536 generated tokens (37.389 s); Qwen3 8B completed in 6.324 s and reported an incorrect 70%. These are single runs, not robust model rankings. The model manager now exposes timing, output limits and deterministic calculation disagreements. Raw results: benchmark-macos-multimodel.json. All other new model candidates remain untested.

### v0.3.0 local model provisioning and attribution (2026-12-28)

- macOS Apple Silicon: 32/32 automated tests passed, including hardware recommendations, cumulative download budget, missing-memory and low-disk safeguards, existing-weight reuse, remote-weight rejection, developer credit and animated image assets.
- The actual hardware preview detected 18 GiB system memory and the existing Qwen3 4B, Qwen3 8B and Spark X2.6 4B tags. No additional starter download was recommended; no new weights were downloaded in this test.
- Offline retrieval and GC benchmark passed; JavaScript syntax and shell installer syntax checks passed.
- New installer model-download logic is not yet validated on a fresh machine or Windows. Optional candidate inference and HPC remain unvalidated. A live comparison with cloud systems has not been performed.
