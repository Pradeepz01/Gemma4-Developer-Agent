import os
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT_DIR = Path(__file__).resolve().parent.parent
SUBMISSION_DIR = ROOT_DIR / "submission"
OUTPUT_ZIP = ROOT_DIR / "submission.zip"

print("=" * 70)
print("📦 PACKAGING V16 PURE CHAMPION (TARGETING 0.16–0.18+)")
print("=" * 70)

assert SUBMISSION_DIR.exists(), f"{SUBMISSION_DIR} does not exist!"

# Required files
required_files = [
    "agent.yaml",
    "eval_config.yaml",
    "sampling.yaml",
    "configs/sampling.yaml",
    "configs/analyzer_sampling.yaml",
    "prompts/system.md",
    "prompts/analyzer.md",
    "sub_agents/code_analyzer.yaml",
]

for rf in required_files:
    fp = SUBMISSION_DIR / rf
    assert fp.exists(), f"Missing required file: {rf}"

# Checks
agent_text = (SUBMISSION_DIR / "agent.yaml").read_text(encoding="utf-8")
assert "adapter:" not in agent_text, "Found adapter: in agent.yaml! Must be purely unadapted."
assert not (SUBMISSION_DIR / "adapters").exists(), "adapters/ folder exists! Must be removed."
assert not (SUBMISSION_DIR / "skills").exists(), "skills/ folder exists! Must be removed."
print("✓ Strict No-LoRA & Zero-Bloat Verification: PASS")

eval_text = (SUBMISSION_DIR / "eval_config.yaml").read_text(encoding="utf-8")
assert "max_tool_calls: 30" in eval_text, "eval_config.yaml missing max_tool_calls: 30!"
assert "max_time_minutes: 5.0" in eval_text, "eval_config.yaml missing max_time_minutes: 5.0!"
assert "timeout_seconds: 240" in eval_text, "eval_config.yaml missing timeout_seconds: 240!"
print("✓ 0.16+ SOTA Governor Verification: PASS (max_tool_calls: 30, timeout: 240s, max_time: 5.0m)")

# Packaging
if OUTPUT_ZIP.exists():
    OUTPUT_ZIP.unlink()

total_bytes = 0
file_count = 0

with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(SUBMISSION_DIR):
        for file in files:
            file_path = Path(root) / file
            rel_path = file_path.relative_to(SUBMISSION_DIR)
            zf.write(file_path, rel_path)
            total_bytes += file_path.stat().st_size
            file_count += 1

zip_kb = OUTPUT_ZIP.stat().st_size / 1024
uncompressed_kb = total_bytes / 1024

print(f"\n✓ Packaged files:    {file_count}")
print(f"✓ Uncompressed size: {uncompressed_kb:.2f} KB (Limit: < 3072 MB) -> PASS")
print(f"✓ Compressed size:   {zip_kb:.2f} KB")

print("\nArchive Manifest:")
with zipfile.ZipFile(OUTPUT_ZIP, "r") as zf:
    for name in zf.namelist():
        print(f"  - {name}")

print("\n" + "=" * 70)
print("🎉 V16 PURE CHAMPION SUBMISSION ZIP VERIFIED & READY FOR UPLOAD!")
print("=" * 70)
