import json
import struct
import sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

safetensors_path = Path("kaggle_kernel_deploy/output/submission/adapters/main_lora/adapter_model.safetensors")

if not safetensors_path.exists():
    print(f"Error: {safetensors_path} does not exist.")
    sys.exit(1)

with open(safetensors_path, "rb") as f:
    header_size = struct.unpack("<Q", f.read(8))[0]
    header_bytes = f.read(header_size)
    header = json.loads(header_bytes.decode("utf-8"))

metadata = header.pop("__metadata__", None)
print("=" * 60)
print("🛡️ SAFETENSORS ADAPTER DEEP VERIFICATION")
print("=" * 60)
print(f"File: {safetensors_path}")
print(f"File size: {safetensors_path.stat().st_size / (1024*1024):.2f} MB")
print(f"Header size: {header_size} bytes")
print(f"Metadata: {metadata}")
print(f"Total weight tensors: {len(header)}")

vision_tensors = [k for k in header if "vision" in k.lower()]
lm_tensors = [k for k in header if ("language_model" in k.lower() or "layers" in k.lower()) and "vision" not in k.lower()]

print(f"\nTarget Architecture Audit:")
print(f"  - Vision tower tensors: {len(vision_tensors)}")
print(f"  - Language model tensors: {len(lm_tensors)}")

if vision_tensors:
    print(f"❌ FAIL: Detected {len(vision_tensors)} vision tower tensors! vLLM will fail at startup.")
else:
    print("✓ Vision Tower Cleanliness: PASS (Zero vision weights)")

if lm_tensors:
    print(f"✓ Language Model Weights: PASS ({len(lm_tensors)} tensors)")
else:
    print("❌ FAIL: Zero language model tensors found!")

lora_a_count = sum(1 for k in header if "lora_A" in k)
lora_b_count = sum(1 for k in header if "lora_B" in k)
print(f"\nLoRA A matrices: {lora_a_count}")
print(f"LoRA B matrices: {lora_b_count}")
print("✓ Symmetrical LoRA pair verification: PASS" if lora_a_count == lora_b_count and lora_a_count > 0 else "❌ MISMATCH")

print("\nSample Tensors:")
for i, (k, v) in enumerate(header.items()):
    if i < 5 or i > len(header) - 4:
        print(f"  [{i:3d}] {k}: dtype={v['dtype']}, shape={v['shape']}")
