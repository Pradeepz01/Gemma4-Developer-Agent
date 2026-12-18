import os
import sys
import json
import shutil
import zipfile
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = Path(r"d:\USEME FOLDER\ANTIGRAVITY")
SUBMISSION_DIR = BASE_DIR / "submission"
ADAPTERS_DIR = SUBMISSION_DIR / "adapters"
OUTPUT_LORA_ZIP = BASE_DIR / "submission_v12_lora.zip"
OUTPUT_PURE_ZIP = BASE_DIR / "submission_v12_pure.zip"
OUTPUT_MAIN_ZIP = BASE_DIR / "submission.zip"

def package_zip(source_dir: Path, output_zip: Path, exclude_dirs=None):
    if exclude_dirs is None:
        exclude_dirs = []
    
    total_bytes = 0
    with zipfile.ZipFile(output_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(source_dir):
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            for f in files:
                fp = Path(root) / f
                rel_path = fp.relative_to(source_dir)
                zf.write(fp, rel_path)
                total_bytes += fp.stat().st_size

    total_mb = total_bytes / (1024 * 1024)
    zip_mb = output_zip.stat().st_size / (1024 * 1024)
    print(f"  ✓ Created {output_zip.name}: {zip_mb:.2f} MB (uncompressed: {total_mb:.2f} MB)")
    return zip_mb

def main():
    print("=" * 70)
    print("🏆 PACKAGING V12 CHAMPIONSHIP SUBMISSIONS")
    print("=" * 70)

    # 1. Package LoRA version
    print("\n[1/2] Packaging V12 LoRA Build (with main_lora adapter)...")
    agent_yaml = SUBMISSION_DIR / "agent.yaml"
    yaml_text = agent_yaml.read_text(encoding="utf-8")
    if "adapter: main_lora" not in yaml_text:
        lines = yaml_text.splitlines()
        new_lines = []
        for line in lines:
            new_lines.append(line)
            if line.strip().startswith("model:"):
                new_lines.append("adapter: main_lora")
        agent_yaml.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        
    package_zip(SUBMISSION_DIR, OUTPUT_LORA_ZIP)

    # 2. Package Pure version (no adapter in YAML, adapters/ excluded)
    print("\n[2/2] Packaging V12 Pure Build (zero LoRA bugs, calibrated TFD framework)...")
    pure_lines = [l for l in yaml_text.splitlines() if not l.strip().startswith("adapter:")]
    agent_yaml.write_text("\n".join(pure_lines) + "\n", encoding="utf-8")
    
    package_zip(SUBMISSION_DIR, OUTPUT_PURE_ZIP, exclude_dirs=["adapters"])

    # Default to Pure for submission.zip (safest, highest verified scoring architecture)
    shutil.copy2(OUTPUT_PURE_ZIP, OUTPUT_MAIN_ZIP)
    print(f"\n✓ Staged {OUTPUT_PURE_ZIP.name} as primary {OUTPUT_MAIN_ZIP.name}")

    # Restore adapter in YAML for submission directory completeness
    agent_yaml.write_text(yaml_text, encoding="utf-8")
    print("✓ Restored agent.yaml in submission directory")

    print("\n🎉 Both championship packages are ready for deployment!")

if __name__ == "__main__":
    main()
