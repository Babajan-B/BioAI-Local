# v0.1.1: local output and visualization
2026-12-28, macOS arm64.
- Redesigned workbench: responsive sidebar, readable answer cards, formatted Markdown subset (safe DOM text, not external HTML), model metrics and source evidence cards.
- Code downloads and sequence analysis tables; raw JSON is for exports, not primary UI.
- GC-content visual check derives counts exclusively from literal input (one explicit uppercase DNA sequence), not from the LLM. It does not verify other scientific claims.
- Request both think:false and Qwen3 /no_think. Strip recognized legacy thinking tags; if no final answer remains, report an error. The runtime can still generate reasoning tokens, and arbitrary untagged thinking text cannot be reliably detected.
- Output cap increased from 768 to 1536, with explicit truncation warning.
- Actual live Qwen3 4B test on Mac: expected GC 50%, returned complete final answer, 19.174 seconds, 735 generated tokens, 45.13 tokens/s, no truncation. See benchmark-macos-gc-v2.json. The 735 includes any reasoning tokens counted by the runtime. One test is not a performance benchmark.
- 16/16 automated tests passed; JavaScript syntax and Python compilation checked. No patient data used. No public release.
- Restart the running application in Terminal to reload Python code, then refresh the browser.
