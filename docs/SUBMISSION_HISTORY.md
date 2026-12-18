# Complete Kaggle Submission History (20 Submissions)

All runs were evaluated on the official **Google – The Gemma 4 Developer Agent** competition grading harness using **`gemma-4-31b-it-qat-w4a16-ct`** on **4 × NVIDIA L4 GPUs (96 GB VRAM)**.

| # | Ref ID | Date (UTC) | Version & Architecture Summary | Status | Public Score | Private Score |
| :---: | :---: | :--- | :--- | :--- | :---: | :---: |
| 20 | `57675713` | 2026-10-26 | **V21 Pure Champion** — Call 4–6 Early Edit + `PYTHONPATH=.` + Logic Checklist + FastAPI/HTTPX/Rich Dispatch + 4096 Thinking | COMPLETE | 0.08 | 0.08 |
| 19 | `57363287` | 2026-10-18 | **V20 Pure Master** — Expanded HTTPX & FastAPI Dispatch + Pytest 8 Conftest Guard + 28 Calls / 5m SLA | COMPLETE | 0.12 | 0.08 |
| 18 | `57320941` | 2026-10-17 | **V19 Pure Leap** — Refined Rich Dispatch + Strict 5.0m SLA + Targeted Test Protocol + Docstring Escape Defense | COMPLETE | 0.12 | **0.13** *(Peak Private)* |
| 17 | `57278093` | 2026-10-16 | **V18 Pure Master** — Rich & Requests Turn-1 Dispatch Table + Call 6–8 Early Edit + Pathlib Fallback | COMPLETE | 0.12 | 0.12 |
| 16 | `57237240` | 2026-10-15 | **V17 Pure SOTA** — Flat Single Agent + Call 6–8 Early Edit + 28 Tool Calls + Anti-Compaction Defense | COMPLETE | **0.13** *(Peak Public)* | 0.10 |
| 15 | `57155210` | 2026-10-13 | **V16 Pure Champion** — No-LoRA + 30 Tool Calls + One-Shot Python Edit Fallback + Lean Context | COMPLETE | 0.12 | 0.10 |
| 14 | `57077568` | 2026-10-11 | **V15 Pure Master** — Calibrated Baseline (No-LoRA + 28 Tool Calls + 4096 Thinking + Temp 0.20 + 240s Timeout) | COMPLETE | 0.12 | 0.08 |
| 13 | `56961034` | 2026-10-08 | **V14 LoRA Final** — Aligned Base Model + 4.5m SLA + 512 Thinking + 60s Timeout *(LoRA degraded KV cache)* | COMPLETE | — | — |
| 12 | `56921062` | 2026-10-07 | **V13 LoRA Championship** — Multi-Teacher SFT Adapter (Rank 16, Dual T4) + Calibrated TFD | COMPLETE | — | — |
| 11 | `56897550` | 2026-10-07 | **V12 LoRA Championship** — Multi-Teacher SFT Adapter + Dual-Agent TFD | ERROR | — | — |
| 10 | `56868430` | 2026-10-06 | **V11** — Dual-Agent TFD Master (4.0m SLA + 32 turns + 90s timeout + Dual-Tier Thinking) | COMPLETE | 0.08 | 0.03 |
| 9 | `56855708` | 2026-10-05 | **V10** — Two-Phase Heavy Subagent Dossier + 3.5m SLA + 50s timeout + Monotonic Rollback | COMPLETE | 0.03 | 0.05 |
| 8 | `56816983` | 2026-10-04 | Dual-Agent Experimental Iteration | COMPLETE | — | — |
| 7 | `56788855` | 2026-10-03 | **V7** — Dual-Agent Architecture (`code_analyzer` Turn 1 + Leading Whitespace AST + Tail Logging) | COMPLETE | 0.08 | 0.05 |
| 6 | `56767936` | 2026-10-02 | Surgical Protocol Baseline | COMPLETE | 0.08 | 0.03 |
| 5 | `56755296` | 2026-10-01 | **V6** — Expanded context tuning | COMPLETE | 0.06 | 0.06 |
| 4 | `56696850` | 2026-09-30 | **V5** — Internal Clock + Anti-Rush + Verbatim Edit | COMPLETE | 0.05 | 0.03 |
| 3 | `56664299` | 2026-09-29 | **V3** — Scoped Identifier Hierarchy + Compulsory Deadline + `/tmp` Scratch Isolation | COMPLETE | 0.05 | 0.05 |
| 2 | `56636223` | 2026-09-28 | Fast-Path Surgical Protocol + Rich Optimization | COMPLETE | 0.08 | 0.05 |
| 1 | `56614857` | 2026-09-27 | Initial Golden Verified Submission (20-Scenario Baseline) | COMPLETE | 0.06 | 0.06 |

## Key Takeaways from the Iteration Curve

1. **LoRA vs. Pure Inference in `vLLM` (V12–V14 vs. V15–V19)**: Multi-teacher QLoRA (`google/gemma-4-31b-it`, Rank 16, trained on **2 × NVIDIA Tesla T4 GPUs**) trained cleanly to loss `1.68`, yet under `vLLM` competition serving, attaching LoRA shrunk KV cache capacity (`~45.5k -> 27.7k` tokens) and slowed decode speed (~1.3x latency overhead), causing tasks to hit strict timeouts.
2. **Flat Single-Agent Architecture Wins (`V15` -> `V19`)**: Removing sub-agent handoff overhead and LoRA adapters stabilized evaluation and unlocked **0.13 Public (`V17`)** and **0.13 Private (`V19`)**.
3. **Auto-Selection vs. Private Peak**: Kaggle auto-selected submissions by highest public score (`0.13` / `0.12`), placing the team at `#5,238 / 7,142` (`0.10` Private), while `V19 Pure Leap` (`57320941`) reached **`0.13` on the Private test split** (ranking inside the Top 41.2%–61.4% tier on Private LB).
