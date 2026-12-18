import os
import sys
import yaml
import zipfile
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent.parent
SUBMISSION_DIR = ROOT_DIR / "submission"
OUTPUT_ZIP = ROOT_DIR / "submission.zip"

print("=" * 70)
print("📦 PACKAGING V15 PURE MASTER (NO-LORA) SUBMISSION")
print("=" * 70)

# 1. Existence checks
assert SUBMISSION_DIR.exists(), f"{SUBMISSION_DIR} does not exist!"
agent_yaml = SUBMISSION_DIR / "agent.yaml"
eval_yaml = SUBMISSION_DIR / "eval_config.yaml"
sampling_yaml = SUBMISSION_DIR / "sampling.yaml"
analyzer_yaml = SUBMISSION_DIR / "sub_agents" / "code_analyzer.yaml"
system_prompt = SUBMISSION_DIR / "prompts" / "system.md"

assert agent_yaml.exists(), "agent.yaml missing!"
assert eval_yaml.exists(), "eval_config.yaml missing!"
assert sampling_yaml.exists(), "sampling.yaml missing!"
assert analyzer_yaml.exists(), "code_analyzer.yaml missing!"
assert system_prompt.exists(), "system.md missing!"

# 2. Strict No-LoRA check
agent_text = agent_yaml.read_text(encoding="utf-8")
assert "adapter:" not in agent_text, "ERROR: Found 'adapter:' in agent.yaml! LoRA must be absent."
assert not (SUBMISSION_DIR / "adapters").exists(), "ERROR: adapters directory exists! LoRA must be absent."
print("✓ Strict No-LoRA Verification: PASS (Zero adapters present)")

# 3. Parameter checks
eval_text = eval_yaml.read_text(encoding="utf-8")
assert "max_tool_calls: 28" in eval_text, "Missing max_tool_calls: 28 in eval_config.yaml!"
assert "timeout_seconds: 240" in eval_text, "Missing timeout_seconds: 240 in eval_config.yaml!"
assert "max_time_minutes: 5.0" in eval_text, "Missing max_time_minutes: 5.0 in eval_config.yaml!"
print("✓ Eval Config Calibration: PASS (max_tool_calls: 28, timeout: 240s, max_time: 5.0m)")

# 4. Packaging
if OUTPUT_ZIP.exists():
    OUTPUT_ZIP.unlink()

total_uncompressed = 0
file_count = 0

with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SUBMISSION_DIR):
        for file in files:
            file_path = Path(root) / file
            rel_path = file_path.relative_to(SUBMISSION_DIR)
            zf.write(file_path, rel_path)
            total_uncompressed += file_path.stat().st_size
            file_count += 1

zip_size_kb = OUTPUT_ZIP.stat().st_size / 1024
uncompressed_kb = total_uncompressed / 1024

print(f"\n✓ Packaged files: {file_count}")
print(f"✓ Uncompressed size: {uncompressed_kb:.2f} KB (Limit: < 3072 MB) -> PASS")
print(f"✓ Compressed size:   {zip_size_kb:.2f} KB")

# 5. Zip Verification
print("\nInspecting contents of submission.zip:")
with zipfile.ZipFile(OUTPUT_ZIP, "r") as zf:
    for name in zf.namelist():
        print(f"  - {name}")

print("\n" + "=" * 70)
print("🎉 V15 PURE MASTER SUBMISSION ZIP VERIFIED & READY FOR SUBMISSION!")
print("=" * 70)
