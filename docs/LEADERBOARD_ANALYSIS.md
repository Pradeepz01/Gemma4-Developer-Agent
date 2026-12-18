# Leaderboard Analysis, Metric Deconstruction & Winning Strategy

## 1. Deconstructing the Metric: What Does "0.13" Mean?

On the Kaggle Leaderboard for the **Google - The Gemma 4 Developer Agent Competition**, scores are reported as a decimal between `0.0` and `1.0`:
$$\text{Resolution Rate} = \frac{\text{Number of Resolved Issues}}{\text{Total Issues in Test Split}}$$

- A score of **`0.13` means a 13.0% Resolution Rate** (PASS/FAIL on SWE-bench style tasks).
- To someone new to SWE-bench, 13% might look like an "F" grade, but in autonomous software engineering benchmarks, **13% is a solid baseline score for an open 31B model running offline on consumer-grade hardware (4x L4 GPUs)**.

### Benchmark Context Across the Industry:
- **Zero-Shot / Naive LLM Baseline**: 3% to 8% (the model gets confused by multi-file codebases, hallucinates filenames, or modifies the wrong lines).
- **Kaggle Starter Kit Baseline**: ~10% to 14% (basic single-agent prompting with standard tool-calling).
- **Well-Scaffolded Agent Systems (No Fine-Tuning)**: **20% to 32%** (sub-agent decomposition, AST code graphs, test-driven reproduction in `/tmp`, surgical line edits).
- **Frontier Cloud Systems (Claude 3.5 Sonnet / GPT-4o with multi-agent harnesses)**: ~35% to 45%.

---

## 2. What Are Competitors on the Leaderboard Doing Right Now?

### The `0.10` – `0.14` Cluster (Starter Kit & Direct Prompting)
- Submitting the default sample agent or single-agent configuration.
- Asking the root LLM to read files, reason, and patch in a single unstructured loop.
- **Why they plateau at ~13%**:
  - The model runs out of its 32,768-token context window after 3–5 large `read_file` calls.
  - The model generates large thoughts that push the `<|tool_call|>` tag past `max_output_tokens`, causing syntax truncation.
  - The model writes temporary test scripts into `/workspace`, which `submit_patch()` stages via `git add -N .`, polluting the git diff and failing Phase 2 verification.

### The `0.20+` Contenders (Agent Architecture & Scaffolding)
- Separating concerns: Using an `AgentTool` (like `code_analyzer.yaml`) with `skip_summarization: true` so the root agent's context is never flooded with raw code slices.
- Leveraging the competition's pre-computed code graphs (`search_similar_code`, `get_code_neighbors`, `get_code_subgraph`) to instantly jump to the exact function instead of grepping the entire repo.
- Enforcing strict TDD in `/tmp`: Writing `/tmp/repro.py` to reproduce the bug before touching any production source code.

---

## 3. Plan Critique: Is "Find Weakness -> Retrain First" Correct?

> [!CAUTION]
> **No! Jumping directly to retraining/fine-tuning first is the single most common failure mode in SWE-bench competitions.**

### Why Retraining First is a Trap:
1. **Scaffolding Dominates Performance**:
   In SWE-bench, **65–75% of your performance ceiling is dictated by agent architecture, tool mechanics, and prompt precision**. A fine-tuned model inside a broken harness will still score under 10%. A base model inside an elite multi-agent harness will easily score 25%+.
2. **What Would You Even Train On?**:
   If you train the model right now on raw GitHub commits, it will NOT improve its agentic capabilities. To improve an agent, you need **trajectory data**—examples of an agent navigating the 9 specific `swegemma` tools, reproducing bugs in `/tmp`, calling `edit_file` with surgical precision, and calling `submit_patch()`. You cannot generate or curate those trajectories until your harness and agent architecture are working!
3. **Compute Efficiency with College GPUs**:
   College GPUs take time to allocate and schedule. Wasting your GPU quota on premature full fine-tuning or low-rank adapters with bad prompts will burn your time. You should use local API prototyping now, lock in the architecture, collect failure logs, and then run targeted LoRA training on the college cluster.

---

## 4. The 5 Real Weaknesses of Gemma 4 31B in SWE-bench

Before retraining, you must understand the exact failure modes of `gemma-4-31b-it-qat-w4a16-ct`:

