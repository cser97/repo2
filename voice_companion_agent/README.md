# Antigravity Voice Companion Agent

A real-time, interactive duplex voice companion bridge for Google Antigravity IDE on Windows.

---

## Architecture & Features

* **Speech-to-Text Input & Hands-Free Triggers**:
  * Triggers Windows Voice Typing (<kbd>Win</kbd> + <kbd>H</kbd>) automatically when you say a wake word (`start`, `talk`, `shuru`, `cheppu`, `vinu`, `bolo`) or press `Enter` in the companion console.
  * Say **`over`**, **`submit`**, or **`Press Enter`** when finished speaking to send your message in chat.
* **Text-to-Speech Output**:
  * Spoken voice readouts using **Microsoft Prabhat** (via `NaturalVoiceSAPIAdapter`, `VoiceRate = 1`) with automatic **Microsoft Heera** fallback.
  * Sanitizes code blocks, markdown tables, links, and formatting before speaking for smooth, human-like dialogue.
* **Auto-Refocus (Zero Alt+Tab)**:
  * Automatically switches window focus to Antigravity chat when you start dictation.
  * Automatically brings the companion console back into focus once speech finishes so you can immediately press `Enter` to speak again.
* **Dynamic Multi-Chat Tracking**:
  * Automatically detects newly created chats and active conversations on disk in real time.
  * You can create a new chat window anytime without losing voice connectivity.
* **10-Minute Task Buffer**:
  * Waits up to 10 minutes (600 seconds) for complex code tasks to finish, ignoring intermediate tool actions and speaking only the final agent response.
* **Audit Logging**:
  * Transparently logs every spoken conversation exchange to `voice_conversation_log.txt`.

---

## Directory Structure

```text
AI_Agents/voice_companion_agent/
├── launch_voice_session.bat       # One-click launcher for the voice companion
├── voice_session.ps1              # Core PowerShell push-to-talk & TTS bridge script
├── voice_conversation_log.txt     # Audit log of prompts and responses
└── README.md                      # Documentation and instructions
```

---

## How to Run

1. **Start the Companion**:
   Double-click `launch_voice_session.bat` or run in PowerShell:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\voice_session.ps1
   ```

2. **Step-by-Step Voice Loop**:
   1. The console displays: `READY > Press [Enter] to talk (or type 'c' to exit):`
   2. Press **[Enter]**: The script focuses Antigravity chat and triggers Windows Voice Typing (<kbd>Win</kbd> + <kbd>H</kbd>).
   3. Speak your prompt into the microphone; words appear in chat in real time.
   4. Press **[Enter]** in chat to submit your message.
   5. Antigravity executes the workspace task, finishes the reply, and the script reads it aloud via **Microsoft Heera**.
   6. Focus automatically returns to the companion console. Press **[Enter]** to continue talking or type `'c'` then **[Enter]** to exit.
