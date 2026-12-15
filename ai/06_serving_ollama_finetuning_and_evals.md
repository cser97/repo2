# 06 — Ollama, FastAPI SSE, LoRA & RAG Triad Evals (`T9–T11, T13`)

## 1. Local SLMs via Ollama (`T9`)

When privacy rules, air-gapped networks, or token budgets block cloud APIs, Ollama lets you run small language models locally with zero per-token cost. The bash commands pull `llama3.2:3b`, test a one-line prompt from the CLI, and list installed local models. The Python block posts the same chat payload to Ollama's local REST endpoint (`http://localhost:11434/api/chat`) with `stream: False` and prints the returned message text.

```bash
# Pull, run, and build a custom Modelfile
ollama pull llama3.2:3b
ollama run llama3.2:3b "Explain Delta Lake ACID in one line"
ollama list
```

```python
# Local HTTP call (air-gapped / $0 tokens)
import httpx

resp = httpx.post(
    "http://localhost:11434/api/chat",
    json={
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": "What is RRF?"}],
        "stream": False,
    },
    timeout=60,
)
print(resp.json()["message"]["content"])
```

## 2. FastAPI Real-Time SSE Token Streaming (`T10`)

Waiting for an entire LLM answer before responding makes chat UIs feel slow and unresponsive. `sse_tokens` is an async generator that yields each word as a JSON-encoded Server-Sent Events (`data: ...\n\n`) frame, ending with a `status: done` event. The `/chat/stream` POST endpoint wraps that generator in FastAPI's `StreamingResponse` with `media_type="text/event-stream"` so clients render tokens incrementally as they arrive.

```python
import asyncio
import json
from typing import AsyncGenerator
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

app = FastAPI()

class ChatReq(BaseModel):
    query: str

async def sse_tokens(query: str) -> AsyncGenerator[str, None]:
    for word in f"Streaming answer for: {query}".split():
        yield f"data: {json.dumps({'token': word + ' ', 'status': 'streaming'})}\n\n"
        await asyncio.sleep(0.01)
    yield f"data: {json.dumps({'status': 'done'})}\n\n"

@app.post("/chat/stream")
async def chat_stream(req: ChatReq):
    return StreamingResponse(sse_tokens(req.query), media_type="text/event-stream")
```

## 3. LoRA / QLoRA Fine-Tuning Setup (`PEFT`, `T11`)

Full fine-tuning of even a 3B parameter model demands far more VRAM than a single consumer GPU provides. `BitsAndBytesConfig` loads the base Llama model in 4-bit `nf4` precision with double quantization to slash memory footprint. `LoraConfig` then attaches small trainable low-rank adapters (`r=16`, `lora_alpha=32`) only to `q_proj` and `v_proj` attention weights, letting you fine-tune a tiny fraction of total parameters.

```python
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, BitsAndBytesConfig

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained("meta-llama/Llama-3.2-3B-Instruct", quantization_config=bnb)

lora_cfg = LoraConfig(
    r=16,                          # adapter rank (low = fewer trainable params)
    lora_alpha=32,                 # scaling factor (often 2 * r)
    lora_dropout=0.05,
    target_modules=["q_proj", "v_proj"],
    task_type="CAUSAL_LM",
)
model = get_peft_model(model, lora_cfg)
model.print_trainable_parameters()
```

## 4. Minimal RAG Triad Evaluation (`T13`)

Spot-checking a few chats manually misses regressions when you change chunk sizes, prompts, or retrieval weights. `evaluate_rag_triad` computes three quick lexical proxy metrics without calling an LLM judge: `faithfulness` (answer token overlap with retrieved context), `answer_relevance` (query token overlap with answer), and `context_precision` (mean reciprocal rank of chunks containing `gold_keywords`). Treat these scores as fast CI smoke tests alongside deeper LLM-as-a-judge or human evals.

```python
import re

def _tokens(text: str) -> set[str]:
    stop = {"the", "a", "an", "is", "are", "of", "to", "in", "for", "and", "or", "on"}
    return {w for w in re.findall(r"\b[a-z0-9]+\b", text.lower()) if w not in stop and len(w) > 1}

def evaluate_rag_triad(query: str, answer: str, contexts: list[str], gold_keywords: list[str]) -> dict:
    a_tok, q_tok = _tokens(answer), _tokens(query)
    c_tok = set().union(*(_tokens(c) for c in contexts)) if contexts else set()
    faithfulness = len(a_tok & c_tok) / max(len(a_tok), 1)
    relevance = len(q_tok & a_tok) / max(len(q_tok), 1)
    hits = [1 / i for i, c in enumerate(contexts, 1) if any(k.lower() in c.lower() for k in gold_keywords)]
    precision = sum(hits) / max(len(hits), 1) if hits else 0.0
    return {
        "faithfulness": round(faithfulness, 3),
        "answer_relevance": round(relevance, 3),
        "context_precision": round(precision, 3),
    }
```

## 5. Run Docker + vLLM Serving (`T13`)

Local dev runners like Ollama are not built for high-concurrency GPU serving with continuous batching and KV-cache paging. This Docker command launches the official `vllm/vllm-openai` image with GPU access on port `8000`, loading `Llama-3.2-3B-Instruct` with an 8192-token context cap. Once up, it exposes an OpenAI-compatible HTTP endpoint that existing SDKs can target by swapping the base URL.

```bash
docker run --gpus all -p 8000:8000 \
  vllm/vllm-openai:latest \
  --model meta-llama/Llama-3.2-3B-Instruct \
  --max-model-len 8192
```
