import streamlit as st
import time
import base64
from tools.tts_tool import text_to_speech_bytes

# Cached TTS helper to remove delay/lag between screen transitions and audio playback
@st.cache_data(show_spinner=False)
def get_cached_tts(text: str) -> bytes:
    return text_to_speech_bytes(text)

# Async local player on Windows host using MCI
def play_demo_audio_async(audio_bytes):
    import tempfile
    import os
    import ctypes
    import uuid

    temp_dir = os.path.join(os.getcwd(), "temp_audio_files")
    os.makedirs(temp_dir, exist_ok=True)
    filename = f"demo_audio_{uuid.uuid4().hex}.mp3"
    temp_path = os.path.join(temp_dir, filename)
    
    try:
        with open(temp_path, "wb") as f:
            f.write(audio_bytes)
        
        path = os.path.abspath(temp_path).replace('/', '\\')
        # Close previous channel
        ctypes.windll.winmm.mciSendStringW('close demo_voice_audio', None, 0, 0)
        ctypes.windll.winmm.mciSendStringW(f'open "{path}" type mpegvideo alias demo_voice_audio', None, 0, 0)
        ctypes.windll.winmm.mciSendStringW('play demo_voice_audio', None, 0, 0)
        # Give a small sleep to ensure playback has initialized
        time.sleep(0.2)
    except Exception as e:
        print(f"Demo MCI playback error: {e}")

# Helper to remove indentation and whitespace that breaks Streamlit markdown HTML parsing
def clean_html(html_str):
    return " ".join([line.strip() for line in html_str.splitlines() if line.strip()])

