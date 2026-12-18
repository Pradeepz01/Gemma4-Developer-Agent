# Gemma 4 Developer Agent — Autonomous SWE-Bench Architecture

[![Competition](https://img.shields.io/badge/Kaggle-Gemma%204%20Developer%20Agent-20BEFF?logo=kaggle)](https://www.kaggle.com/competitions/gemma-4-developer-agent)
[![Model](https://img.shields.io/badge/Model-Gemma%204%2031B%20QAT%20(W4A16)-4285F4?logo=google)](https://ai.google.dev/gemma)
[![Training GPU](https://img.shields.io/badge/Training%20GPU-Dual%20NVIDIA%20Tesla%20T4%20(2x%2015GB)-76B900?logo=nvidia)](training/notebooks/Gemma4_LoRA_SWE_FineTuning.ipynb)
[![Eval GPU](https://img.shields.io/badge/Eval%20GPU-NVIDIA%20L4%20%2F%204x%20L4%20(96GB)-76B900?logo=nvidia)](evaluation/)

An autonomous software-engineering (SWE) agent built for **Google – The Gemma 4 Developer Agent Competition** on Kaggle (`gemma-4-developer-agent`). Built on top of Google ADK's declarative submission framework (`adk-submission`), `swegemma` sandboxing, and `vLLM` serving for **`google/gemma-4-31b-it-qat-w4a16-ct`**.

---

## 🏆 Competition Standing & Leaderboard Summary

- **Competition**: [Google – The Gemma 4 Developer Agent](https://www.kaggle.com/competitions/gemma-4-developer-agent)
- **Team**: `Saltice` (`saltice`, `amrishazafreen`) — **20 Total Submissions**
- **Total Competing Teams**: **7,142**

| Leaderboard Split | Rank / Total Teams | Score | Top Percentage | Notes |
| :--- | :---: | :---: | :---: | :--- |
| **Public Leaderboard** | **#4,765 / 7,142** | **0.13** | **Top 66.7%** *(0.13 tier: Top 64.5%–72.2%)* | Achieved by **V17 Pure SOTA** (`57237240`) |
| **Official Private Leaderboard** *(Auto-Selected)* | **#5,238 / 7,142** | **0.10** | **Top 73.3%** | Auto-selected by top Public score (`V17` = 0.13 pub / 0.10 priv) |
| **Peak Private Score Achieved** *(V19 Pure Leap)* | *0.13 tier (#2,943–#4,383)* | **0.13** | **Top 41.2% – 61.4%** | **V19 Pure Leap** (`57320941`: `0.12` pub / **`0.13` priv**) |

> **Why `0.13` matters in offline 31B SWE-bench**: Resolution rate measures strict **end-to-end PASS/FAIL** against hidden unit-test patches inside air-gapped Docker sandboxes with zero internet access and tight per-task SLAs. On the final Private Leaderboard of 7,142 teams, the #1 winning solution scored `0.34`, the 99th-percentile (`0.20–0.22`) began around rank #41, and `0.13` resolved ~8 real-world issues across `FastAPI`, `Rich`, `Requests`, and `HTTPX`.

---

## 🖥️ Kaggle GPU Hardware & Training / Evaluation Setup

All model fine-tuning and local benchmark sweeps were executed on **Kaggle Cloud GPUs**:

### 1. SFT QLoRA Fine-Tuning — **Dual NVIDIA Tesla T4 (`2 × Tesla T4`, 30 GB Total VRAM)**
- **Kaggle Kernel**: `saltice/gemma4-lora-swe-finetuning` ([`training/notebooks/Gemma4_LoRA_SWE_FineTuning.ipynb`](training/notebooks/Gemma4_LoRA_SWE_FineTuning.ipynb))
- **GPU Specs**: `2 × NVIDIA Tesla T4` (`15,360 MiB` VRAM per GPU, CUDA `13.0`, NVIDIA Driver `580.178.04`)
- **Base Model**: `google/gemma-4-31b-it` (`31,284,138,800` parameters, 4-bit NF4 QLoRA sharded 50/50 across both T4 GPUs)
- **Adapter Configuration** ([`training/adapter_config.json`](training/adapter_config.json)):
  - **LoRA Rank / Alpha**: `r = 16`, `lora_alpha = 32`, `lora_dropout = 0.05`
  - **Trainable Parameters**: `11,052,288` (`0.0353%` of base model) -> `42.22 MB` `adapter_model.safetensors`
  - **Target Modules (Architecture Discovery)**: Gemma 4 wraps attention/MLP projections inside custom `Gemma4ClippableLinear` modules (`ValueError` in standard PEFT when targeting raw names). We targeted the inner `.linear` submodules (`q_proj.linear`, `k_proj.linear`, `v_proj.linear`, `o_proj.linear`, `gate_proj.linear`, `up_proj.linear`, `down_proj.linear`).
- **Multi-Teacher Loss-Masked Dataset** ([`training/distill_sft_dataset.py`](training/distill_sft_dataset.py)):
  - **95 curated multi-turn SWE trajectories** distilled from Qwen 2.5 Coder 32B (`20`), LLaMA 3.3 70B (`20`), Qwen 2.5 72B (`19`), Gemma 4 31B native rollouts (`18`), and Codestral 22B (`18`).
  - Cross-entropy loss masked (`-100`) on repository context and tool outputs so gradients updated exclusively on `<thought>` reasoning and tool calls (`Avg Loss: 1.68–1.70` over 3 epochs in ~107 min on Dual T4).

### 2. Local Evaluation & Official Scoring — **NVIDIA L4 (`24 GB`) & `4 × NVIDIA L4` (`96 GB Total VRAM`)**
- **Local Benchmark GPU**: **NVIDIA L4** (`machine_shape: NvidiaL4`) on Kaggle running 129-task `swegemma` sweeps (`15/129 = 11.6%` local resolution rate in [`evaluation/results/eval_audit_129_tasks.csv`](evaluation/results/eval_audit_129_tasks.csv)).
- **Competition Grading Hardware**: **4 × NVIDIA L4 GPUs** (`24 GB GDDR6` each, `tensor_parallel_size=4`, `max_model_len=32768`) running `gemma-4-31b-it-qat-w4a16-ct` under `vLLM` with a hard 12-hour global wall-clock limit.

---

## 🧠 Core Architectural Insights & Engineering Breakthroughs

### 1. Empirical Discovery: Pure Prompt-Engineered Agent vs. QLoRA
While our 4-bit QLoRA pipeline successfully trained clean Rank-16 language-model-only adapters on **2 × Tesla T4 GPUs**, live evaluation (`V12`–`V14`) and community ablation benchmarks revealed two `vLLM` serving constraints:
1. Attaching LoRA triggers duplicate CUDA graph captures that shrink available KV cache capacity from **45.5k down to 27.7k tokens**.
2. LoRA reduces token decode throughput by **~1.3×**, increasing timeout risk across the 12-hour multi-repo scoring run.

Pivoting back to a **lean, single-agent prompt-engineered architecture (`V15`–`V21`)** running unadapted `gemma-4-31b-it-qat-w4a16-ct` eliminated serving overhead and delivered our best leaderboard results (**`0.13` Public / `0.13` Private**).

### 2. Production Agent Design ([`submission/`](submission/))
- **Turn-1 Domain Dispatch Table** ([`submission/prompts/system.md`](submission/prompts/system.md)): Maps common issue signatures directly to exact source modules across `Rich`, `Requests`, `HTTPX`, and `FastAPI` so localization succeeds within Call 1–2.
- **Compulsory Early Edit Protocol**: Requires applying the initial surgical edit by Call 4–6 rather than wandering across documentation/tests until budget exhaustion.
- **vLLM Docstring Escaping Defense & Python Fallback**: Prevents Gemma 4 parameter serialization breaks caused by triple quotes (`"""`) in `edit_file`, with a deterministic single-shot `pathlib` Python fallback via `run_command`.
- **Container `PYTHONPATH=.` Precedence**: Forces `pytest` (`-o asyncio_mode=auto`) to import the edited `/workspace` repository rather than pre-installed host packages in `/usr/local/lib/python3.12/dist-packages/`.
- **Pytest 8 & Anti-Tampering Guards**: Keeps scratch tests strictly inside `/tmp`, blocks accidental modifications to `tests/` or `conftest.py` (which would break `test_patch` application), and cleans untracked files before calling `submit_patch()`.
- **Calibrated Governor** ([`submission/eval_config.yaml`](submission/eval_config.yaml) & [`submission/configs/sampling.yaml`](submission/configs/sampling.yaml)): `thinking_budget: 4096`, `temperature: 0.20`, `max_tool_calls: 28`, `timeout_seconds: 240`, `max_time_minutes: 5.0`, `max_turns: 80`.

---

## 📁 Repository File Tree

```text
Gemma4-Developer-Agent/
├── README.md                                  # Project overview, leaderboard stats, GPU specs & architecture
├── .gitignore                                 # Excludes archives, model binaries (.safetensors), caches & logs
├── submission/                                # Active Declarative ADK Submission (V21 Pure Champion)
│   ├── agent.yaml                             # Root LlmAgent config (gemma-4-31b-it-qat-w4a16-ct, 6 native tools)
│   ├── eval_config.yaml                       # Per-task budget governor (28 calls, 240s timeout, 5.0m SLA, 80 turns)
│   ├── sampling.yaml                          # Sampling & thinking configuration (temp 0.20, 4096 thinking budget)
│   ├── configs/
│   │   └── sampling.yaml                      # Referenced via !include in agent.yaml
│   └── prompts/
│       └── system.md                          # Complete SWE-bench protocol, domain dispatch & safety rules
├── variants/                                  # Architectural Ablation & Multi-Agent Blueprints
│   ├── variant_1_fast_surgeon/                # Single-agent fast heuristic (256 think, 2.5m, 12 turns)
│   ├── variant_2_dual_tfd_master/             # Dual-agent with isolated code_analyzer sub-agent (512 think)
│   ├── variant_3_strict_tdd/                  # Strict reproduce-first TDD reflex agent (384 think)
│   ├── variant_10_speed_champion/             # Tuned dual-agent speed blueprint
│   ├── variant_11_tfd_championship/           # Skill-augmented dual-agent blueprint (0.08 LB)
│   └── variant_master_champion/               # Pure master baseline configuration
├── training/                                  # QLoRA Fine-Tuning Pipeline (Kaggle 2 × NVIDIA Tesla T4)
│   ├── distill_sft_dataset.py                 # Multi-teacher trajectory distiller (Qwen, LLaMA, Codestral, Gemma 4)
│   ├── train_gemma4_lora.py                   # Pure PyTorch 4-bit QLoRA loop with -100 segment loss masking
│   ├── update_training_notebook.py            # Headless Kaggle kernel automation script
│   ├── verify_adapter_safetensors.py          # Binary header parser checking LM-only weights (zero vision tensors)
│   ├── adapter_config.json                    # Verified Rank-16 PEFT LoRA metadata (target: .linear projections)
│   └── notebooks/
│       └── Gemma4_LoRA_SWE_FineTuning.ipynb   # Kaggle Dual-T4 QLoRA fine-tuning notebook
├── evaluation/                                # Local Benchmarking on Kaggle NVIDIA L4 GPUs
│   ├── build_eval_notebooks.py                # Builds Kaggle L4 swegemma evaluation notebooks
│   ├── notebooks/
│   │   ├── eval_v2_baseline.ipynb             # Baseline evaluation notebook (NvidiaL4)
│   │   └── eval_v4_surgical.ipynb             # Surgical protocol evaluation notebook (NvidiaL4)
│   └── results/
│       ├── multi_variant_benchmark_results.csv # Variant 1 vs Variant 2 vs Variant 3 ablation telemetry
│       └── eval_audit_129_tasks.csv           # 129-task local Kaggle L4 benchmark audit (15/129 resolved = 11.6%)
├── scripts/                                   # Packaging, Pre-Flight Validation & Dataset Analytics
│   ├── package_v21_pure_champion.py           # Packages submission/ -> submission.zip (V21)
│   ├── package_v20_pure_master.py             # Packager for V20 Pure Master
│   ├── package_v16_pure_champion.py           # Packager for V16 Pure Champion
│   ├── package_v15_pure_master.py             # Packager for V15 Pure Master
│   ├── package_v12_championship.py            # Dual Pure vs LoRA packager
│   ├── verify_pure_submission_zip.py          # Pre-flight validator (checks YAML schema, budgets, no adapters)
│   ├── verify_submission_zip.py               # General archive validator
│   └── analyze_benchmark.py                   # Analyzes task split, file localization & patch distributions
└── docs/                                      # Technical Specifications & Post-Mortems
    ├── HARNESS_README.md                      # Complete guide to swegemma, adk-submission & adk-eval-core
    ├── LEADERBOARD_ANALYSIS.md                # Scoring mechanics, failure taxonomy & prompt vs SFT trade-offs
    └── SUBMISSION_HISTORY.md                  # Full 20-submission chronicle with Public & Private LB scores
```

---

## 🚀 Quickstart: Package & Validate Submission Locally

Requirements: Python 3.10+ and `PyYAML`.

```bash
# 1. Build the V21 Pure Champion competition submission archive
python scripts/package_v21_pure_champion.py

# 2. Run pre-flight schema, budget, and size checks
python scripts/verify_pure_submission_zip.py
```

Expected verification output:
```text
Total files: 5
Uncompressed size: 18.68 KB (Limit: < 3072 MB) -> PASS
✓ Strict No-LoRA / No-Skill Verification: PASS
✓ Required Manifest Files: PASS
✓ agent.yaml Integrity: PASS
✓ eval_config.yaml Integrity: PASS (28 calls, 240s timeout)
✓ sampling.yaml Integrity: PASS (4096 thinking budget, 0.20 temp)
```

---

## 📚 Documentation Index

- **[`docs/SUBMISSION_HISTORY.md`](docs/SUBMISSION_HISTORY.md)** — Full 20-submission log from baseline (`0.06`) to peak Public (`0.13`) & Private (`0.13`) scores.
- **[`docs/HARNESS_README.md`](docs/HARNESS_README.md)** — Deep technical reference for `swegemma`, `adk-submission`, sandbox isolation, and `4 × L4` vLLM configuration.
- **[`docs/LEADERBOARD_ANALYSIS.md`](docs/LEADERBOARD_ANALYSIS.md)** — Detailed breakdown of Gemma 4 failure modes and multi-agent vs. single-agent trade-offs.
