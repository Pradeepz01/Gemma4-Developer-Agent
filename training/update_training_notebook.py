import json
from pathlib import Path

def update_notebook():
    nb_path = Path("kaggle_kernel_deploy/gemma4-lora-swe-finetuning.ipynb")
    nb = json.loads(nb_path.read_text(encoding="utf-8"))

    for cell in nb["cells"]:
        if cell.get("cell_type") == "code":
            source = "".join(cell.get("source", []))
            if "has_clippable" in source:
                new_source = [
                    "# 5. Load Model & Setup QLoRA (50/50 Balanced Split across 2x T4)\n",
                    "os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'\n",
                    "gc.collect()\n",
                    "if torch.cuda.is_available():\n",
                    "    torch.cuda.empty_cache()\n",
                    "\n",
                    "import transformers.modeling_utils\n",
                    "transformers.modeling_utils.caching_allocator_warmup = lambda *args, **kwargs: None\n",
                    "\n",
                    "tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_NAME, trust_remote_code=True)\n",
                    "if tokenizer.pad_token is None:\n",
                    "    tokenizer.pad_token = tokenizer.eos_token\n",
                    "\n",
                    "bnb_config = BitsAndBytesConfig(\n",
                    "    load_in_4bit=True,\n",
                    "    bnb_4bit_quant_type='nf4',\n",
                    "    bnb_4bit_compute_dtype=torch.float16,\n",
                    "    bnb_4bit_use_double_quant=True\n",
                    ")\n",
                    "\n",
                    "max_memory = {0: '9.5GiB', 1: '9.5GiB', 'cpu': '30GiB'} if torch.cuda.device_count() > 1 else None\n",
                    "\n",
                    "model = AutoModelForCausalLM.from_pretrained(\n",
                    "    BASE_MODEL_NAME,\n",
                    "    quantization_config=bnb_config,\n",
                    "    device_map='auto',\n",
                    "    max_memory=max_memory,\n",
                    "    trust_remote_code=True,\n",
                    "    dtype=torch.float16\n",
                    ")\n",
                    "\n",
                    "model.enable_input_require_grads()\n",
                    "model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant': False})\n",
                    "\n",
                    "for name, module in model.named_modules():\n",
                    "    if 'norm' in name.lower():\n",
                    "        module.to(torch.float32)\n",
                    "\n",
                    "print('Configuring LoRA target modules strictly for language model...')\n",
                    "target_modules = [\n",
                    "    'q_proj', 'k_proj', 'v_proj', 'o_proj',\n",
                    "    'gate_proj', 'up_proj', 'down_proj'\n",
                    "]\n",
                    "\n",
                    "lora_config = LoraConfig(\n",
                    "    r=LORA_RANK,\n",
                    "    lora_alpha=LORA_ALPHA,\n",
                    "    target_modules=target_modules,\n",
                    "    exclude_modules=['*vision_tower*', '*vision_embedder*'],\n",
                    "    layers_to_transform=list(range(60)),\n",
                    "    lora_dropout=LORA_DROPOUT,\n",
                    "    bias='none',\n",
                    "    task_type='CAUSAL_LM'\n",
                    ")\n",
                    "\n",
                    "model = get_peft_model(model, lora_config)\n",
                    "model.print_trainable_parameters()\n",
                    "\n",
                    "trainable_names = [n for n, p in model.named_parameters() if p.requires_grad]\n",
                    "has_vision = any('vision' in n.lower() for n in trainable_names)\n",
                    "has_lm = any('language_model' in n.lower() or 'layers' in n.lower() for n in trainable_names)\n",
                    "print('Trainable tensors:', len(trainable_names), 'Has vision:', has_vision, 'Has LM:', has_lm)\n",
                    "assert not has_vision, 'CRITICAL: Vision tower weights detected in LoRA!'\n",
                    "assert has_lm, 'CRITICAL: No language model weights detected!'\n"
                ]
                cell["source"] = new_source
                print("Found and replaced Cell 5 source.")
                break

    nb_path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    print("Saved kaggle_kernel_deploy/gemma4-lora-swe-finetuning.ipynb successfully.")

if __name__ == "__main__":
    update_notebook()
