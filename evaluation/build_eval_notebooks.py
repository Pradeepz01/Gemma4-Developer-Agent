import json
import base64
import copy
from pathlib import Path

# Load template notebook
template_path = Path("kaggle_notebook/notebookbb58a24cbc.ipynb")
with open(template_path, "r", encoding="utf-8") as f:
    template_nb = json.load(f)

# Read base64 for V2 and V4
with open("submission_v2.zip", "rb") as f:
    v2_b64 = base64.b64encode(f.read()).decode("utf-8")

with open("submission_v4.zip", "rb") as f:
    v4_b64 = base64.b64encode(f.read()).decode("utf-8")

def create_eval_cell_source(zip_b64, label):
    code = f'''# %% [2] Deploy Autonomous Fast-Path Agent Core ({label})
import io
import os
import shutil
import zipfile
import base64
from pathlib import Path

AGENT_DIR = Path("/kaggle/working/my_agent")
ZIP_PATH = Path("/kaggle/working/submission.zip")

EMBEDDED_ZIP_B64 = """{zip_b64}"""

def deploy_agent():
    AGENT_DIR.mkdir(parents=True, exist_ok=True)
    for item in AGENT_DIR.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
            
    print(f"📦 Deploying embedded validated submission archive ({label})...")
    zip_bytes = base64.b64decode(EMBEDDED_ZIP_B64.strip())
    with open(ZIP_PATH, "wb") as f:
        f.write(zip_bytes)
        
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        zf.extractall(AGENT_DIR)
        for f in zf.namelist():
            print(f"   • {{f}}")
            
    print(f"💾 Active submission archive: {{ZIP_PATH}}")

deploy_agent()
'''
    return [line + "\n" for line in code.splitlines()]

# --- 1. Build eval_v2_baseline ---
v2_dir = Path("eval_v2_baseline")
v2_dir.mkdir(parents=True, exist_ok=True)

nb_v2 = copy.deepcopy(template_nb)
nb_v2["cells"][1]["source"] = create_eval_cell_source(v2_b64, "V2 Baseline 0.08")

with open(v2_dir / "notebook_v2_eval.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb_v2, f, indent=1)

meta_v2 = {
  "id": "saltice/eval-v2-baseline-008",
  "title": "eval-v2-baseline-008",
  "code_file": "notebook_v2_eval.ipynb",
  "language": "python",
  "kernel_type": "notebook",
  "is_private": True,
  "enable_gpu": True,
  "enable_tpu": False,
  "enable_internet": False,
  "keywords": ["gpu"],
  "dataset_sources": ["metric/gemma-4-developer-agent-wheelhouse"],
  "competition_sources": ["gemma-4-developer-agent"],
  "model_sources": ["google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2"],
  "machine_shape": "NvidiaL4",
  "docker_image": "gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461"
}
with open(v2_dir / "kernel-metadata.json", "w", encoding="utf-8") as f:
    json.dump(meta_v2, f, indent=2)

print("Created eval_v2_baseline")

# --- 2. Build eval_v4_surgical ---
v4_dir = Path("eval_v4_surgical")
v4_dir.mkdir(parents=True, exist_ok=True)

nb_v4 = copy.deepcopy(template_nb)
nb_v4["cells"][1]["source"] = create_eval_cell_source(v4_b64, "V4 Surgical Fixes")

with open(v4_dir / "notebook_v4_eval.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb_v4, f, indent=1)

meta_v4 = {
  "id": "saltice/eval-v4-surgical-fixes",
  "title": "eval-v4-surgical-fixes",
  "code_file": "notebook_v4_eval.ipynb",
  "language": "python",
  "kernel_type": "notebook",
  "is_private": True,
  "enable_gpu": True,
  "enable_tpu": False,
  "enable_internet": False,
  "keywords": ["gpu"],
  "dataset_sources": ["metric/gemma-4-developer-agent-wheelhouse"],
  "competition_sources": ["gemma-4-developer-agent"],
  "model_sources": ["google/gemma-4/Other/gemma-4-31b-it-qat-w4a16-ct/2"],
  "machine_shape": "NvidiaL4",
  "docker_image": "gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461"
}
with open(v4_dir / "kernel-metadata.json", "w", encoding="utf-8") as f:
    json.dump(meta_v4, f, indent=2)

print("Created eval_v4_surgical")
