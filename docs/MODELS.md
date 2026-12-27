# Model and runtime registry

Registry checked against official upstream sources on 2026-12-27. These are deliberately conservative available choices, not a claim to be the latest or best-performing models. Download tags can change: capture the actual digest after pulling.

| Component | Official distribution | Upstream / license |
|---|---|---|
| Qwen3 4B | https://ollama.com/library/qwen3:4b | https://github.com/QwenLM/Qwen3 ; https://huggingface.co/Qwen/Qwen3-4B (Apache-2.0) |
| Qwen3 8B | https://ollama.com/library/qwen3:8b | https://huggingface.co/Qwen/Qwen3-8B (Apache-2.0) |
| Qwen3 14B | https://ollama.com/library/qwen3:14b | https://huggingface.co/Qwen/Qwen3-14B (Apache-2.0) |
| Ollama runtime | https://ollama.com/download | https://github.com/ollama/ollama (MIT) |

Approximate weights sizes 2.5 / 5.2 / 9.3 GB correspond to quantized distribution tags, not peak memory requirements. Verify with `ollama list` and record digest from workstation output. Ollama supports Apple Silicon, Windows and Linux, but runtime performance depends on version, GPU drivers and operating system. Cloud disable instructions: https://docs.ollama.com/faq

Optional future semantic retrieval candidate: https://ollama.com/library/nomic-embed-text and https://huggingface.co/nomic-ai/nomic-embed-text-v1.5 (Apache-2.0). This is **not used** in the current MVP. Current retrieval is lexical BM25, no embedding download needed.

Literature API: https://www.ncbi.nlm.nih.gov/books/NBK25497/ ; NCBI's terms/rate guidelines: https://www.ncbi.nlm.nih.gov/books/NBK25497/#chapter2.Usage_Guidelines_and_Requiremen . Public queries only, no API key required for this low-volume prototype. For sustained service usage configure NCBI tool/email registration as appropriate.

Third-party packages remain governed by upstream licenses. Install dependencies from trusted channels. No model weights or third-party code are redistributed in this archive. Recheck model and dependency terms before distributing a commercial bundle.


## Expanded candidate registry (v0.2.0, checked 2026-12-28)

| Model | Upstream distribution | Status |
|---|---|---|
| Qwen3.5 4B | https://ollama.com/library/qwen3.5:4b | selectable after local pull; untested |
| Qwen3.5 9B | https://ollama.com/library/qwen3.5:9b | selectable after local pull; untested |
| Gemma 4 12B | https://ollama.com/library/gemma4:12b | text only; untested |
| Spark X2.6 4B | https://ollama.com/SparkLLM/Spark-X2.6-4B:q4_k_m | untested |
| LFM3 1.7B | https://ollama.com/library/lfm3:1.7b | untested |
| Qwen4 35B-A3B | https://ollama.com/library/qwen4:35b-a3b | registry reports 37 GB; HPC candidate |
| Ternary Bonsai 2.5 27B | https://docs.prismml.com/get-started/introduction | separate runtime integration pending |
| MiniCPM5 15B-A2.5B | https://github.com/OpenBMB/MiniCPM | GGUF import/runtime integration pending |
| Ornith 1.5 9B | https://huggingface.co/ornith-ai/Ornith-1.5-9B | quantized runtime integration pending |

Candidates are not validated biomedical models. Estimates vary by quantization/runtime. Check upstream licenses and terms before adopting additional models; no weights are bundled. 18 GB unified memory is shared with the operating system; estimated weight size alone does not establish peak memory or compatibility. Install only one extra model at a time subject to disk capacity. Do not use cloud tags.

## Hardware-aware setup (v0.3.0)

The default starter downloads Qwen3 4B, Spark X2.6 4B Q4_K_M, Qwen3 8B and Qwen3 14B only if the recommended system-memory tier and cumulative storage budget permit. Spark's [upstream model card](https://huggingface.co/XHToken/Spark-X2.6-4B) lists Apache-2.0; its [Ollama Q4 tag](https://ollama.com/SparkLLM/Spark-X2.6-4B:q4_k_m) lists approximately 3.5 GB. The additional registered models remain optional and their terms must be reviewed before download. Gemma 4 12B now uses a conservative 24 GiB recommendation, not a measured minimum. The planner reserves 5 GB and budgets 25% extra per download, checks disk again before each pull, and never deletes existing weights. Physical memory detection is local; GPU VRAM and speed are not benchmarked by the planner. For a preview use `bioai setup-models --dry-run`.
