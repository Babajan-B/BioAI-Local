# Benchmark protocol

## Current MVP checks
Offline unit tests cover the application routes, public-search consent, local-only model dispatch, BM25 retrieval, document deletion, example FASTA/VCF arithmetic, PNG generation and PubMed XML parsing. Mocked requests do not establish that the external endpoints are currently reachable or that local LLM inference is accurate.

Run `bioai benchmark --profile pro --live --output benchmark-local.json` after installing the local model. It reports elapsed time, output tokens, generation throughput, model tag and digest. Run at least five repetitions, record cold versus warm loads (the app normally requests immediate unload), model digest, runtime version, hardware, OS, peak memory and energy where feasible. Record failures too.

## Pilot study for a research-grade comparison (not yet performed)
- Fixed public/non-identifying inputs; immutable test split and expected answers.
- Literature: PMID precision/recall against manually curated queries, missing abstracts, citation validity.
- Document QA: independently annotated answer/evidence spans; compare BM25-only retrieval, LLM without retrieval and RAG.
- Coding: independently run generated scripts in a separate isolated test harness; score test pass rate and reproducibility, not plausibility.
- Sequence QC: independently verify FASTA/VCF examples using established bioinformatics libraries; add malformed and multiallelic cases.
- Visualization: verify plotted values against source tables and renderability.
- Models: compare 4B, 8B, 14B at matched conditions; measure accuracy, latency, throughput and peak memory against the same tasks.
- Separate hardware from model comparisons. Never include patient identifiers in benchmark files or send clinical data to web services.

For larger genomes, exomes and single-cell datasets, integrate established workflow tools rather than passing raw datasets into a language model.
