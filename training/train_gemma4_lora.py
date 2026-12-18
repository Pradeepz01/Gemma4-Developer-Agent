"""
Gemma 4 SWE-Agent LoRA Fine-Tuning Script with SFT Loss Masking.

Designed for Kaggle GPU environments (2x T4 or 1x A100 / H100 / RTX 4090).
Trains a lightweight Rank-16 LoRA adapter on curated multi-turn SWE trajectories.
Computes cross-entropy loss exclusively on agent reasoning (<thought>) and tool actions (<tool_call>),
masking out repository problem statements and environment tool responses.
"""

import os
import sys
import json
import torch
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Dict, List
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig,
    TrainingArguments,
    Trainer,
    DataCollatorForSeq2Seq
)
from peft import (
    LoraConfig,
    get_peft_model,
    prepare_model_for_kbit_training
)

# ---------------------------------------------------------------------------
# Hyperparameters & Paths
# ---------------------------------------------------------------------------
BASE_MODEL_NAME = os.getenv("BASE_MODEL", "google/gemma-4-31b-it")
DATASET_PATH = Path(os.getenv("DATASET_PATH", "dataset/gemma4_sft_trajectories.jsonl"))
OUTPUT_ADAPTER_DIR = Path(os.getenv("OUTPUT_ADAPTER_DIR", "submission/adapters/main_lora"))
MAX_SEQ_LENGTH = int(os.getenv("MAX_SEQ_LENGTH", "4096"))
LORA_RANK = int(os.getenv("LORA_RANK", "16"))
LORA_ALPHA = int(os.getenv("LORA_ALPHA", "32"))
LORA_DROPOUT = float(os.getenv("LORA_DROPOUT", "0.05"))
LEARNING_RATE = float(os.getenv("LEARNING_RATE", "2e-4"))
NUM_EPOCHS = int(os.getenv("NUM_EPOCHS", "3"))
GRAD_ACCUM_STEPS = int(os.getenv("GRAD_ACCUM_STEPS", "8"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "1"))

def load_trajectory_dataset(jsonl_path: Path) -> List[Dict[str, Any]]:
    """Loads trajectories and validates structure."""
    if not jsonl_path.exists():
        raise FileNotFoundError(f"Dataset not found at {jsonl_path}")
    
    records = []
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    print(f"Loaded {len(records)} trajectories from {jsonl_path}")
    return records

class LossMaskingDataCollator:
    """
    Constructs tokenized input_ids and labels with loss masking.
    Labels for non-trainable segments (user problem statement, tool responses) are masked with -100.
    Labels for trainable segments (model thoughts, tool calls) match input_ids.
    """
    def __init__(self, tokenizer, max_length: int = 4096):
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __call__(self, batch: List[Dict[str, Any]]) -> Dict[str, torch.Tensor]:
        input_ids_list = []
        labels_list = []
        attention_mask_list = []

        for item in batch:
            segments = item.get("segments", [])
            item_input_ids = []
            item_labels = []

            for seg in segments:
                text = seg.get("text", "")
                trainable = seg.get("trainable", False)
                seg_tokens = self.tokenizer.encode(text, add_special_tokens=False)

                item_input_ids.extend(seg_tokens)
                if trainable:
                    item_labels.extend(seg_tokens)
                else:
                    item_labels.extend([-100] * len(seg_tokens))

            # Truncate to max sequence length from the left or right (preserving initial instruction + final steps)
            if len(item_input_ids) > self.max_length:
                # Keep first 512 tokens (system & problem statement) and last (max_length - 512) tokens
                head_len = min(512, len(item_input_ids))
                tail_len = self.max_length - head_len
                item_input_ids = item_input_ids[:head_len] + item_input_ids[-tail_len:]
                item_labels = item_labels[:head_len] + item_labels[-tail_len:]

            attention_mask = [1] * len(item_input_ids)

            input_ids_list.append(torch.tensor(item_input_ids, dtype=torch.long))
            labels_list.append(torch.tensor(item_labels, dtype=torch.long))
            attention_mask_list.append(torch.tensor(attention_mask, dtype=torch.long))

        # Pad dynamically to the longest sequence in the batch
        pad_token_id = self.tokenizer.pad_token_id if self.tokenizer.pad_token_id is not None else 0
        input_ids_padded = torch.nn.utils.rnn.pad_sequence(input_ids_list, batch_first=True, padding_value=pad_token_id)
        labels_padded = torch.nn.utils.rnn.pad_sequence(labels_list, batch_first=True, padding_value=-100)
        attention_mask_padded = torch.nn.utils.rnn.pad_sequence(attention_mask_list, batch_first=True, padding_value=0)

        return {
            "input_ids": input_ids_padded,
            "labels": labels_padded,
            "attention_mask": attention_mask_padded
        }