def play_demo():
    # Stop any previously playing demo audio on rerun (allows instant pause/skip)
    import ctypes
    try:
        ctypes.windll.winmm.mciSendStringW('close demo_voice_audio', None, 0, 0)
    except Exception:
        pass

    if "demo_step" not in st.session_state:
        st.session_state.demo_step = 0
    if "demo_paused" not in st.session_state:
        st.session_state.demo_paused = False

    # Define steps (Total 9 steps, ~3 seconds per step = ~27 seconds total onboarding)
    # Define steps (Total 10 steps, ~3 seconds per step = ~30 seconds total onboarding)
    steps = [
        {
            "title": "Welcome to VisionAssist AI",
            "icon": "👁️♿",
            "content": """
            <div style='text-align: center; padding: 20px;'>
                <div style='font-size: 80px; margin-bottom: 20px; animation: pulse 2s infinite;'>👁️♿</div>
                <h3 style='color: #a5b4fc; margin-top: 10px;'>VisionAssist AI</h3>
                <p style='font-size: 22px; color: #cbd5e1;'>Your intelligent accessibility assistant providing visual descriptions and voice help.</p>
            </div>
            """,
            "narration": "Welcome to VisionAssist AI, your AI-powered accessibility companion."
        },
        {
            "title": "Step 1: Tap to Talk",
            "icon": "🎤",
            "content": """
            <div style='padding: 20px; text-align: center;'>
                <p style='font-size: 22px; color: #cbd5e1;'>To start, click the giant yellow <b>TAP TO TALK</b> panel in the center of your screen.</p>
                <div style='background: #FFD400; color: #000000; font-weight: bold; border-radius: 12px; padding: 20px; max-width: 320px; margin: 15px auto; font-size: 20px;'>
                    🎤 TAP TO TALK
                </div>
                <p style='font-size: 18px; color: #a5b4fc;'>The app will say <i>"Listening to your command"</i> out loud.</p>
            </div>
            """,
            "narration": "Step one. Tap the giant yellow Tap to Talk button to speak your command."
        },
        {
            "title": "Step 2: Speak Your Command",
            "icon": "🗣️",
            "content": """
            <div style='padding: 20px;'>
                <p style='font-size: 22px; color: #cbd5e1;'>Speak your instruction naturally. Supported actions include:</p>
                <ul style='list-style-type: square; font-size: 20px; margin-left: 20px; color: #e2e8f0; line-height: 1.6;'>
                    <li>"Describe my surroundings"</li>
                    <li>"Read this image" (for OCR text / product labels)</li>
                    <li>"Help me navigate" (for hazards or path directions)</li>
                    <li>"Identify currency" (for cash values)</li>
                    <li>"Identify objects" (to spot specific items)</li>
                </ul>
            </div>
            """,
            "narration": "Step two. Speak your command naturally, like Describe my surroundings or Read this image."
        },
        {
            "title": "Step 3: Camera Opens",
            "icon": "📷",
            "content": """
            <div style='text-align: center; padding: 15px;'>
                <p style='font-size: 22px; color: #cbd5e1;'>The app will automatically open your webcam and announce: <i>"Starting camera. Point your camera toward the object."</i></p>
                <div style='background: #0f172a; border: 2px dashed #ef4444; border-radius: 12px; padding: 15px; margin: 10px auto; max-width: 320px; color: #94a3b8; font-size: 16px;'>
                    📸 [ Shutter View Finder Active ]
                </div>
            </div>
            """,
            "narration": "Step three. The camera will open automatically for you."
        },
        {
            "title": "Step 4: Take Photo",
            "icon": "📸",
            "content": """
            <div style='text-align: center; padding: 15px;'>
                <p style='font-size: 22px; color: #cbd5e1;'>Point your device and press the giant red <b>TAKE PHOTO</b> button below the viewfinder.</p>
                <div style='background: #ef4444; color: #ffffff; font-weight: bold; border-radius: 12px; padding: 15px; max-width: 250px; margin: 15px auto; font-size: 18px; border: 2px solid #ffffff;'>
                    TAKE PHOTO
                </div>
            </div>
            """,
            "narration": "Step four. Press the giant red Take Photo button to capture the snapshot."
        },
        {
            "title": "Step 5: Voice Description",
            "icon": "🔊",
            "content": """
            <div style='padding: 20px; text-align: center;'>
                <p style='font-size: 22px; color: #cbd5e1;'>The supervisor agent processes the photo and instantly speaks the description back to you.</p>
                <div style='background: rgba(16, 185, 129, 0.15); border-left: 5px solid #10b981; padding: 15px; border-radius: 8px; margin-top: 15px; color: #e2e8f0; font-size: 18px; text-align: left;'>
                    <b>🗣️ Narration:</b> "There is a coffee cup on the table and a doorway to your right."
                </div>
            </div>
            """,
            "narration": "Step five. The app processes the image and reads the description out loud automatically."
        },
        {
            "title": "Touch Control Feedbacks",
            "icon": "👆",
            "content": """
            <div style='padding: 20px;'>
                <p style='font-size: 22px; color: #cbd5e1;'>Prefer not to use voice? Click any action button at the bottom of the hub.</p>
                <ul style='list-style-type: circle; font-size: 20px; margin-left: 20px; color: #e2e8f0; line-height: 1.6;'>
                    <li>Every button has a unique accessibility color.</li>
                    <li>Tapping any button instantly reads its name out loud (e.g. <i>"Help Me Navigate pressed"</i>).</li>
                </ul>
            </div>
            """,
            "narration": "Tapping any touch screen button instantly reads its name out loud to confirm your choice."
        },
        {
            "title": "Interactive Example: Try It Out",
            "icon": "👆",
            "content": """
            <div style='padding: 20px; text-align: center;'>
                <p style='font-size: 22px; color: #cbd5e1;'>Tapping buttons in the app reads their names out loud before running.</p>
                <p style='font-size: 22px; color: #facc15; font-weight: bold;'>👉 Click the test button below to hear the voice confirmation in action!</p>
            </div>
            """,
            "narration": "Try clicking the example button below to hear how the voice confirmation works."
        },
        {
            "title": "System Display Preferences",
            "icon": "♿",
            "content": """
            <div style='padding: 20px;'>
                <p style='font-size: 22px; color: #cbd5e1;'>Customize display and speech settings to your liking at the bottom of the hub:</p>
                <ul style='list-style-type: circle; font-size: 20px; margin-left: 20px; color: #e2e8f0; line-height: 1.6;'>
                    <li><b>Interaction Mode:</b> Switch between Hybrid, Voice Only, and Touch Only modes.</li>
                    <li><b>Contrast Mode:</b> Enable Yellow-on-Black contrast theme.</li>
                    <li><b>Typography Size:</b> Adjust font sizes between Large and Extra Large.</li>
                    <li><b>Speech Synthesis:</b> Enable or disable vocal audio narrations.</li>
                </ul>
            </div>
            """,
            "narration": "You can customize display preferences, adjust high contrast mode, text sizes, or toggle voice output at the bottom of the dashboard."
        },
        {
            "title": "Always-Visible Emergency SOS",
            "icon": "🚨",
            "content": """
            <div style='text-align: center; padding: 25px; background: rgba(239, 68, 68, 0.15); border: 3px solid #ef4444; border-radius: 12px; margin-top: 10px;'>
                <h3 style='color: #ef4444; margin-bottom: 10px;'>🚨 SOS Assistance Always Visible</h3>
                <p style='font-size: 20px; color: #cbd5e1; margin: 0 0 15px 0;'>The Emergency Help button is now full-width, large, red, and always visible at the top of the app.</p>
                <p style='font-size: 18px; color: #f87171;'>Tapping it instantly broadcasts GPS coordinates and guides you to safety.</p>
            </div>
            """,
            "narration": "The emergency help button is now red, full width, and always visible at the top of the portal for immediate access."
        },
        {
            "title": "Empowered Independence",
            "icon": "🕊️",
            "content": """
            <div style='text-align: center; padding: 20px;'>
                <div style='font-size: 80px; margin-bottom: 20px; animation: pulse 2s infinite;'>🕊️</div>
                <h3 style='color: #38bdf8;'>Live More Independently</h3>
                <p style='font-size: 24px; font-weight: bold; color: #cbd5e1; line-height: 1.5;'>VisionAssist AI empowers visually impaired individuals to live more independently.</p>
            </div>
            """,
            "narration": "VisionAssist AI empowers visually impaired individuals to live more independently."
        }
    ]

    current_idx = st.session_state.demo_step

    # Finished
    if current_idx >= len(steps):
        st.session_state.demo_active = False
        st.session_state.demo_step = 0
        st.session_state.demo_paused = False
        st.success("Tutorial complete! Redirecting to Interactive Portal...")
        time.sleep(1.5)
        st.rerun()
        return

    step = steps[current_idx]

    # Render CSS Animations
    st.html("""
    <style>
    @keyframes pulse {
        0% { transform: scale(1); }
        50% { transform: scale(1.08); }
        100% { transform: scale(1); }
    }
    </style>
    """)

    # Use st.empty placeholder for the dynamic slideshow content card
    demo_placeholder = st.empty()

    with demo_placeholder.container():
        # Outer Card Layout with clean HTML to prevent markdown parser code-block escaping
        card_html = f"""
        <div class="glass-card" style="border: 3px solid #6366f1; border-radius: 16px; padding: 35px; background: #0d1527; color: white;">
            <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 20px; border-bottom: 1px solid rgba(255,255,255,0.1); padding-bottom: 15px;">
                <span style="font-size: 40px;">{step["icon"]}</span>
                <h2 style="margin: 0; font-size: 32px; color: white; font-weight: 800;">{step["title"]}</h2>
            </div>
            <div style="min-height: 220px; font-size: 22px; line-height: 1.6; color: #cbd5e1;">
                {clean_html(step["content"])}
            </div>
            <div style="text-align: right; color: #64748b; font-size: 16px; margin-top: 20px;">
                Step {current_idx+1} of {len(steps)}
            </div>
        </div>
        """
        st.html(clean_html(card_html))
        st.progress((current_idx + 1) / len(steps))
        
        # If it is the interactive example step, force pause so user can click the test button
        if step["title"] == "Interactive Example: Try It Out":
            st.session_state.demo_paused = True
            st.markdown("<div style='margin-top: 15px;'></div>", unsafe_allow_html=True)
            if st.button("📷 Describe My Surroundings (Interactive Test)", key="demo_test_btn", use_container_width=True):
                confirm_bytes = get_cached_tts("Describe My Surroundings pressed.")
                if confirm_bytes:
                    play_demo_audio_async(confirm_bytes)
                st.success("🗣️ Playback Spoken: 'Describe My Surroundings pressed.'")

    # Narration autoplay (if not paused)
    if not st.session_state.demo_paused:
        audio_bytes = get_cached_tts(step["narration"])
        if audio_bytes:
            play_demo_audio_async(audio_bytes)

    # Playback Controls Grid
    st.markdown("<div style='margin-top: 20px;'></div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.session_state.demo_paused:
            if st.button("▶️ Resume Demo", key="demo_resume_control", use_container_width=True):
                st.session_state.demo_paused = False
                # If resuming from the interactive slide, advance to next slide to prevent getting stuck
                if step["title"] == "Interactive Example: Try It Out":
                    st.session_state.demo_step += 1
                st.rerun()
        else:
            if st.button("⏸️ Pause Demo", key="demo_pause_control", use_container_width=True):
                st.session_state.demo_paused = True
                st.rerun()
    with col2:
        if st.button("🔄 Replay Demo", key="demo_replay_control", use_container_width=True):
            st.session_state.demo_step = 0
            st.session_state.demo_paused = False
            st.rerun()
    with col3:
        if st.button("⏹️ Skip Demo", key="demo_skip_control", use_container_width=True):
            st.session_state.demo_active = False
            st.session_state.demo_step = 0
            st.session_state.demo_paused = False
            st.rerun()

    # Automatic timing step forwarding (if not paused)
    if not st.session_state.demo_paused:
        # Wait until the audio is done playing on the host
        start_wait = time.time()
        import ctypes
        while time.time() - start_wait < 15.0: # safety limit of 15s per slide
            buffer = ctypes.create_unicode_buffer(64)
            ctypes.windll.winmm.mciSendStringW('status demo_voice_audio mode', buffer, 64, 0)
            status = buffer.value.strip().lower()
            if status != "playing":
                break
            time.sleep(0.1)
            
        # Give a small 1-second pause of silence before moving to the next slide
        time.sleep(1.0)
        st.session_state.demo_step += 1
        st.rerun()
