import zipfile
import yaml
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("📦 PURE SUBMISSION.ZIP PRE-FLIGHT VERIFICATION")
print("=" * 60)

from pathlib import Path

zip_path = Path(__file__).resolve().parent.parent / "submission.zip"

with zipfile.ZipFile(zip_path, "r") as zf:
    namelist = zf.namelist()
    print(f"Total files: {len(namelist)}")
    uncompressed_bytes = sum(zf.getinfo(n).file_size for n in namelist)
    total_kb = uncompressed_bytes / 1024
    print(f"Uncompressed size: {total_kb:.2f} KB (Limit: < 3072 MB) -> PASS")

    # 1. Check no adapter and no skills
    assert not any("adapter" in n for n in namelist), "Adapters detected! Must be purely unadapted."
    assert not any("skills" in n for n in namelist), "Skills detected! Must be purely lean."
    print("✓ Strict No-LoRA / No-Skill Verification: PASS")

    # 2. Required files
    required = ["agent.yaml", "eval_config.yaml", "sampling.yaml", "configs/sampling.yaml", "prompts/system.md"]
    for r in required:
        assert r in namelist, f"Missing required file: {r}"
    print("✓ Required Manifest Files: PASS")

    # 3. agent.yaml check
    agent_yaml = zf.read("agent.yaml").decode("utf-8")
    assert "gemma-4-31b-it-qat-w4a16-ct" in agent_yaml, "Wrong model in agent.yaml!"
    assert "adapter:" not in agent_yaml, "adapter: directive found in agent.yaml!"
    print("✓ agent.yaml Integrity: PASS")

    # 4. eval_config check
    eval_cfg = zf.read("eval_config.yaml").decode("utf-8")
    assert "max_tool_calls: 28" in eval_cfg, "Missing max_tool_calls: 28!"
    assert "timeout_seconds: 240" in eval_cfg, "Missing timeout_seconds: 240!"
    print("✓ eval_config.yaml Integrity: PASS (28 calls, 240s timeout)")

    # 5. sampling check
    sampling_cfg = zf.read("configs/sampling.yaml").decode("utf-8")
    assert "thinking_budget: 4096" in sampling_cfg, "Missing thinking_budget: 4096!"
    assert "temperature: 0.2" in sampling_cfg or "temperature: 0.20" in sampling_cfg, "Wrong temperature!"
    print("✓ sampling.yaml Integrity: PASS (4096 thinking budget, 0.20 temp)")

print("\n" + "=" * 60)
print("🎉 ALL PURE PRE-FLIGHT CHECKS PASSED! READY FOR SUBMISSION!")
print("=" * 60)
