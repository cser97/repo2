# Module 2: Gemini Multimodal & Tool Calling Syntax
================================================================================

# Module 2: Gemini Multimodal & Tool Calling Syntax
================================================================================
A production syntax reference for processing multimodal inputs (images, documents, audio)
and connecting Gemini to external real-time tools (Google Search grounding, code execution,
and safety threshold filters).

---
## 1. Client Setup
Every multimodal call, grounding search, and sandboxed code execution request goes through a single `genai.Client` instance. Reading `GEMINI_API_KEY` from the environment keeps credentials out of source control while letting `types` supply typed config and multimodal part wrappers.

```python
import os
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", "your-api-key"))
```

---

---
## 2. Multimodal Vision & Image Input Syntaxes

### 2.1 Passing In-Memory Bytes / PIL Image
When analyzing screenshots, charts, or user uploads already loaded in memory, you should not have to write temporary files to disk or upload them to cloud storage first. `types.Part.from_bytes()` wraps raw image bytes with their `mime_type` so you can pass `[image_part, prompt]` directly inside `contents`. Make sure `mime_type` matches the encoded format (`image/jpeg` vs `image/png`) or the API will reject the payload.

```python
import io
from PIL import Image

# Pattern 1: Load image via PIL or raw bytes
image = Image.new("RGB", (300, 300), color=(73, 109, 137))
img_byte_arr = io.BytesIO()
image.save(img_byte_arr, format="JPEG")
raw_bytes = img_byte_arr.getvalue()

# Pass image bytes using types.Part.from_bytes
image_part = types.Part.from_bytes(
    data=raw_bytes,
    mime_type="image/jpeg"
)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=[
        image_part,
        "Describe what is depicted in this image in one concise sentence."
    ]
)
print(response.text)
```

---

### 2.2 Passing Cloud Storage URIs (`gs://...`)
Downloading large diagrams or hundreds of product photos into application memory just to re-upload them as base64 wastes bandwidth and hits inline payload size limits. `types.Part.from_uri()` passes a direct `gs://` pointer so Vertex AI reads the object straight from GCS server-side. This pattern requires the Vertex AI backend (`vertexai=True`) and read IAM permission for the bucket object.

```python
# Pass direct GCS URI pointer (requires Vertex AI backend or signed access)
gcs_image_part = types.Part.from_uri(
    file_uri="gs://my-bucket/architecture-diagrams/data_pipeline.png",
    mime_type="image/png"
)

# Multi-part prompt with constraint
prompt = "Analyze this architecture diagram: list all compute engines and storage sinks."

# response = client.models.generate_content(
#     model="gemini-2.5-flash",
#     contents=[gcs_image_part, prompt]
# )
```

---

### 2.3 PDF Document & Audio Analysis Syntax
Instead of chaining separate OCR parsers or speech-to-text services before prompting an LLM, Gemini ingests PDFs and audio streams natively through the same `types.Part.from_bytes()` helper. Just swap `mime_type` to `application/pdf` or `audio/mp3` and supply your extraction prompt in `contents`. For very large files (tens of MBs), prefer uploading via the Files API or passing a GCS URI instead of inline bytes.

```python
# Pattern: Analyze PDF Document
pdf_part = types.Part.from_bytes(
    data=b"%PDF-1.4...",  # raw PDF bytes
    mime_type="application/pdf"
)

# Pattern: Analyze Audio Recording
# audio_part = types.Part.from_bytes(
#     data=audio_bytes,
#     mime_type="audio/mp3"
# )

# response = client.models.generate_content(
#     model="gemini-2.5-flash",
#     contents=[pdf_part, "Extract the executive summary and key metrics table."]
# )
```

---

---
## 3. Real-Time Tool Grounding: Google Search

Static model weights go stale quickly and hallucinate version numbers, release notes, or current events. Attaching `types.Tool(google_search=types.GoogleSearch())` lets Gemini automatically issue live Google Search queries, synthesize the results, and return verifiable citations under `grounding_metadata.grounding_chunks`. Always check `if response.candidates and response.candidates[0].grounding_metadata:` before indexing because the model skips search when it judges the answer does not need live web facts.

```python
# Enable Google Search Grounding Tool
search_tool = types.Tool(google_search=types.GoogleSearch())

grounded_config = types.GenerateContentConfig(
    tools=[search_tool],
    temperature=0.0
)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="What are the latest stable release features of Apache Spark and Delta Lake in 2026?",
    config=grounded_config
)

print("Grounded Output:")
print(response.text)

# Inspect Grounding Metadata & Web Citations
if response.candidates and response.candidates[0].grounding_metadata:
    metadata = response.candidates[0].grounding_metadata
    print("\nGrounding Search Queries:", metadata.web_search_queries)
    if metadata.grounding_chunks:
        print("Web Sources & Citations:")
        for idx, chunk in enumerate(metadata.grounding_chunks):
            if chunk.web:
                print(f"  [{idx+1}] {chunk.web.title}: {chunk.web.uri}")
```

---

---
## 4. Native Python Code Execution Tool Syntax

LLMs predict text probabilistically and frequently make arithmetic mistakes on percentiles, standard deviations, or multi-step stats. Enabling `types.Tool(code_execution=types.CodeExecution())` lets Gemini write Python code, run it inside a Google-managed sandbox, read the stdout, and return the exact computed answer. Keep `temperature=0.0` for reliable code generation and expect slightly higher latency due to the sandbox round-trip.

```python
# Enable Python Code Execution
code_tool = types.Tool(code_execution=types.CodeExecution())

exec_config = types.GenerateContentConfig(
    tools=[code_tool],
    temperature=0.0
)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Calculate the 99th percentile and standard deviation of these latency numbers: [12, 45, 11, 23, 98, 45, 23, 12, 56, 78, 120, 34]",
    config=exec_config
)
print("Code Execution Result:")
print(response.text)
```

---

---
## 5. Enterprise Safety Settings & Filter Thresholds

Default moderation thresholds can occasionally block legitimate security, legal, or financial-governance prompts, or fail to meet stricter enterprise compliance rules. Passing an explicit list of `types.SafetySetting` objects inside `GenerateContentConfig` overrides the blocking sensitivity per `HarmCategory` from `BLOCK_NONE` up to `BLOCK_LOW_AND_ABOVE`. In production pipelines, check `finish_reason` on the response candidate so safety blocks are logged explicitly instead of crashing on an empty `response.text`.

| Harm Category | Block Threshold Options |
| :--- | :--- |
| `HARM_CATEGORY_HATE_SPEECH` | `BLOCK_NONE` |
| `HARM_CATEGORY_DANGEROUS_CONTENT` | `BLOCK_ONLY_HIGH` |
| `HARM_CATEGORY_HARASSMENT` | `BLOCK_MEDIUM_AND_ABOVE` |
| `HARM_CATEGORY_SEXUALLY_EXPLICIT` | `BLOCK_LOW_AND_ABOVE` |

```python
safety_settings = [
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
        threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
        threshold=types.HarmBlockThreshold.BLOCK_LOW_AND_ABOVE
    ),
]

safety_config = types.GenerateContentConfig(
    safety_settings=safety_settings,
    temperature=0.2
)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents="Analyze standard data governance retention policies for regulated financial records.",
    config=safety_config
)
print(response.text)
```

---
