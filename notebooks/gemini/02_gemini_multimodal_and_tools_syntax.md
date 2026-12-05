# Module 2: Gemini Multimodal & Tool Calling Syntax
================================================================================

# Module 2: Gemini Multimodal & Tool Calling Syntax
================================================================================
A production syntax reference for processing multimodal inputs (images, documents, audio)
and connecting Gemini to external real-time tools (Google Search grounding, code execution,
and safety threshold filters).

---
## 1. Client Setup
Initialize the unified Gemini client.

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
Analyze images loaded from local files, byte streams, or HTTP URLs.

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
Enterprise Vertex AI pattern: direct pointer to images stored in Google Cloud Storage without downloading
bytes.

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
Pass PDFs or audio streams directly into the model context.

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

Anchor LLM responses in verifiable real-time web facts to eliminate hallucination.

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

Allow Gemini to generate and execute Python code in a secure sandbox to perform precise mathematical
calculations.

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

Explicitly calibrate harm filtering thresholds for production enterprise data pipelines.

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
