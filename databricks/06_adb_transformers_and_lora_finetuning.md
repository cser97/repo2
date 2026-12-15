# Azure Databricks Playbook: 06 Transformers, PyTorch & LoRA Fine-Tuning
================================================================================

A comprehensive, production-grade reference guide for Hugging Face transformer inference, 
low-level PyTorch tensor operations, Zero-Shot Natural Language Inference (NLI) classification, 
and Parameter-Efficient Fine-Tuning (PEFT / LoRA) using Hugging Face Trainer in Azure Databricks.

---

### Section Index & Table of Contents

#### 1. Transformer Inference & PyTorch Tensors (Section 15)
* **[15.1. Hugging Face Pipeline Abstraction for High-Throughput Inference](#151-pipeline-inference)**
* **[15.2. Low-Level PyTorch Model Loading, Tokenization & Softmax Logits](#152-pytorch-tensor-inference)**
* **[15.3. Zero-Shot Multi-Class Classification via BART-MNLI](#153-zero-shot-classification)**

#### 2. Parameter-Efficient Fine-Tuning (PEFT / LoRA) (Section 15 Cont.)
* **[15.4. Environment Setup: PEFT, Datasets & Accelerate](#154-peft-environment-setup)**
* **[15.5. Domain Training Dataset Formatting & Tokenization](#155-training-dataset-preparation)**
* **[15.6. LoRA Adapter Architecture & Rank Decomposition Mathematical Theory](#156-lora-adapter-architecture)**
* **[15.7. Training Execution & Evaluation with Hugging Face Trainer](#157-training-execution)**
* **[15.8. PEFT Production Rules & Resource Footprint Benchmark](#158-peft-production-rules)**

---

## 1. Transformer Inference & PyTorch Tensors (Section 15)

### 15.1. Hugging Face Pipeline Abstraction for High-Throughput Inference

#### Concept & Operational Simplicity
The Hugging Face `pipeline()` abstraction encapsulates the entire deep learning workflow 
(raw string preprocessing, tokenization, forward tensor pass through transformer layers, and 
post-processing softmax) into a high-level Python function.

#### Production Python Syntax
```python
import torch
from transformers import pipeline

# Configure sentiment classification pipeline on CPU (-1) or GPU (0)
device = 0 if torch.cuda.is_available() else -1
classifier = pipeline(
    task="sentiment-analysis",
    model="distilbert-base-uncased-finetuned-sst-2-english",
    device=device
)

# Batch inference over enterprise data engineering feedback
inputs = [
    "Delta Lake Liquid Clustering drastically reduced query runtimes and eliminated small files.",
    "The streaming job crashed due to unhandled OOM errors and lack of memory backpressure."
]

results = classifier(inputs)
for text, res in zip(inputs, results):
    print(f"[{res['label']}] (Score: {res['score']:.4f}) -> {text[:60]}...")
```

---

### 15.2. Low-Level PyTorch Model Loading, Tokenization & Softmax Logits

#### Mechanics & Execution DAG
In custom production scoring microservices, direct PyTorch loading is required to optimize 
tensor batching, manipulate attention masks, and extract raw logit vectors before classification.

```
[ Raw String Input ] ──> AutoTokenizer ──> [ input_ids & attention_mask Tensors ]
                                                                │
                                                                ▼
                                                [ Transformer Forward Pass ]
                                                                │
                                                                ▼
                                                [ Raw Logits (Unnormalized) ]
                                                                │
                                                                ▼
                                                  torch.softmax(logits, dim=-1)
                                                                │
                                                                ▼
                                                [ Probabilities (Sum = 1.0) ]
```

#### Production PyTorch Syntax
```python
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

model_name = "distilbert-base-uncased-finetuned-sst-2-english"

# 1. Load tokenizer and sequence classification head explicitly
tokenizer = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForSequenceClassification.from_pretrained(model_name)
model.eval()  # Freeze layers into evaluation inference mode (disables dropout)

# 2. Tokenize text into PyTorch tensor batches
input_text = "Adaptive Query Execution dynamically coalesced 200 shuffle partitions."
inputs = tokenizer(
    input_text,
    return_tensors="pt",
    padding=True,
    truncation=True,
    max_length=128
)

# 3. Execute forward tensor pass with disabled gradient calculation (saves VRAM)
with torch.no_grad():
    outputs = model(**inputs)
    logits = outputs.logits

# 4. Convert unnormalized logits into normalized class probabilities
probabilities = torch.softmax(logits, dim=-1).squeeze().tolist()
id2label = model.config.id2label

for idx, prob in enumerate(probabilities):
    print(f"Class: {id2label[idx]:10s} | Probability: {prob:.4f}")
```

---

### 15.3. Zero-Shot Multi-Class Classification via BART-MNLI

#### Mechanics & Natural Language Inference (NLI)
Zero-Shot classification categorizes text into candidate labels without model training. 
It formulates the problem as **Premise-Hypothesis Entailment** using models trained on Natural 
Language Inference (`facebook/bart-large-mnli`).
* **Premise:** Input text (e.g. *"We need to optimize our cloud storage costs"*).
* **Hypothesis Template:** *"This text is about {candidate_label}"*.
* The model computes the entailment probability between premise and hypothesis.

#### Production Python Syntax
```python
from transformers import pipeline

# Load Zero-Shot NLI classifier
zero_shot_classifier = pipeline(
    task="zero-shot-classification",
    model="facebook/bart-large-mnli",
    device=0 if torch.cuda.is_available() else -1
)

sequence = "We migrated our tables from Hive partitionBy to Liquid Clustering to solve data skew."
candidate_labels = ["Cloud Storage & Layout", "Compute & Clusters", "Security & IAM", "Networking"]

prediction = zero_shot_classifier(
    sequence,
    candidate_labels,
    multi_label=False  # Mutual exclusivity across candidate labels
)

print(f"Top Category: {prediction['labels'][0]} (Confidence: {prediction['scores'][0]:.4f})")
```

---

## 2. Parameter-Efficient Fine-Tuning (PEFT / LoRA) (Section 15 Cont.)

### 15.4. Environment Setup: PEFT, Datasets & Accelerate

#### Package Installation
Fine-tuning open-source models on Databricks clusters requires the Hugging Face `peft`, `datasets`, 
and `accelerate` libraries.

```python
# Install PEFT framework into notebook runtime
%pip install -q peft==0.12.0 datasets==2.20.0 accelerate==0.33.0
dbutils.library.restartPython()
```

---

### 15.5. Domain Training Dataset Formatting & Tokenization

#### Mechanics & Dataset Arrow Structuring
Fine-tuning requires domain text samples paired with discrete numerical labels (`label: 0, 1, 2`). 
Hugging Face `Dataset` structures data in memory using Apache Arrow tables.

#### Production Python Syntax
```python
from datasets import Dataset
from transformers import AutoTokenizer

# 1. Define enterprise labeled training data
raw_data = {
    "text": [
        "Dynamic partition pruning skips folders in ADLS storage during Delta reads.",
        "Liquid Clustering uses Hilbert space-filling curves to avoid partition skew.",
        "Adaptive Query Execution changes SortMergeJoin to BroadcastHashJoin dynamically.",
        "Photon vectorized C++ execution engine optimizes SQL CPU pipeline scans.",
        "Unity Catalog grants fine-grained column masks using dynamic SQL views.",
        "Secret scopes backed by Azure Key Vault prevent token credential exposure."
    ],
    "label": [0, 0, 1, 1, 2, 2]  # 0: Storage, 1: Compute, 2: Security
}

raw_dataset = Dataset.from_dict(raw_data)

# 2. Tokenize training dataset with padding and truncation
tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")

def preprocess_function(examples):
    return tokenizer(examples["text"], padding="max_length", truncation=True, max_length=64)

tokenized_dataset = raw_dataset.map(preprocess_function, batched=True)
split_dataset = tokenized_dataset.train_test_split(test_size=0.33, seed=42)
print("Training Dataset:", split_dataset["train"])
```

---

### 15.6. LoRA Adapter Architecture & Rank Decomposition Mathematical Theory

#### Mathematical Theory of Low-Rank Adaptation (LoRA)
Full fine-tuning updates all weights $W_0 \in \mathbb{R}^{d \times k}$ of a pre-trained model:
$$W = W_0 + \Delta W$$
This requires massive GPU VRAM to store optimizer states (AdamW tracks 1st and 2nd momentum states 
for all parameters).

LoRA freezes the base pre-trained weight matrix $W_0$ and decomposes the weight update $\Delta W$ 
into two low-rank matrices:
$$\Delta W = B \cdot A$$
where $B \in \mathbb{R}^{d \times r}$ and $A \in \mathbb{R}^{r \times k}$, with rank $r \ll \min(d, k)$.

```
                      +-------------------+
                      |   Pre-trained W0  |  (Frozen: No gradients)
                      |   (d x k matrix)  |
                      +-------------------+
                                │
   Input x ───┬─────────────────┴───────────────── (+) ───> Output h
              │                                    │
              │     +-----------------------+      │
              └───> | Matrix A (r x k)      | ─────┘
                    | (Gaussian init)       |
                    +-----------------------+
                                │
                    +-----------------------+
                    | Matrix B (d x r)      |  (Trainable adapters: r << d)
                    | (Zero init)           |
                    +-----------------------+
```

#### Scaling Factor
The forward pass scales adapter outputs by $\frac{\alpha}{r}$:
$$h = W_0 x + \frac{\alpha}{r} (B A x)$$
where $\alpha$ is a constant scaling hyperparameter. Setting $\alpha = 2r$ or $4r$ ensures numerical stability.

#### Production Python Syntax
```python
from peft import LoraConfig, TaskType, get_peft_model
from transformers import AutoModelForSequenceClassification

# 1. Base model initialization
base_model = AutoModelForSequenceClassification.from_pretrained(
    "distilbert-base-uncased",
    num_labels=3,
    id2label={0: "Storage", 1: "Compute", 2: "Security"},
    label2id={"Storage": 0, "Compute": 1, "Security": 2}
)

# 2. Configure LoRA adapter hyperparameters
peft_config = LoraConfig(
    task_type=TaskType.SEQ_CLS,
    r=8,                                       # Rank dimension (r << 768)
    lora_alpha=32,                             # Scaling factor (multiplier = alpha/r = 4.0)
    lora_dropout=0.1,                          # Dropout regularization on adapter layers
    target_modules=["q_lin", "v_lin"],         # Inject adapters into Query & Value projections
    bias="none"
)

# 3. Wrap base model into PEFT adapter container
peft_model = get_peft_model(base_model, peft_config)
peft_model.print_trainable_parameters()
# Output: trainable params: 149,763 || all params: 67,105,539 || trainable%: 0.2232%
```

---

### 15.7. Training Execution & Evaluation with Hugging Face Trainer

#### Trainer Execution Lifecycle
Hugging Face `Trainer` orchestrates batching, gradient clipping, forward passes, cross-entropy loss computation, backpropagation over the trainable adapter matrices, and epoch-end evaluation. Calling `save_pretrained()` writes only the lightweight LoRA adapter weights (<15 MB) instead of duplicating the entire base model, keeping checkpoint storage cheap and fast to swap at serving time.

#### Production Python Syntax
```python
import numpy as np
import evaluate
from transformers import TrainingArguments, Trainer

# Evaluation metric function
accuracy_metric = evaluate.load("accuracy")

def compute_metrics(eval_pred):
    predictions, labels = eval_pred
    preds = np.argmax(predictions, axis=1)
    return accuracy_metric.compute(predictions=preds, references=labels)

# Configure training arguments
training_args = TrainingArguments(
    output_dir="/tmp/practice/lora_checkpoints",
    learning_rate=3e-4,
    per_device_train_batch_size=2,
    per_device_eval_batch_size=2,
    num_train_epochs=5,
    weight_decay=0.01,
    evaluation_strategy="epoch",
    save_strategy="epoch",
    logging_steps=1,
    load_best_model_at_end=True,
    report_to="none"
)

# Instantiate Trainer and begin training loop
trainer = Trainer(
    model=peft_model,
    args=training_args,
    train_dataset=split_dataset["train"],
    eval_dataset=split_dataset["test"],
    tokenizer=tokenizer,
    compute_metrics=compute_metrics
)

trainer.train()

# Save lightweight LoRA adapter weights (<15 MB) to Unity Catalog Volume
peft_model.save_pretrained("/Volumes/catalog_prod/models/lora_distilbert_classifier")
print("LoRA adapter weights saved successfully.")
```

---

### 15.8. PEFT Production Rules & Resource Footprint Benchmark

#### Resource Footprint Comparison
| Metric | Full Fine-Tuning | LoRA Fine-Tuning ($r=8$) | QLoRA (4-bit + LoRA) |
| :--- | :--- | :--- | :--- |
| **Trainable Parameters** | 100% (e.g., 7 Billion) | **0.1% to 0.5%** (~20M) | **0.1% to 0.5%** (~20M) |
| **GPU Memory (7B Model)**| 56 GB to 80 GB (A100) | **16 GB to 24 GB** (A10G) | **< 10 GB** (T4 / RTX 4090) |
| **Storage Checkpoint Size** | 14 GB to 28 GB per epoch | **< 50 MB** per adapter | **< 50 MB** per adapter |
| **Catastrophic Forgetting**| High risk | Virtually eliminated | Virtually eliminated |

#### Production Decision Rules
* **Rank Sizing:** For classification, set $r=8$; for complex generative reasoning or coding, set $r=16$ or $r=32$.
* **Target Modules:** Always target attention query and value projection matrices (`q_proj`, `v_proj`).
* **Adapter Hot-Swapping:** Deploy a single shared base model on a Model Serving endpoint and load 
  multiple tenant-specific LoRA adapters dynamically at runtime based on incoming request headers.
