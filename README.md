# 🎯 AXION AI | Meeting-to-Tickets

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit%20Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://axion-meeting-to-tickets.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Powered by AXION AI](https://img.shields.io/badge/Powered%20by-AXION%20AI-0F172A?style=for-the-badge)](https://github.com/SaedYehia/axion-meeting-to-tickets)

> **Turn unstructured meeting audio into actionable, structured engineering tickets and sync them directly to Trello in seconds.**  
> **حوّل تسجيلات اجتماعاتك الصوتية إلى مهام برمجية وتنظيمية منظمة وأرسلها مباشرة إلى لوحة Trello خلال ثوانٍ.**

🔗 **Live Application / رابط التجربة الحية:** [https://axion-meeting-to-tickets.streamlit.app](https://axion-meeting-to-tickets.streamlit.app)

---

## 🌟 Key Features | المميزات الرئيسية

- **🎙️ High-Accuracy Audio Transcription (Groq Whisper):** Transcribes Arabic, English, and mixed-language meeting recordings (`MP3`, `M4A`, `WAV`, `OGG`, `WEBM`) with ultra-low latency via `whisper-large-v3`.
- **🧠 Structured AI Task Extraction (Gemini + Groq Fallback):** Extracts an executive summary and structured engineering tickets (`Title`, `Description`, `Assignee`, `Priority`, `Deadline`, `Category`) enforced by **Pydantic** schemas, with automatic cross-provider failover (`gemini-3.5-flash-lite` ➔ `llama-3.3-70b-versatile`) for maximum uptime.
- **📋 One-Click Trello Sync:** Automatically pushes extracted tasks as organized cards directly into your designated Trello board and list.
- **🌐 Full Arabic RTL & Bilingual Support:** Clean, responsive Streamlit interface tailored for Arabic and bilingual technical teams.

---

## 🏗️ System Architecture | معمارية النظام

```text
[Meeting Audio File]
        │
        ▼
┌───────────────────────────────┐
│  Groq API (whisper-large-v3)  │  ──► Fast Speech-to-Text Transcription
└───────────────────────────────┘
        │
        ▼
┌───────────────────────────────┐
│  Google Gemini API + Pydantic │  ──► Structured JSON Ticket Extraction
│  (Auto-Failover to Groq LLM)  │
└───────────────────────────────┘
        │
        ▼
┌───────────────────────────────┐
│     Streamlit Web UI &        │  ──► Review, Edit & One-Click Trello Sync
│      Trello REST API          │
└───────────────────────────────┘