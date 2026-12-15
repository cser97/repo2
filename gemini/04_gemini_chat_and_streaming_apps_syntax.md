# Module 4: Gemini Multi-Turn Chat & App Streaming Integration Syntax
================================================================================

# Module 4: Gemini Multi-Turn Chat & App Streaming Integration Syntax
================================================================================
A production syntax reference for managing stateful multi-turn chat sessions,
injecting conversation history, building reactive Streamlit streaming apps,
and containerizing services with Docker for Cloud Run deployment.

---
## 1. Client Setup
Initialize a single `genai.Client` before creating chat sessions or wiring it into web UI state. Reading `GEMINI_API_KEY` from the environment keeps credentials portable between local development and Cloud Run containers.

```python
import os
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", "your-api-key"))
```

---

---
## 2. Stateful Multi-Turn Chat Sessions (`client.chats.create`)

Stateless `generate_content()` calls force you to manually append and resend the entire conversation array on every follow-up question. `client.chats.create()` wraps that boilerplate into a session object that automatically records each user prompt and model reply so follow-ups like "How do I fix it?" keep full context. Note that `config` (including `system_instruction`) applies across every turn in the session, and long conversations eventually grow input token cost unless truncated or reset.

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
Interactive chat assistants feel sluggish when users wait for an entire SQL query or explanation before seeing the first word. `chat.send_message_stream()` streams chunks incrementally while still recording the completed turn into the session history automatically. Always check `if chunk.text:` before printing so empty metadata chunks do not raise `TypeError`.

```python
response_stream = chat.send_message_stream("Show the exact BigQuery SQL statement.")
for chunk in response_stream:
    if chunk.text:
        print(chunk.text, end="", flush=True)
print()
```

---

### 2.3 Inspecting & Pre-populating Chat History
Stateless web backends and restartable notebooks lose in-memory chat context whenever a process restarts or a user reloads the tab. `chat.get_history()` exports the ordered `Content` turns so you can persist them to a database or inspect token contents, and passing `history=history` into a new `client.chats.create()` restores the conversation seamlessly. Remember that Gemini expects alternating `user` and `model` turns in seeded history.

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

Streamlit reruns the entire Python script top-to-bottom on every user interaction, so plain local variables wipe out chat history and re-create clients on each message. Storing `client` and `messages` in `st.session_state` preserves state across reruns, while wrapping `generate_content_stream()` in a generator function passed to `st.write_stream()` renders tokens live and returns the assembled `full_response` string for history. Notice this snippet uses stateless `generate_content_stream` for simplicity—swap to `st.session_state.chat.send_message_stream()` when you want true multi-turn memory.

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

Running Streamlit with local defaults fails on Cloud Run because the app binds to `localhost` instead of all interfaces and ignores headless container requirements. This `python:3.11-slim` Dockerfile installs `requirements.txt` first to leverage Docker layer caching, sets `PYTHONUNBUFFERED=1` so logs stream immediately to Cloud Logging, and binds Streamlit to `0.0.0.0:8080` with `--server.headless=true`. Remember to supply `GEMINI_API_KEY` via Cloud Run environment variables or Secret Manager at deploy time—never bake keys into the image.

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

Shipping a containerized Gemini app manually through the Cloud Console is slow and impossible to reproduce reliably across environments. This bash pipeline ensures an Artifact Registry repo exists, builds and pushes the image remotely via Cloud Build (no local Docker daemon required), and deploys a managed Cloud Run service matching port `8080` with `1Gi` RAM. Notice `--allow-unauthenticated` exposes the app publicly—drop it or front it with IAP for internal enterprise tools.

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
