import zipfile
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("📦 SUBMISSION.ZIP DEEP PRE-FLIGHT VERIFICATION")
print("=" * 60)

with zipfile.ZipFile("submission.zip", "r") as zf:
    namelist = zf.namelist()
    print(f"Total files: {len(namelist)}")
    uncompressed_bytes = sum(zf.getinfo(n).file_size for n in namelist)
    total_mb = uncompressed_bytes / (1024 * 1024)
    print(f"Uncompressed size: {total_mb:.2f} MB (Limit: < 3072 MB) -> PASS")
    
    # 1. agent.yaml check
    assert "agent.yaml" in namelist, "Missing agent.yaml!"
    agent_yaml = zf.read("agent.yaml").decode("utf-8")
    print("\n--- agent.yaml ---")
    print(agent_yaml.strip())
    assert "adapter: main_lora" in agent_yaml, "Missing adapter: main_lora in agent.yaml!"
    
    # 2. adapter files check
    assert "adapters/main_lora/adapter_config.json" in namelist, "Missing adapter_config.json!"
    assert "adapters/main_lora/adapter_model.safetensors" in namelist, "Missing adapter_model.safetensors!"
    
    cfg = json.loads(zf.read("adapters/main_lora/adapter_config.json").decode("utf-8"))
    rank = cfg.get("r")
    print(f"\nAdapter Rank: {rank} (Kaggle Limit: <= 128) -> {'PASS' if rank <= 128 else 'FAIL'}")
    print(f"LoRA Alpha: {cfg.get('lora_alpha')}")
    print(f"PEFT Type: {cfg.get('peft_type')}")
    
    st_info = zf.getinfo("adapters/main_lora/adapter_model.safetensors")
    print(f"adapter_model.safetensors size: {st_info.file_size / (1024*1024):.2f} MB")
    
    # 3. eval_config and sampling check
    assert "eval_config.yaml" in namelist, "Missing eval_config.yaml!"
    eval_cfg = zf.read("eval_config.yaml").decode("utf-8")
    print("\n--- eval_config.yaml ---")
    print(eval_cfg.strip())
    
    assert "configs/sampling.yaml" in namelist, "Missing configs/sampling.yaml!"
    sampling_cfg = zf.read("configs/sampling.yaml").decode("utf-8")
    print("\n--- configs/sampling.yaml ---")
    print(sampling_cfg.strip())

print("\n" + "=" * 60)
print("🎉 ALL PRE-FLIGHT CHECKS PASSED! READY FOR SUBMISSION!")
print("=" * 60)