| Weakness | Mechanism of Failure | Solution (Harness & Prompts First, LoRA Second) |
| :--- | :--- | :--- |
| **1. Token Over-Thinking & Tool Truncation** | Gemma 4 reasoning mode generates lengthy thoughts. If `thinking_budget` is too high or `max_output_tokens` is reached, the trailing `<\|tool_call>` tag gets cut off mid-syntax. | Cap `thinking_budget: 4096` with `max_output_tokens: 16384`. Enforce compact reasoning before tool calls. |
| **2. Context Window Exhaustion** | Calling `read_file` on large files (e.g. 500 lines) quickly fills the 32k token window, triggering ADK compaction and losing the original issue details. | Use the `code_analyzer` sub-agent as an isolated `agent_tool`. Cap `read_file` to 120 lines maximum. |
| **3. Indentation & Whitespace Mismatches in `edit_file`** | The model attempts to replace code but uses incorrect 2-space vs 4-space indentation, causing `edit_file`'s exact match to fail. | Instruct the agent to inspect line indentation via `read_file` before calling `edit_file`, and leverage `adk-eval-core`'s flexible matching. |
| **4. Workspace Scratchpad Pollution** | The model creates `test_fix.py` in `/workspace`. `submit_patch()` runs `git add -N .`, staging untracked files into the patch. | Strictly mandate writing reproduction scripts to `/tmp/repro.py`. |
| **5. Test Suite Tampering** | The model modifies `tests/test_foo.py` to make tests pass. In Phase 2, `Container B` wipes all test edits back to baseline, causing the patch to fail. | Explicitly forbid editing test files; all fixes must be in library source code. |

---

## 5. The Optimal 4-Stage Winning Roadmap

```text
Stage 1: Architecture & Local Harness (Completed Now)
  └── Declarative ADK schema (agent.yaml, sub_agents/code_analyzer.yaml)
  └── Strict prompts embedding Karpathy guidelines & /tmp sandboxing
  └── Gemini API proxy for zero-GPU rapid prototyping
  └── Pre-submission validator (< 3 GiB, schema check)

Stage 2: Trajectory Collection & Baseline Evaluation
  └── Run agent against 20–50 training tasks using swegemma eval / local runner
  └── Categorize failures (Localization, Tool Call Syntax, Logic, Diff Pollution)
  └── Reach 20–25% resolution rate purely through prompt & agent refinement

Stage 3: Targeted PEFT LoRA on College GPUs (When Available)
  └── Extract winning trajectories from Stage 2
  └── Fine-tune PEFT LoRA adapter (rank r=32 to r=64, ~300–600 MB)
  └── Target linear projection layers (q_proj, v_proj, o_proj) on tool-call precision & edit_file formatting
  └── Push resolution rate to 28%–35%+

Stage 4: Final Submission & Benchmark
  └── Package submission.zip (< 3 GiB) with agent.yaml + sub_agents + skills
  └── Fine-tune adapters once vLLM LoRA support is stabilized by Kaggle staff
```

---

## 6. Live Kaggle Discussion Intelligence & Critical Breakthroughs (Sept 26, 2026)

Direct insights from top competitors (Zhukov Oleksiy - 38th place, SmitBailwal, and Ryan Holbrook - Kaggle Staff):

### 1. The 12-Hour Budgeting Mathematics
- **The Global Limit**: The evaluation run has a **hard 12-hour wall-clock limit** across all ~120 sequential tasks. If the run passes 12 hours, the entire submission errors out!
- **Average Time Per Task**: $720 \text{ min} / 120 \text{ tasks} \approx 6 \text{ minutes per task}$.
- **Failsafe Settings in `eval_config.yaml`**:
  - `max_time_minutes: 12` (stops one runaway task from starving the rest).
  - `timeout_seconds: 300` (**CRITICAL**: Phase 2 verification `pytest` uses the SAME command timeout as `timeout_seconds`. If you set this to 60s, correct patches will fail verification!).

### 2. Thinking Mode MUST Be OFF (`include_thoughts: false`)
- **The vLLM Bug**: In `swegemma 0.2.7`, **`thinking_budget` is NEVER forwarded to vLLM**!
- With thinking turned on (`include_thoughts: true`), only `max_output_tokens` (16,384 by default) limits each turn's reasoning. The model generates massive internal thoughts, blows up the task execution time, and causes the submission to hit the 12-hour limit and score **0.00**.
- Competitor Zhukov Oleksiy proved this:
  - Thinking ON: **0.00** (timed out / failed early).
  - Thinking OFF (`include_thoughts: false`) + `max_output_tokens: 4096`: **0.10** with zero errors!

### 3. The Official `sample_submission` LoRA Crash Bug
- The official sample submission with `adapters/` included **fails immediately with an unhandled Kaggle error**.
- `vllm 0.19.1` refuses to start with `--enable-lora` for `Gemma4ForConditionalGeneration` ("does not support LoRA yet") or the server-side named LoRA registration fails.
- Kaggle Staff Ryan Holbrook confirmed: *"I have a fix incoming. Will try to post a demo notebook later today... There might have been a data bundle that didn't catch the update."*
- **Action**: All current working submissions on the leaderboard (0.05, 0.10, 0.12) **DO NOT include `adapters/`**. We have isolated `adapters/` out of `submission.zip` until this server-side fix goes live.

### 4. Tail-First Logs & Instruction Templating
- Truncating command output from the **tail** (`stdout[-5000:]`) preserves test failure tracebacks, assertions, and summaries, which always appear at the end of `pytest` output.
- Templating `{problem_description}` directly into `prompts/system.md` and `prompts/code_analyzer.md` ensures the agent never loses sight of the issue even after ADK context compaction events.

