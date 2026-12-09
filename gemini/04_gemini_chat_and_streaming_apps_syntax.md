# Module 4: Gemini Multi-Turn Chat & App Streaming Integration Syntax
================================================================================

# Module 4: Gemini Multi-Turn Chat & App Streaming Integration Syntax
================================================================================
A production syntax reference for managing stateful multi-turn chat sessions,
injecting conversation history, building reactive Streamlit streaming apps,
and containerizing services with Docker for Cloud Run deployment.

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
## 2. Stateful Multi-Turn Chat Sessions (`client.chats.create`)

Manage conversations with automatic history tracking across turns.

```python
# 1. Initialize multi-turn chat session with optional system instructions
chat = client.chats.create(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(
        system_instruction="You are a SQL debugging assistant. Keep responses under 40 words.",
        temperature=0.2
    )
)

# 2. Turn 1: User provides context
turn1 = chat.send_message("My query with GROUP BY is giving an error: Column 'order_date' is invalid in the select list.")
print("Turn 1 Response:")
print(turn1.text)

# 3. Turn 2: User asks follow-up (model retains context of order_date from Turn 1)
turn2 = chat.send_message("How do I fix it if I want total orders per month?")
print("\nTurn 2 Response:")
print(turn2.text)
```

---

### 2.2 Streaming in Multi-Turn Chat
Stream tokens during interactive conversation turns using `chat.send_message_stream()`.

```python
response_stream = chat.send_message_stream("Show the exact BigQuery SQL statement.")
for chunk in response_stream:
    if chunk.text:
        print(chunk.text, end="", flush=True)
print()
```

---

### 2.3 Inspecting & Pre-populating Chat History
Export conversation turns or pre-seed a session with prior database chat logs.

```python
# Inspect conversation history from active session
history = chat.get_history()
print(f"Total turns in history: {len(history)}")
for msg in history:
    print(f"Role [{msg.role}]: {msg.parts[0].text[:60]}...")

# Seed a new chat session with pre-existing history:
# seeded_chat = client.chats.create(
#     model="gemini-2.5-flash",
#     history=history
# )
```

---

---
## 3. Streamlit Real-Time Token Streaming Syntax

Complete reactive code recipe for streaming Gemini chunks in Streamlit using `st.write_stream`.

```python
streamlit_app_code = """
import os
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="Gemini AI Assistant", layout="wide")
st.title("🤖 Enterprise Gemini Assistant")

# Initialize client in session state
if "client" not in st.session_state:
    st.session_state.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

# Initialize message history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display prior chat turns
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Handle user input
if prompt := st.chat_input("Ask a data architecture question..."):
    # Append & display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Stream model response
    with st.chat_message("assistant"):
        def response_generator():
            stream = st.session_state.client.models.generate_content_stream(
                model="gemini-2.5-flash",
                contents=prompt
            )
            for chunk in stream:
                if chunk.text:
                    yield chunk.text

        full_response = st.write_stream(response_generator)
    
    st.session_state.messages.append({"role": "assistant", "content": full_response})
"""
print("Streamlit streaming integration recipe ready.")
```

---

---
## 4. Production Containerization Syntax (Dockerfile)

Production multi-stage Dockerfile packaging a Streamlit + Gemini app for Google Cloud Run on port `8080`.

```python
dockerfile_syntax = """
FROM python:3.11-slim

WORKDIR /app

# Prevent Python from writing .pyc files & enable unbuffered stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install runtime dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Cloud Run injects $PORT environment variable (defaults to 8080)
EXPOSE 8080

# Run Streamlit bound to 0.0.0.0 and port 8080 with headless mode enabled
ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8080", "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false"]
"""
print("Dockerfile syntax ready.")
```

---

---
## 5. Cloud Run CLI Deployment Pipeline

Bash automation commands to build the image via Cloud Build and deploy to Cloud Run.

```python
deployment_cli_commands = """
#!/bin/bash
set -e

PROJECT_ID=$(gcloud config get-value project)
REGION="us-central1"
REPO="app-repo"
IMAGE="gemini-streamlit-app"
TAG="v1"

# 1. Create Artifact Registry Repository (if not exists)
gcloud artifacts repositories create $REPO \
    --repository-format=docker \
    --location=$REGION \
    --description="Docker repository for Gemini Apps" || true

# 2. Build Container Image via Cloud Build
gcloud builds submit --tag ${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${IMAGE}:${TAG}

# 3. Deploy Service to Serverless Cloud Run
gcloud run deploy $IMAGE \
    --image=${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${IMAGE}:${TAG} \
    --platform=managed \
    --region=$REGION \
    --allow-unauthenticated \
    --port=8080 \
    --memory=1Gi \
    --cpu=1
"""
print("Deployment script ready.")
```

---