def train():
    print("=" * 70)
    print("🧠 GEMMA 4 SWE-AGENT LoRA FINE-TUNING")
    print("=" * 70)
    print(f"Base Model:       {BASE_MODEL_NAME}")
    print(f"Dataset Path:     {DATASET_PATH}")
    print(f"Output Adapter:   {OUTPUT_ADAPTER_DIR}")
    print(f"LoRA Rank (r):    {LORA_RANK} (Alpha: {LORA_ALPHA})")
    print(f"Epochs:           {NUM_EPOCHS}")
    print(f"Effective Batch:  {BATCH_SIZE * GRAD_ACCUM_STEPS}")
    print("=" * 70)

    # 1. Load Tokenizer
    print("\n[1/5] Loading Tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_NAME, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    # 2. Load Quantized Base Model (QLoRA 4-bit)
    print("\n[2/5] Loading 4-Bit Base Model...")
    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
    
    # Disable Transformers 4.49+ dummy caching allocator warmup which tries to allocate 9.4GB at once
    import transformers.modeling_utils
    transformers.modeling_utils.caching_allocator_warmup = lambda *args, **kwargs: None

    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True
    )
    
    # Balanced 50/50 GPU memory allocation across both Tesla T4 GPUs (9.5GB on each, leaving 5GB free headroom)
    max_memory = None
    if torch.cuda.is_available() and torch.cuda.device_count() > 1:
        max_memory = {0: "9.5GiB", 1: "9.5GiB", "cpu": "30GiB"}

    device_map = "auto" if torch.cuda.is_available() else None
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_NAME,
        quantization_config=bnb_config,
        device_map=device_map,
        max_memory=max_memory,
        trust_remote_code=True,
        dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    )

    # 3. Prepare Model for PEFT (Safe Norm-Only Upcast for Gemma 256k Vocab)
    print("\n[3/5] Setting up Gradient Checkpointing & Norm Projections...")
    model.enable_input_require_grads()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    # Only upcast RMSNorm / LayerNorm to float32 for numeric stability (avoids 5.25GB embedding upcast OOM)
    for name, module in model.named_modules():
        if "norm" in name.lower():
            module.to(torch.float32)

    # Target strictly the language model layers and completely exclude vision tower
    # In Gemma 4, vision tower uses ClippableLinear (*.linear) whereas language_model uses standard Linear
    # Targeting *.linear caused PEFT to match ONLY vision tower and 0 language model weights!
    print("Configuring LoRA target modules for language model...")
    target_modules = [
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj"
    ]

    lora_config = LoraConfig(
        r=LORA_RANK,
        lora_alpha=LORA_ALPHA,
        target_modules=target_modules,
        exclude_modules=["*vision_tower*", "*vision_embedder*"],
        layers_to_transform=list(range(60)),  # Target all 60 transformer layers to defeat Sandwich-RMSNorm attenuation
        lora_dropout=LORA_DROPOUT,
        bias="none",
        task_type="CAUSAL_LM"
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    # Verify that only language_model weights are trained and zero vision weights exist
    trainable_names = [n for n, p in model.named_parameters() if p.requires_grad]
    has_vision = any("vision" in n.lower() for n in trainable_names)
    has_lm = any("language_model" in n.lower() or "layers" in n.lower() for n in trainable_names)
    print(f"LoRA Target Verification: Trainable parameters = {len(trainable_names)}")
    print(f"  - Contains vision parameters: {has_vision}")
    print(f"  - Contains language model parameters: {has_lm}")
    assert not has_vision, "CRITICAL ERROR: Vision tower parameters found in LoRA adapter!"
    assert has_lm, "CRITICAL ERROR: No language model parameters found in LoRA adapter!"

    # 4. Prepare Dataset & Collator with Loss Masking
    print("\n[4/5] Preparing Dataset and Loss Masking Collator...")
    raw_data = load_trajectory_dataset(DATASET_PATH)
    train_dataset = Dataset.from_list(raw_data)
    collator = LossMaskingDataCollator(tokenizer=tokenizer, max_length=2048)

    # Patch Transformers loss function to calculate CrossEntropy ONLY on unmasked tokens
    # Bypasses the 4.0 GiB float32 logits allocation for Gemma 256k vocab
    import transformers.loss.loss_utils as loss_utils
    import torch.nn.functional as F

    def memory_efficient_loss(logits, labels, vocab_size, **kwargs):
        shift_logits = logits[..., :-1, :].contiguous().view(-1, vocab_size)
        shift_labels = labels[..., 1:].contiguous().view(-1)
        mask = (shift_labels != -100)
        if not mask.any():
            return torch.tensor(0.0, device=logits.device, requires_grad=True)
        return F.cross_entropy(shift_logits[mask].float(), shift_labels[mask])

    loss_utils.ForCausalLMLoss = memory_efficient_loss
    for m in [model, getattr(model, "base_model", None), getattr(getattr(model, "base_model", None), "model", None)]:
        if m is not None and hasattr(m, "loss_function"):
            m.loss_function = memory_efficient_loss

    # 5. Training Arguments & Trainer Loop
    print("\n[5/5] Launching Training Loop...")
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    training_args = TrainingArguments(
        output_dir="./lora_checkpoints",
        per_device_train_batch_size=BATCH_SIZE,
        gradient_accumulation_steps=GRAD_ACCUM_STEPS,
        learning_rate=LEARNING_RATE,
        lr_scheduler_type="cosine",
        warmup_steps=5,
        max_grad_norm=0.3,
        weight_decay=0.01,
        num_train_epochs=NUM_EPOCHS,
        fp16=False,
        bf16=False,
        optim="adamw_torch",
        gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        logging_steps=1,
        save_strategy="epoch",
        save_total_limit=1,
        remove_unused_columns=False,
        report_to="none"
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        data_collator=collator
    )

    trainer.train()

    # 6. Save Adapter for Kaggle Submission
    print("\n[Complete] Saving LoRA Adapter for Kaggle Submission...")
    OUTPUT_ADAPTER_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(OUTPUT_ADAPTER_DIR))
    tokenizer.save_pretrained(str(OUTPUT_ADAPTER_DIR))

    print(f"\nAdapter successfully exported to: {OUTPUT_ADAPTER_DIR}")
    for f in OUTPUT_ADAPTER_DIR.iterdir():
        print(f"  - {f.name} ({f.stat().st_size / (1024*1024):.2f} MB)")

if __name__ == "__main__":
    train()
