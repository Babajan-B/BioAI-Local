# Live Magnitude pilot, 29 December 2026

Development version: BioAI-Local 0.4.0.dev0. Magnitude 0.3.58; MacBook Pro with Apple M3 Pro, 18 GiB unified memory, Metal backend. Official LiquidAI LFM3 1.7B QAD-Q4_0 GGUF (1.05 GB download), 4096 token context chosen for this pilot, 1024 maximum completion tokens advertised by Magnitude. Model identifier: `hf:LiquidAI/LFM3-1.7B-GGUF/LFM3-1.7B-QAD-Q4_0.gguf`.

The actual Magnitude desktop service and model responded through the BioAI-Local FastAPI application using a temporary, isolated synthetic document database. Ollama was not running. No patient data or cloud model requests were used. These were single-run functional checks, not an inference-engine benchmark. Completion token counts are reported by Magnitude and may include reasoning; rate is total completion tokens divided by wall-clock response time (not decode-only throughput).

| Test | Expected | Observed | Latency | Completion tokens | Wall tokens/s |
|---|---|---|---:|---:|---:|
| Initial cold GC | 50% | 50%; independent calculation matched | 74.668 s | 540 | 7.23 |
| Warm GC, runtime defaults | 50% | 50%; independent calculation matched | 3.993 s | 367 | 91.91 |
| Warm RAG, runtime defaults | 42 and source reference | 42, [S1], synthetic.txt page 1 | 3.026 s | 258 | 85.27 |
| Warm structured code, optional reasoning disabled | Python reverse_complement function | Complete syntax-valid script; static inspection matched requested ACGT mapping | 3.942 s | 340 | 86.24 |

Code was not executed. Python syntax and manual inspection do not prove functional equivalence for all inputs.

## Failures observed and corrections

- First model discovery failed while Magnitude was still installing its inference engine; once ready, the live model catalogue became available.
- Disabling reasoning globally produced a textual attempted tool call instead of a final GC answer. Research Assistant and RAG now retain the model's runtime reasoning settings. Attempted model tool calls are rejected, never executed.
- Code Studio initially failed prompt-only JSON validation. The live model catalogue advertises structured outputs, response_format and optional reasoning controls. Code Studio now uses a JSON schema and disables reasoning only in its structured script request when the runtime explicitly supports it; the final live code test passed on the first attempt.
- The adapter now respects reported completion budgets and exposes the actual model context in model discovery rather than inventing it.

Regression tests: 41/41 passed after updating the adapter. The raw synthetic pilot result JSON is stored locally under the ignored .local/ directory.

## Not yet validated

Matched-model Ollama versus Magnitude comparison, repeated cold/warm performance, peak memory, power and storage I/O, larger models, full scientific accuracy, real data governance, other hardware and HPC operation. No release was published as part of this pilot.

## Dual-engine functional smoke test (same workstation, 29 December 2026)

Both runtimes were running. Four installed model/engine combinations were tested sequentially through the live workstation API using the identical synthetic prompt: “Calculate the GC content of the DNA sequence ATGCGCGTAA. Show the counts and calculation in no more than three lines.” The independent reference is G=3, C=2, length=10, GC=50%.

| Model | Engine | Reported GC | Agreement | Latency (s) | Completion tokens | End-to-end tok/s |
|---|---|---:|---|---:|---:|---:|
| Qwen3 4B (Q4_K_M) | Ollama | 50% | Matches | 28.685 | 867 | 30.23 |
| Qwen3 8B (Q4_K_M) | Ollama | 70% | Mismatch | 11.664 | 64 | 5.49 |
| Spark X2.6 4B (Q4_K_M) | Ollama | 63.6% | Mismatch | 5.729 | 71 | 12.39 |
| Liquid LFM3 1.7B (QAD-Q4_0) | Magnitude | 50% | Matches | 3.885 | 347 | 89.31 |

All four returned a final response. The two mismatches illustrate why deterministic scientific checks matter. This is a single-question functional test with unmatched models, sampling, generated token counts and model-loading conditions (Ollama uses keep_alive=0; Magnitude may retain a loaded model). It does not establish relative model accuracy or engine speed. The raw run is retained locally, not in the repository.

### Reusing existing local model weights

Magnitude 0.3.58 can scan existing Ollama model files and user-selected folders of GGUF files. On the pilot Mac, BioAI-Local uses an isolated Ollama model store; three existing GGUF blobs were exposed to Magnitude through local symbolic links without duplicating the approximately 11.3 GB of weights. Magnitude detected all three, but listed Qwen3 4B/8B (qwen3) and Spark X2.6 4B (spark2_5) as unsupported architectures. They remain available through Ollama. Liquid LFM3 remains available through Magnitude. The folder registration was performed manually in the desktop app; cross-engine sharing and automatic routing are not implemented by BioAI-Local. Consult the installed Magnitude documentation using `magnitude docs custom-models` for discovery options. Compatibility may change in later releases.
