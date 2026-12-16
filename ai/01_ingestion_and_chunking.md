# 01 — Ingestion & Chunking (`T1–T2`)

Prepare source text before splitting it into chunks. The output of these snippets is the input to the embedding and indexing examples in [02 — Embeddings & Vector Indexes](02_embeddings_and_vector_indexes.md).

## 1. Text Cleaning & PII Masking (`T1`)

Raw documents often contain inconsistent Unicode characters, stray whitespace, and sensitive data that should never enter a vector index or external LLM prompt. `clean_text` normalizes characters with `NFKC` and collapses extra spaces and blank lines so embeddings stay consistent across sources. `mask_pii` applies regex substitutions to redact emails, IPv4 addresses, and SSNs before chunking or storage—watch out that regex alone misses edge formats like unhyphenated SSNs or non-ASCII names.

```python
import re
import unicodedata

def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def mask_pii(text: str) -> str:
    text = re.sub(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", "[EMAIL_REDACTED]", text)
    text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", "[IP_REDACTED]", text)
    text = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "[SSN_REDACTED]", text)
    return text
```

## 2. Token Counting (`tiktoken`)

LLMs bill and enforce context limits by tokens rather than characters or words, so estimating budget by word count leads to unexpected truncation or cost overruns. This snippet loads the `cl100k_base` tokenizer, encodes a string into integer token IDs, and prints both the exact token count and the decoded text. Use the encoding that matches your target model family so chunk sizes align with real prompt limits.

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")
tokens = enc.encode("Hello world")
print(len(tokens), enc.decode(tokens))
```

## 3. Fixed-Window & Section Chunking (`T2`)

Long documents exceed embedding and context limits and dilute retrieval precision when indexed whole. `chunk_fixed_window` splits text on whitespace into overlapping word windows so sentences straddling a boundary remain intact. `chunk_by_sections` splits Markdown on `#`–`###` headings and attaches `chunk_id`, `source_file`, and `section_title` metadata so retrieved chunks keep their structural context and support citations.

```python
import re
from typing import List, Dict, Any

def chunk_fixed_window(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    words = text.split()
    step = max(1, chunk_size - overlap)
    return [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), step)]

def chunk_by_sections(text: str, source_file: str) -> List[Dict[str, Any]]:
    sections = re.split(r"(?m)^(#{1,3}\s+.+)$", text)
    chunks, title = [], "General"
    for part in sections:
        part = part.strip()
        if not part:
            continue
        if part.startswith("#"):
            title = part.lstrip("#").strip()
        else:
            chunks.append({
                "chunk_id": f"{source_file}_{len(chunks):02d}",
                "source_file": source_file,
                "section_title": title,
                "text": part,
            })
    return chunks
```
