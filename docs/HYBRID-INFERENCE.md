# BioAI-Local hybrid inference (development preview)

The public v0.3.0 release remains unchanged. This development version adds an opt-in Magnitude adapter alongside Ollama, not a fork of Magnitude. The application selects one explicitly chosen local model/engine per request. Its comparison module can then send an identical question independently to multiple selected engines and display results and an independent GC-content check where applicable. The engines are not jointly decoding one token stream.

## Setup

1. Install Magnitude from its [official repository](https://github.com/magnitudedev/magnitude) or [official download page](https://magnitude.dev/). Review its Apache-2.0 license and the license of each model. In Magnitude, keep network access disabled and select a locally downloaded model, not a hosted provider. For the first 18 GiB Apple Silicon test, use a small model such as LFM3 1.7B or Qwen3.5 4B, subject to Magnitude's actual recommendations and free disk space.
2. Start Magnitude Desktop (or its separately managed CLI service, `magnitude serve`). Check that the local inference service responds:

   ```bash
   curl http://127.0.0.1:10100/inference/v1/models
   ```

3. Stop any previous BioAI-Local workstation launcher using its own terminal (Ctrl-C). From the project folder, start the dual-engine developer preview:

   ```bash
   .venv/bin/bioai workstation --with-magnitude
   ```

   This starts the existing isolated Ollama service and connects to the separately running Magnitude service. Windows: use ` .\.venv\Scripts\bioai.exe workstation --with-magnitude` (without the initial space). If you only need Magnitude and non-LLM tools, start `bioai serve --with-magnitude` instead; the standalone command uses the normal Ollama port and data folder, rather than the isolated project data folder.

4. Open http://127.0.0.1:8765/ and choose Model Manager. Confirm both statuses, select the desired model/engine, then test with synthetic research data. If Magnitude is off, Ollama and deterministic tools remain available. If no local model is listed by Magnitude, complete its model setup and refresh the Model Manager. Download/removal and model unloading are controlled by Magnitude itself.

The adapter recognizes conservative local model-ID formats (`hf:.../*.gguf` and `local:...:<hash>`) from the Magnitude catalog; newer or other ID formats may not yet be recognized. Exact model IDs are rediscovered before inference. No arbitrary remote endpoint or hosted alias can be supplied to BioAI-Local. A trusted local runtime remains essential: the loopback address and ID checks alone cannot verify the service's implementation, upstream communications, or data retention. Before using any sensitive data, verify local-only operation, inspect Magnitude settings/logging and network traffic, and obtain required institutional approval. PubMed queries remain external public queries.

Magnitude uses its documented [OpenAI-compatible API](https://github.com/magnitudedev/magnitude/blob/main/docs/api/endpoints.mdx). No API key or dependency on a hosted provider is added by this adapter. No tools are passed to the model; generated code is never executed. Code Studio requests JSON in the prompt and independently validates the response. When the installed Magnitude model advertises structured outputs and response_format, the adapter requests an OpenAI-compatible JSON schema; if the model also explicitly advertises an optional none reasoning effort, Code Studio uses it to leave room for the script. Research Assistant and RAG retain runtime reasoning defaults. The adapter honors advertised completion limits and rejects attempted tool calls. No model-generated tools or scripts are executed.

## Pilot and comparison

In Model Manager, select at least one model from each engine and run:

```
Calculate the GC content of ATGCGCGTAA. Return the percentage and formula.
```

Expected result: 50%. Export the comparison JSON. Engine, precise model ID, available digest, latency, returned token count, end-to-end token rate and calculation agreement are retained. Magnitude does not supply the Ollama evaluation duration/digest through this adapter, so these fields remain unknown rather than invented. Ollama's reported generation-only rate is not directly comparable with end-to-end rate; the comparison table uses the latter. Missing token counts stay null.

For a CLI smoke test, use `bioai models --with-magnitude` to list the installed choices and copy the `mag-…` profile identifier. When using the dedicated Ollama workstation, set `BIOAI_OLLAMA_PORT=11435` for CLI access to that instance.

```bash
bioai benchmark --live --with-magnitude --profile <profile-id>
```

The shared lock serializes application-generated requests, but does not control inference in other applications, and Magnitude may retain loaded weights. On an 18 GiB machine, unload idle Magnitude models in its app before switching if memory is constrained. Never run large models in both engines simultaneously. Initial testing should use synthetic data only.

For a quantitative engine comparison, install the same model weights/quantization in each runtime if possible; control context length, sampling, drafter configuration, cache state and input length, record runtime versions and weight fingerprints, separate cold/warm runs and measure memory/SSD/energy externally. Without matched settings and independent datasets, observed speed and accuracy differences may reflect the model or settings instead of the engine.

## Validation status

Development tests exercise the actual HTTP request and response contract against a controlled loopback fixture, not a running Magnitude installation. Covered: mixed engine catalog, excluded hosted/unknown profiles, optional enablement, no fallback, missing token counts, GC agreement, script checks and RAG. Live discovery and three synthetic tasks were verified on Apple M3 Pro with Magnitude 0.3.58 and LFM3 1.7B QAD Q4_0 (see [pilot](MAGNITUDE-PILOT.md)). Broader device compatibility, peak memory, cross-engine comparison and benchmark accuracy remain unverified. The integration is experimental, not a proven clinical or production system.

Future research: model/runtime registry with verified provenance, matched-engine reproducibility benchmarks, controlled cross-model evidence checks, and resource-aware routing grounded in measured performance. The separate-runtime model candidates remain pending unless validated individually.
