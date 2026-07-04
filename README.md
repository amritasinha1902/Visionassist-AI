# VisionAssist AI 👁️♿

VisionAssist AI is a modern, accessibility-first visual companion designed specifically to empower individuals with visual impairments. It combines state-of-the-art multimodal AI processing via the Google Gemini API with native client-side Text-to-Speech (TTS) and Speech-to-Text (STT) capabilities to offer a voice-first, keyboard-accessible assistive navigation portal.

---

## 🌟 Key Accessibility Features

* **Voice-First Command Input:** Trigger voice recording with browser-native Web Speech API speech transcription to speak instructions directly.
* **Auto-Autoplay TTS:** Every AI response is automatically read out loud immediately on generation.
* **Simplified Three-Button UI:** Extreme high-contrast, large-layout buttons designed for low-vision navigation:
  1. `[🎤 START VOICE COMMAND]`
  2. `[📷 CAPTURE/UPLOAD IMAGE]`
  3. `[🔊 REPEAT LAST RESPONSE]`
* **High Contrast Display:** Instantly toggle a unified **Yellow-on-Black High Contrast Mode** or scale typography size between **Large** and **Extra Large**.
* **Global Keyboard Shortcuts:** Operate the interface entirely from a keyboard using direct shortcut keys:
  - **`V`**: Start voice command recording.
  - **`R`**: Repeat the last visual observation narration.
  - **`E`**: Trigger instant Emergency SOS help.
  - **`S`**: Instantly stop any currently playing voice playback.
* **Auto Task Routing:** The integrated Supervisor Agent analyzes both visual feed inputs and voice context to automatically trigger combinations of specialized sub-agents.

---

## 🛠️ System Architecture & Workflow

VisionAssist AI uses a modular, multi-agent orchestrator called the **Supervisor Agent**. Instead of requiring users to manually select tools (like "OCR" or "Object Detection"), the Supervisor inspects the input image and command to automatically route tasks and synthesize results.

### Agent Workflow Diagram

```mermaid
graph TD
    User([User Voice / Image Input]) --> STT[STT & Query Parameter Listener]
    STT --> |Extracts Command & Image| Supervisor[Supervisor Agent Orchestrator]
    
    subgraph Sub-Agents (Specialists)
        Supervisor -->|Routing Decision| TextAgent[Text Reader Agent]
        Supervisor -->|Routing Decision| ObjectAgent[Object Agent]
        Supervisor -->|Routing Decision| NavAgent[Navigation Agent]
        Supervisor -->|Routing Decision| DailyAgent[Daily Assistant Agent]
        Supervisor -->|Routing Decision| EmergencyAgent[Emergency Agent]
    end
    
    TextAgent -->|Raw OCR & Warnings| Supervisor
    ObjectAgent -->|Detected Items & Ranges| Supervisor
    NavAgent -->|Mobility & Hazard Guidance| Supervisor
    DailyAgent -->|Currency, Barcodes, Colors| Supervisor
    EmergencyAgent -->|SOS Coordination Details| Supervisor
    
    Supervisor -->|Consolidated Output Synthesis| Synth[Final Response Compiler]
    Synth -->|Autoplay Audio Stream| TTS[gTTS Audio Player]
    Synth -->|Visual Output| UI[Simplified High Contrast Portal]
```

---

## 📂 Project Structure

```
visionassist-ai/
├── app.py                      # Main Streamlit web application & interface portal
├── requirements.txt            # Python dependencies (Streamlit, google-genai, gTTS, etc.)
├── .gitignore                  # Git ignore definitions
├── agents/                     # AI Agent Core Modules
│   ├── supervisor_agent.py     # Supervisor router & output compiler
│   ├── scene_agent.py          # Visual scenery description agent
│   ├── text_reader_agent.py    # Document OCR & warning text extractor
│   ├── object_agent.py         # Object localizer & distance estimator
│   ├── navigation_agent.py     # Sidewalk safety & hazard avoidance agent
│   ├── emergency_agent.py      # SOS step-by-step assistant & contacts logger
│   └── daily_assistant_agent.py# Banknote, barcode, and clothing color matcher
├── utils/                      # Helper Utilities
│   ├── gemini_utils.py         # Google GenAI SDK wrapper (Retries & model cascades)
│   ├── memory.py               # Memory state persistence helpers
│   └── guardrails.py           # Output validation safety checks
└── tools/                      # Sensory Hardware Wrappers
    ├── image_tool.py           # Image pre-processing & enhancement
    └── tts_tool.py             # In-memory text-to-speech audio compiler
```

---

## 🚀 Getting Started

### Prerequisites

* Python 3.10 or higher.
* A valid **`GEMINI_API_KEY`** environment variable configured.

### Local Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/your-username/visionassist-ai.git
   cd visionassist-ai
   ```

2. Create a virtual environment and activate it:
   ```bash
   python -m venv venv
   # On Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure your API key:
   ```bash
   # On Windows:
   $env:GEMINI_API_KEY="your-api-key-here"
   # On macOS/Linux:
   export GEMINI_API_KEY="your-api-key-here"
   ```

5. Run the Streamlit application:
   ```bash
   streamlit run app.py
   ```

---

## 🎬 Interactive Onboarding Tutorial & Demo System

VisionAssist AI features an interactive, timed onboarding tutorial and demo system designed to demonstrate application capabilities quickly to first-time users and evaluating judges.

### Key Aspects:
- **First-Time Welcome Popup:** Asks new visitors: *"Would you like to watch a quick demo?"* upon first launch.
- **Onboarding Tutorial Page:** Accessible via the `🎬 Demo & Tutorial` module in Developer Mode.
- **Header Demo Button:** An always-visible `▶️ Watch Demo` button is located on both the Accessibility Portal and the Developer Sandbox home screen.
- **Slide Progression:** Displays 8 feature slides plus a final mission slide in a timed 24-second loop.
- **Playback Controls:** Supports pausing (`⏸️ Pause Demo` / `▶️ Resume Demo`), replaying (`🔄 Replay Demo`), or skipping (`⏹️ Skip Demo`) the onboarding tour.
- **Autoplay TTS:** Plays synchronized verbal descriptions for each slide to assist low-vision users.

### Onboarding Steps:
1. **Welcome:** 0-3s, *"Welcome to VisionAssist AI, your AI-powered accessibility companion."*
2. **Voice Commands:** 3-6s, *"You can interact using voice commands."*
3. **Camera Integration:** 6-9s, *"Capture images to understand your surroundings."*
4. **Scene Understanding:** 9-12s, *"VisionAssist AI can describe scenes and detect obstacles."*
5. **Text Reading:** 12-15s, *"The app can read medicine labels, signs, menus, and documents."*
6. **Navigation:** 15-18s, *"Receive navigation assistance and obstacle warnings."*
7. **Daily Assistance:** 18-21s, *"The app assists with everyday activities."*
8. **Emergency Support:** 21-24s, *"Emergency support is always available."*
9. **Final Summary:** *"VisionAssist AI empowers visually impaired individuals to live more independently."*

---

## 🛡️ Fallback Mode for Testing

If you are a developer, auditor, or judge reviewing specific isolated functionalities:
1. Open the app in the browser (`http://localhost:8501`).
2. Open the sidebar menu on the left side of the window.
3. Switch the **Application Interface** setting from `♿ Accessibility Portal` to `🛠️ Developer / Judge Mode`.
4. This will expose dropdown options to inspect and test each sub-agent (Scene, Object, Text, Navigation, Daily, Emergency) separately in a sandboxed developer testing console.
