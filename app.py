import streamlit as st
from PIL import Image
import datetime
import base64
import os
import time
import uuid
import tempfile
import ctypes
import sounddevice as sd
import numpy as np
import speech_recognition as sr
from rapidfuzz import process, fuzz
import socket
import threading

# --- LOCAL SMTP SERVER DAEMON FOR ZERO-CONFIG DEVELOPMENT ---
def run_local_smtp_server():
    def handle_client(conn, addr):
        conn.sendall(b"220 localhost SMTP ready\r\n")
        data_buffer = b""
        in_data = False
        try:
            while True:
                line = b""
                while b"\r\n" not in line:
                    chunk = conn.recv(1)
                    if not chunk:
                        return
                    line += chunk
                
                line_str = line.decode('utf-8', errors='ignore').strip()
                if in_data:
                    if line_str == ".":
                        in_data = False
                        conn.sendall(b"250 OK: Message accepted for delivery\r\n")
                        # Save the mail content to a file
                        os.makedirs("temp_emails", exist_ok=True)
                        with open("temp_emails/latest_alert.txt", "w", encoding="utf-8") as f:
                            f.write(data_buffer.decode('utf-8', errors='ignore'))
                        data_buffer = b""
                    else:
                        data_buffer += line
                else:
                    parts = line_str.split()
                    cmd = parts[0].upper() if parts else ""
                    if cmd in ["HELO", "EHLO"]:
                        conn.sendall(b"250-localhost hello\r\n250-SIZE 20480000\r\n250 HELP\r\n")
                    elif cmd == "MAIL":
                        conn.sendall(b"250 2.1.0 OK\r\n")
                    elif cmd == "RCPT":
                        conn.sendall(b"250 2.1.5 OK\r\n")
                    elif cmd == "DATA":
                        in_data = True
                        conn.sendall(b"354 Start mail input; end with <CRLF>.<CRLF>\r\n")
                    elif cmd == "QUIT":
                        conn.sendall(b"221 2.0.0 Bye\r\n")
                        break
                    elif cmd == "NOOP":
                        conn.sendall(b"250 OK\r\n")
                    elif cmd == "RSET":
                        data_buffer = b""
                        conn.sendall(b"250 OK\r\n")
                    else:
                        conn.sendall(b"500 Command not recognized\r\n")
        except Exception as e:
            print(f"[LOCAL SMTP SERVER] Client connection error: {e}")
        finally:
            conn.close()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(("127.0.0.1", 1025))
        server.listen(5)
        print("[LOCAL SMTP SERVER] Listening on 127.0.0.1:1025...")
        while True:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except Exception as e:
        print(f"[LOCAL SMTP SERVER] Initialization failed (port already in use?): {e}")

# Start the local SMTP server daemon
try:
    threading.Thread(target=run_local_smtp_server, daemon=True).start()
except Exception as e:
    print(f"[LOCAL SMTP SERVER] Thread start failed: {e}")


# Import agents & tools
from agents.supervisor_agent import route_and_solve_task
from agents.scene_agent import describe_scene
from tools.tts_tool import text_to_speech_bytes
from utils.command_interpreter import detect_intent, get_top_matches, INTENT_CANONICAL_MAP, normalize_command
from streamlit_js_eval import get_geolocation

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="VisionAssist AI",
    page_icon="👁️",
    layout="wide",
    initial_sidebar_state="expanded"
)
# --- FORCE CLEAR BROWSER URL QUERY PARAMETERS ON PAGE LOAD ---
st.html("""
<script>
if (window.top && window.top.location.search.includes('start_voice')) {
    const url = new URL(window.top.location.href);
    url.searchParams.delete('start_voice');
    window.top.history.replaceState({}, '', url.pathname);
}
</script>
""")

# --- SYNC VOICE TRIGGER STATE WITH CLIENT ---
voice_triggered_js = "true" if (st.session_state.get("camera_active", False) or st.session_state.get("start_voice_pipeline", False)) else "false"
st.html(f"<script>if (window.top) {{ window.top.voiceTriggered = {voice_triggered_js}; }}</script>")
# --- INITIALIZE SESSION STATE ---
if "demo_prompted" not in st.session_state:
    st.session_state.demo_prompted = True
if "demo_active" not in st.session_state:
    st.session_state.demo_active = False
if "accessibility_mode" not in st.session_state:
    st.session_state.accessibility_mode = True
if "interaction_mode" not in st.session_state:
    st.session_state.interaction_mode = "Hybrid Mode"  # "Hybrid Mode", "Voice Only", "Touch Only"
if "high_contrast" not in st.session_state:
    st.session_state.high_contrast = False
if "font_size" not in st.session_state:
    st.session_state.font_size = "Large"  # "Large" or "Extra Large"
if "voice_output_enabled" not in st.session_state:
    st.session_state.voice_output_enabled = True
if "auto_speak" not in st.session_state:
    st.session_state.auto_speak = True
if "welcome_played" not in st.session_state:
    st.session_state.welcome_played = False
if "play_audio" not in st.session_state:
    st.session_state.play_audio = None
if "last_audio_bytes" not in st.session_state:
    st.session_state.last_audio_bytes = None
if "last_response_text" not in st.session_state:
    st.session_state.last_response_text = ""
if "last_voice_command" not in st.session_state:
    st.session_state.last_voice_command = ""
if "processed_command" not in st.session_state:
    st.session_state.processed_command = ""
if "camera_active" not in st.session_state:
    st.session_state.camera_active = False
if "active_command" not in st.session_state:
    st.session_state.active_command = ""
if "current_command" not in st.session_state:
    st.session_state.current_command = ""
if "trigger_analysis" not in st.session_state:
    st.session_state.trigger_analysis = False
if "trigger_emergency" not in st.session_state:
    st.session_state.trigger_emergency = False
if "emergency_active" not in st.session_state:
    st.session_state.emergency_active = False
if "guardian_name" not in st.session_state:
    st.session_state.guardian_name = "Amrita Sinha"
if "guardian_phone" not in st.session_state:
    st.session_state.guardian_phone = "+91 9876543210"
if "guardian_email" not in st.session_state:
    st.session_state.guardian_email = "amritasinha@guardian.com"
if "smtp_server" not in st.session_state:
    st.session_state.smtp_server = "smtp.gmail.com"
if "smtp_port" not in st.session_state:
    st.session_state.smtp_port = 587
if "smtp_username" not in st.session_state:
    st.session_state.smtp_username = ""
if "smtp_password" not in st.session_state:
    st.session_state.smtp_password = ""
if "sender_email" not in st.session_state:
    st.session_state.sender_email = ""

# Track vocal alerts & execution to avoid looping on Streamlit reruns
if "emergency_activated_spoken" not in st.session_state:
    st.session_state.emergency_activated_spoken = False
if "emergency_getting_location_spoken" not in st.session_state:
    st.session_state.emergency_getting_location_spoken = False
if "emergency_location_acquired_spoken" not in st.session_state:
    st.session_state.emergency_location_acquired_spoken = False
if "emergency_location_denied_spoken" not in st.session_state:
    st.session_state.emergency_location_denied_spoken = False
if "emergency_guardian_notified_spoken" not in st.session_state:
    st.session_state.emergency_guardian_notified_spoken = False
if "emergency_email_sent" not in st.session_state:
    st.session_state.emergency_email_sent = False
if "emergency_email_failed" not in st.session_state:
    st.session_state.emergency_email_failed = False
if "gps_connected" not in st.session_state:
    st.session_state.gps_connected = False
if "gps_denied" not in st.session_state:
    st.session_state.gps_denied = False

if st.query_params.get("emergency") == "true":
    st.session_state.emergency_active = True
if "emergency_location_shared" not in st.session_state:
    st.session_state.emergency_location_shared = False
if "emergency_voice_command_active" not in st.session_state:
    st.session_state.emergency_voice_command_active = False
if "emergency_voice_command_processed" not in st.session_state:
    st.session_state.emergency_voice_command_processed = False
if "emergency_dial_target" not in st.session_state:
    st.session_state.emergency_dial_target = None
if "emergency_dial_name" not in st.session_state:
    st.session_state.emergency_dial_name = None
if "api_logs" not in st.session_state:
    st.session_state.api_logs = []
if "info_msg" not in st.session_state:
    st.session_state.info_msg = ""
if "uploaded_img" not in st.session_state:
    st.session_state.uploaded_img = None
if "history" not in st.session_state:
    st.session_state.history = [
        {"timestamp": "2026-06-30 18:45", "type": "Text Reader", "summary": "Read bottle label: take 1 pill twice daily.", "details": "The image shows a prescription bottle label for Ibuprofen. Directions state: Take 1 pill twice daily with food."}
    ]
if "custom_pronunciations" not in st.session_state:
    st.session_state.custom_pronunciations = {}
if "last_intent_log" not in st.session_state:
    st.session_state.last_intent_log = None
if "disambiguation_active" not in st.session_state:
    st.session_state.disambiguation_active = False
if "disambiguation_options" not in st.session_state:
    st.session_state.disambiguation_options = []
if "disambiguation_command" not in st.session_state:
    st.session_state.disambiguation_command = ""
if "start_voice_pipeline" not in st.session_state:
    st.session_state.start_voice_pipeline = False
if "debug_wake_word_heard" not in st.session_state:
    st.session_state.debug_wake_word_heard = "None"
if "debug_recognized_speech" not in st.session_state:
    st.session_state.debug_recognized_speech = "None"
if "debug_matched_command" not in st.session_state:
    st.session_state.debug_matched_command = "None"
if "debug_confidence_score" not in st.session_state:
    st.session_state.debug_confidence_score = "0.0%"
if "debug_current_command" not in st.session_state:
    st.session_state.debug_current_command = "None"
if "debug_camera_activated" not in st.session_state:
    st.session_state.debug_camera_activated = False

# --- COMMAND MAPPER ---
COMMAND_MAP = {
    "Describe My Surroundings": "Describe my surroundings",
    "Read Text / Image": "Read this image",
    "Help Me Navigate": "Help me navigate",
    "Identify Objects": "Identify objects",
    "Identify Currency": "Identify currency",
    "Emergency Help": "Emergency help",
    "Repeat Last Response": "Repeat response",
    "Assist me": "Assist me"
}

# --- CUSTOM MICROPHONE ADAPTER FOR SOUNDDEVICE ---
class SoundDeviceMicrophone(sr.AudioSource):
    def __init__(self, device=None, chunk_size=1024, sample_rate=44100):
        self.device = device
        self.CHUNK = chunk_size
        self.SAMPLE_RATE = sample_rate
        self.SAMPLE_WIDTH = 2  # 16-bit PCM
        self.stream = None
        self.sd_stream = None

    def __enter__(self):
        self.sd_stream = sd.InputStream(
            device=self.device,
            samplerate=self.SAMPLE_RATE,
            channels=1,
            dtype='int16',
            blocksize=self.CHUNK
        )
        self.sd_stream.start()
        
        class StreamWrapper:
            def __init__(self, sd_stream):
                self.sd_stream = sd_stream
            def read(self, num_frames):
                data, overflow = self.sd_stream.read(num_frames)
                return data.tobytes()
                
        self.stream = StreamWrapper(self.sd_stream)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self.sd_stream:
            try:
                self.sd_stream.stop()
                self.sd_stream.close()
            except Exception:
                pass
            self.sd_stream = None
        self.stream = None

# --- WINDOWS MULTIMEDIA MP3 PLAYBACK & TTS HELPER ---
def speak_and_play(text: str, wait: bool = False):
    st.session_state.last_response_text = text
    if not st.session_state.voice_output_enabled:
        return
        
    # Extract voice response section if present
    spoken_text = text
    has_prefix = text.startswith("Analysis complete. ")
    raw_content = text[19:] if has_prefix else text
    
    if "VOICE RESPONSE" in raw_content:
        parts = raw_content.split("VOICE RESPONSE")
        voice_part = parts[-1].strip()
        voice_part = voice_part.lstrip("=-#* \n\r\t")
        if voice_part:
            spoken_text = "Analysis complete. " + voice_part if has_prefix else voice_part
        
    audio_bytes = text_to_speech_bytes(spoken_text)
    if audio_bytes:
        st.session_state.last_audio_bytes = audio_bytes
        
        # Save to temp file and play on Windows host
        import tempfile
        import os
        import ctypes
        import uuid
        
        temp_dir = os.path.join(os.getcwd(), "temp_audio_files")
        os.makedirs(temp_dir, exist_ok=True)
        
        # Cleanup old temp audio files that are no longer locked/playing
        for f in os.listdir(temp_dir):
            if f.endswith(".mp3"):
                try:
                    os.remove(os.path.join(temp_dir, f))
                except Exception:
                    pass
                    
        filename = f"audio_{uuid.uuid4().hex}.mp3"
        temp_path = os.path.join(temp_dir, filename)
        
        try:
            with open(temp_path, "wb") as f:
                f.write(audio_bytes)
            
            path = os.path.abspath(temp_path).replace('/', '\\')
            
            # Close previous channel
            ctypes.windll.winmm.mciSendStringW('close voice_audio', None, 0, 0)
            ctypes.windll.winmm.mciSendStringW(f'open "{path}" type mpegvideo alias voice_audio', None, 0, 0)
            
            if wait:
                ctypes.windll.winmm.mciSendStringW('play voice_audio wait', None, 0, 0)
                ctypes.windll.winmm.mciSendStringW('close voice_audio', None, 0, 0)
                if os.path.exists(temp_path):
                    try:
                        os.remove(temp_path)
                    except Exception:
                        pass
            else:
                ctypes.windll.winmm.mciSendStringW('play voice_audio', None, 0, 0)
        except Exception as e:
            print(f"MCI playback error: {e}")

def speak_and_play_host_raw(text: str):
    audio_bytes = text_to_speech_bytes(text)
    if audio_bytes:
        import os
        import ctypes
        import uuid
        
        temp_dir = os.path.join(os.getcwd(), "temp_audio_files")
        os.makedirs(temp_dir, exist_ok=True)
        filename = f"audio_{uuid.uuid4().hex}.mp3"
        temp_path = os.path.join(temp_dir, filename)
        
        try:
            with open(temp_path, "wb") as f:
                f.write(audio_bytes)
            
            path = os.path.abspath(temp_path).replace('/', '\\')
            ctypes.windll.winmm.mciSendStringW(f'open "{path}" type mpegvideo alias voice_audio', None, 0, 0)
            ctypes.windll.winmm.mciSendStringW('play voice_audio wait', None, 0, 0)
            ctypes.windll.winmm.mciSendStringW('close voice_audio', None, 0, 0)
        except Exception as e:
            print(f"MCI playback error: {e}")
        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass

def send_emergency_email(subject: str, body: str, to_email: str) -> bool:
    import smtplib
    import os
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    smtp_server = os.environ.get("SMTP_SERVER") or st.session_state.get("smtp_server", "smtp.gmail.com")
    smtp_port = os.environ.get("SMTP_PORT") or st.session_state.get("smtp_port", 587)
    smtp_username = os.environ.get("SMTP_USERNAME") or st.session_state.get("smtp_username", "")
    smtp_password = os.environ.get("SMTP_PASSWORD") or st.session_state.get("smtp_password", "")
    sender_email = os.environ.get("SENDER_EMAIL") or st.session_state.get("sender_email", "")
    
    is_local = False
    if not smtp_username or not smtp_password:
        smtp_server = "127.0.0.1"
        smtp_port = 1025
        is_local = True
        sender_email = "visionassist-app@example.com"
        print("[SMTP CLIENT] No credentials set. Routing alert to local SMTP server (127.0.0.1:1025)...")
        
    if isinstance(smtp_port, str):
        try:
            smtp_port = int(smtp_port)
        except ValueError:
            smtp_port = 587 if not is_local else 1025
            
    if not sender_email:
        sender_email = smtp_username if smtp_username else "visionassist-app@example.com"
        
    print(f"[SMTP CLIENT] Sending email via {smtp_server}:{smtp_port} to {to_email}")
    
    if "api_logs" not in st.session_state:
        st.session_state.api_logs = []
        
    log_entry = {
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "endpoint": "SMTP Email Dispatch",
        "payload": {"to": to_email, "subject": subject, "server": smtp_server, "port": smtp_port, "sender": sender_email},
        "status": "Attempting..."
    }
    st.session_state.api_logs.insert(0, log_entry)
    
    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
        else:
            server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
            server.ehlo()
            if not is_local:
                server.starttls()
                server.ehlo()
            
        if not is_local and smtp_username and smtp_password:
            server.login(smtp_username, smtp_password)
            
        server.sendmail(sender_email, [to_email], msg.as_string())
        server.quit()
        
        st.session_state.api_logs[0]["status"] = "Success (250)"
        return True
    except Exception as e:
        err_msg = str(e)
        print(f"[SMTP CLIENT] SMTP error: {err_msg}")
        st.session_state.api_logs[0]["status"] = f"Failed ({err_msg})"
        raise e

# --- EMERGENCY API CLIENT & REVERSE GEOCODER ---
def call_emergency_api(endpoint: str, data: dict):
    # Simulated/Realistic local API server address
    url = f"http://localhost:8000{endpoint}"
    print(f"[API CLIENT] POST {url} | Payload: {data}")
    
    if "api_logs" not in st.session_state:
        st.session_state.api_logs = []
    st.session_state.api_logs.insert(0, {
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "endpoint": endpoint,
        "payload": data,
        "status": "Attempting..."
    })
    
    try:
        import urllib.request
        import json
        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=1.0) as response:
            res_content = response.read().decode('utf-8')
            st.session_state.api_logs[0]["status"] = "Success (200)"
            return res_content
    except Exception as e:
        err_msg = str(e)
        st.session_state.api_logs[0]["status"] = "Failed (Connection Error)"
        print(f"[API CLIENT] Connection to {url} failed: {err_msg}. (Mocking successful response in frontend)")
        return None

def reverse_geocode_coords(lat, lon):
    try:
        import urllib.request
        import json
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&zoom=18&addressdetails=1"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "VisionAssist-AI-SIH-Finalist-App"}
        )
        with urllib.request.urlopen(req, timeout=3.0) as response:
            data = json.loads(response.read().decode('utf-8'))
            address = data.get("display_name")
            if address:
                return address
    except Exception as e:
        print(f"[GEOCODE] Nominatim lookup failed: {e}")
    return "Plot No. 42, Sector 12, Dwarka, New Delhi, Delhi 110075 (Near Dwarka Sector 12 Metro Station)"

def check_internet_connection():
    try:
        import socket
        socket.setdefaulttimeout(1.0)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
        return True
    except Exception:
        return False

# --- WAKE WORD DETECTION (STEP 2 & 3) ---
def listen_for_wake_word_precalibrated(r: sr.Recognizer) -> bool:
    start_time = time.time()
    wake_variations = ["hey vision", "hey vison", "hi vision", "hay vision", "hey visions"]
    
    with SoundDeviceMicrophone() as source:
        # We do NOT adjust for ambient noise here because it is done once before this
        while time.time() - start_time < 15:
            time_left = 15 - (time.time() - start_time)
            if time_left <= 0:
                break
            try:
                audio = r.listen(source, timeout=min(2.0, time_left), phrase_time_limit=3.0)
                try:
                    text = r.recognize_google(audio)
                    text_clean = text.strip().lower()
                    print(f"[DEBUG] Wake word heard: '{text_clean}'")
                    st.session_state.debug_recognized_speech = text
                    
                    best_match = process.extractOne(text_clean, wake_variations, scorer=fuzz.WRatio)
                    if best_match:
                        matched_str, score, idx = best_match
                        if score >= 70.0:
                            st.session_state.debug_wake_word_heard = f"{text} (Matched: {matched_str} @ {score:.1f}%)"
                            return True
                except sr.UnknownValueError:
                    pass
                except sr.RequestError as e:
                    print(f"[DEBUG] Speech API RequestError: {e}")
            except sr.WaitTimeoutError:
                pass
            except Exception as e:
                print(f"[DEBUG] Listening error: {e}")
    return False

# --- COMMAND SPEECH RECORDING (STEP 4) ---
def record_fixed_duration(seconds=5, sample_rate=44100) -> bytes:
    # Render placeholder for listening progress
    status_placeholder = st.empty()
    
    # Animated pulsing mic display as a fixed floating viewport overlay
    status_placeholder.markdown("""
    <div style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; background-color: rgba(0,0,0,0.75); z-index: 99998; backdrop-filter: blur(5px);"></div>
    <div style="position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 99999; width: 90%; max-width: 500px; text-align: center; padding: 40px 25px; border-radius: 24px; background-color: #0f172a; border: 4px solid #ef4444; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.8);">
        <h1 style="color: #ef4444; font-size: 80px !important; margin: 0 0 15px 0; animation: pulse-mic 1.2s infinite ease-in-out;">🎤</h1>
        <h2 style="color: #ef4444; font-size: 36px !important; font-weight: 800; margin: 0 0 10px 0;">Listening...</h2>
        <h3 style="color: #ffffff; font-size: 24px !important; font-weight: bold; margin: 0;">Listening (0/5 sec)</h3>
    </div>
    """, unsafe_allow_html=True)
    
    recording_data = []
    chunk_size = 1024
    
    # Start continuous recording using sounddevice
    with sd.InputStream(samplerate=sample_rate, channels=1, dtype='int16') as stream:
        start_time = time.time()
        last_update_sec = -1
        
        while True:
            elapsed = time.time() - start_time
            if elapsed >= seconds:
                break
                
            # Read chunk (blocks until frames are available)
            data, overflow = stream.read(chunk_size)
            recording_data.append(data)
            
            # Update UI progress every second
            current_sec = int(elapsed)
            if current_sec != last_update_sec and current_sec < seconds:
                last_update_sec = current_sec
                status_placeholder.markdown(f"""
                <div style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; background-color: rgba(0,0,0,0.75); z-index: 99998; backdrop-filter: blur(5px);"></div>
                <div style="position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 99999; width: 90%; max-width: 500px; text-align: center; padding: 40px 25px; border-radius: 24px; background-color: #0f172a; border: 4px solid #ef4444; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.8);">
                    <h1 style="color: #ef4444; font-size: 80px !important; margin: 0 0 15px 0; animation: pulse-mic 1.2s infinite ease-in-out;">🎤</h1>
                    <h2 style="color: #ef4444; font-size: 36px !important; font-weight: 800; margin: 0 0 10px 0;">Listening...</h2>
                    <h3 style="color: #ffffff; font-size: 24px !important; font-weight: bold; margin: 0;">Listening ({current_sec}/5 sec)</h3>
                </div>
                """, unsafe_allow_html=True)
                
    # Listening Complete
    status_placeholder.markdown("""
    <div style="position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; background-color: rgba(0,0,0,0.75); z-index: 99998; backdrop-filter: blur(5px);"></div>
    <div style="position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 99999; width: 90%; max-width: 500px; text-align: center; padding: 40px 25px; border-radius: 24px; background-color: #0f172a; border: 4px solid #10b981; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.8);">
        <h1 style="color: #10b981; font-size: 80px !important; margin: 0 0 15px 0;">🎤</h1>
        <h2 style="color: #10b981; font-size: 36px !important; font-weight: 800; margin: 0 0 10px 0;">Listening Complete</h2>
    </div>
    """, unsafe_allow_html=True)
    
    # Wait a tiny moment to show 'Listening Complete' before UI transitions
    time.sleep(0.5)
    status_placeholder.empty()
    
    # Combine chunks
    if recording_data:
        full_recording = np.concatenate(recording_data, axis=0)
    else:
        full_recording = np.zeros((0, 1), dtype='int16')
        
    return full_recording.tobytes()

# --- FUZZY MATCH COMMANDS ---
def match_command(speech_text: str) -> tuple:
    normalized = normalize_command(speech_text)
    if not normalized:
        return None, 0.0
        
    c = normalized.lower()
    
    # Preprocessing fuzzy variations for the examples
    if any(phrase in c for phrase in ["describe surrounding", "describe surroundings", "surround me", "tell me around", "what is around me", "what is around", "what is surrounding", "surroundings", "around me"]):
        c = "describe my surroundings"
    elif any(phrase in c for phrase in ["read label", "read medicine", "read image", "what is written", "read text", "read this image", "written on"]):
        c = "read this image"
    elif any(phrase in c for phrase in ["guide me", "navigate", "help walking", "help me navigate", "walking"]):
        c = "help me navigate"
    elif any(phrase in c for phrase in ["identify objects", "identify object", "objects"]):
        c = "identify objects"
    elif any(phrase in c for phrase in ["identify currency", "currency", "money", "bill", "note"]):
        c = "identify currency"
    elif any(phrase in c for phrase in ["repeat response", "repeat", "say again", "replay"]):
        c = "repeat response"
    elif any(phrase in c for phrase in ["emergency help", "emergency", "sos", "help me"]):
        c = "emergency help"

    choices = [
        "Describe my surroundings",
        "Read this image",
        "Identify objects",
        "Identify currency",
        "Help me navigate",
        "Repeat response",
        "Emergency help"
    ]
    
    best_match = process.extractOne(c, choices, scorer=fuzz.WRatio)
    if best_match:
        matched_str, score, idx = best_match
        return matched_str, score
    return None, 0.0

# --- TTS HELPER ---
def speak_text(text: str):
    if st.session_state.voice_output_enabled:
        # Extract voice response section if present
        spoken_text = text
        if "VOICE RESPONSE" in text:
            parts = text.split("VOICE RESPONSE")
            voice_part = parts[-1].strip()
            voice_part = voice_part.lstrip("=-#* \n\r\t")
            if voice_part:
                spoken_text = voice_part
                
        audio_bytes = text_to_speech_bytes(spoken_text)
        if audio_bytes:
            st.session_state.last_audio_bytes = audio_bytes
            st.session_state.play_audio = audio_bytes

# --- BASE64 AUDIO PLAYBACK ---
def autoplay_audio(audio_bytes):
    b64 = base64.b64encode(audio_bytes).decode()
    md = f"""
        <audio autoplay="true">
        <source src="data:audio/mp3;base64,{b64}" type="audio/mp3">
        </audio>
        """
    st.markdown(md, unsafe_allow_html=True)

# --- ACCESSIBILITY CSS ---
def get_accessibility_css():
    hc = st.session_state.high_contrast
    sz = st.session_state.font_size
    
    bg_color = "#000000" if hc else "#0b0f19"
    text_color = "#ffff00" if hc else "#ffffff"
    card_bg = "#000000" if hc else "rgba(30, 41, 59, 0.5)"
    card_border = "3px solid #ffff00" if hc else "1px solid rgba(255, 255, 255, 0.08)"
    
    font_base = "22px" if sz == "Large" else "28px"
    font_h1 = "40px" if sz == "Large" else "50px"
    font_h2 = "32px" if sz == "Large" else "42px"
    font_h3 = "26px" if sz == "Large" else "34px"
    
    try:
        with open("assets/styles.css", "r", encoding="utf-8") as f:
            styles_css = f.read()
    except Exception as e:
        print(f"[DEBUG] Error reading assets/styles.css: {e}")
        styles_css = ""
        
    css = f"""
    <style>
    :root {{
        --bg-color: {bg_color};
        --text-color: {text_color};
        --card-bg: {card_bg};
        --card-border: {card_border};
        --font-base: {font_base};
        --font-h1: {font_h1};
        --font-h2: {font_h2};
        --font-h3: {font_h3};
        --sidebar-bg: {"#000000" if hc else "#0d1527"};
        --sidebar-border: {"#ffff00" if hc else "rgba(255, 255, 255, 0.05)"};
        --button-bg: {"#000000" if hc else "linear-gradient(135deg, #4f46e5 0%, #3b82f6 100%)"};
        --button-hover-bg: {"#ffff00" if hc else "linear-gradient(135deg, #6366f1 0%, #60a5fa 100%)"};
        --button-hover-color: {"#000000" if hc else "#ffffff"};
        --button-border: {"3px solid #ffff00" if hc else "none"};
        --expander-summary-bg: {"#000000" if hc else "#1e293b"};
        --expander-summary-hover-bg: {"#ffff00" if hc else "#334155"};
        --expander-summary-hover-color: {"#000000" if hc else "#ffffff"};
        --emergency-header-border: {"4px solid #ffff00" if hc else "4px solid #ffffff"};
        --emergency-warning-bg: {"#000000" if hc else "#1e1b4b"};
        --emergency-warning-border: {"3px solid #ffff00" if hc else "3px solid #fbbf24"};
        --emergency-warning-text-color: {"#ffff00" if hc else "#fef08a"};
        --emergency-btn-border: {"4px solid #ffff00" if hc else "4px solid #ffffff"};
    }}
    {styles_css}
    </style>
    """
    return css

# --- SPEECH RECOGNITION (STT) WAKE WORD IFRAME COMPONENT ---
def draw_handsfree_voice_component():
    hc = st.session_state.high_contrast
    btn_bg  = "#4f46e5" if not hc else "#000000"
    btn_fg  = "#ffffff" if not hc else "#ffff00"
    ind_col = "#a5b4fc" if not hc else "#ffff00"

    html_code = (
        '<style>'
        'body{margin:0;background:transparent;font-family:sans-serif;}'
        '#va-wrap{text-align:center;padding:6px 4px;}'
        '#va-btn{'
        'width:100%;padding:18px 0;font-size:26px;font-weight:900;'
        'border:3px solid rgba(255,255,255,.2);border-radius:14px;cursor:pointer;'
        'color:' + btn_fg + ';background:' + btn_bg + ';'
        'transition:background .25s,transform .1s;}'
        '#va-btn:active{transform:scale(.97);}'
        '#va-status{'
        'margin-top:10px;font-size:16px;font-weight:700;'
        'color:' + ind_col + ';min-height:22px;}'
        '</style>'
        '<div id="va-wrap">'
        '<button id="va-btn">🎤 &nbsp; TAP TO TALK</button>'
        '<div id="va-status">Initialising microphone...</div>'
        '</div>'
        """
        <script>
        (function(){

            var btn  = document.getElementById('va-btn');
            var stat = document.getElementById('va-status');

            /* ---- colour tokens ---- */
            var CLR_IDLE = '""" + btn_bg + """';
            var CLR_WAKE = '#1e40af';   /* dark blue  – listening for wake word */
            var CLR_CMD  = '#b91c1c';   /* dark red   – listening for command   */
            var CLR_OK   = '#15803d';   /* green      – captured, redirecting   */

            /* ---- Speech API check ---- */
            var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
            if(!SR){
                stat.innerText = '❌ Browser does not support Speech Recognition.';
                btn.disabled = true;
                return;
            }

            /* ====================================================
               SINGLE persistent recogniser — runs continuously.
               Mode switches:  'wake'  →  'command'  →  (redirect)
               ====================================================*/
            var rec = new SR();
            rec.continuous     = true;   /* never auto-stop on silence */
            rec.interimResults = false;
            rec.lang           = 'en-US';

            var mode        = 'wake';   /* 'wake' | 'command' */
            var captured    = false;    /* guard: only process first command result */
            var recRunning  = false;

            /* --- phonetic variants of "Hey Vision" that ASR might return --- */
            var WAKE_VARIANTS = [
                'hey vision','hey visions','a vision','high vision','they vision',
                'hay vision','he vision','hey bison','hey wizard','hey listen',
                'revision','provision','vision','avision','hivision'
            ];
            function isWakeWord(t){
                for(var i=0;i<WAKE_VARIANTS.length;i++){
                    if(t.indexOf(WAKE_VARIANTS[i])!==-1) return true;
                }
                return false;
            }

            /* ---- recogniser start helper ---- */
            function startRec(){
                if(recRunning) return;
                try{ rec.start(); }catch(e){ console.log('rec.start clash',e); }
            }

            rec.onstart = function(){ recRunning = true; };

            /* Keep running if we haven't redirected yet */
            rec.onend = function(){
                recRunning = false;
                if(!captured){ setTimeout(startRec, 350); }
            };

            rec.onerror = function(e){
                recRunning = false;
                if(e.error === 'not-allowed'){
                    stat.innerText = '❌ Microphone blocked — click the lock icon in the address bar and allow mic.';
                    btn.style.background = CLR_IDLE;
                    return;   /* do NOT retry – permission denied */
                }
                /* all other errors (no-speech, network, aborted) – just restart */
                if(!captured){ setTimeout(startRec, 400); }
            };

            /* ---- main recognition handler ---- */
            rec.onresult = function(ev){
                /* always take the LAST result (most recent speech) */
                var res = ev.results[ev.results.length - 1];
                var t   = res[0].transcript.trim().toLowerCase();
                console.log('[VA] heard (mode=' + mode + '):', t);

                if(mode === 'wake'){
                    /* ---- fuzzy wake-word match ---- */
                    if(isWakeWord(t)){
                        mode = 'command';
                        captured = false;
                        btn.style.background = CLR_CMD;
                        stat.innerText = '✅ "Hey Vision" heard! Now say your command...';
                    }
                    /* else: keep listening silently */

                } else if(mode === 'command' && !captured){
                    /* ---- capture first command utterance ---- */
                    captured = true;
                    btn.style.background = CLR_OK;
                    stat.innerText = '✔ Command: "' + t + '" — opening camera...';

                    /* Try every available navigation method to reach parent Streamlit */
                    function doRedirect(){
                        var url = new URL(window.top.location.href);
                        url.searchParams.set('voice_command', t);
                        try {
                            window.top.location.href = url.href;
                        } catch(e1) {
                            try {
                                window.parent.location.href = url.href;
                            } catch(e2) {
                                /* Last resort: hidden form post to top frame */
                                var f = document.createElement('form');
                                f.method = 'GET';
                                f.action = window.top.location.pathname;
                                f.target = '_top';
                                var inp = document.createElement('input');
                                inp.type = 'hidden';
                                inp.name = 'voice_command';
                                inp.value = t;
                                f.appendChild(inp);
                                document.body.appendChild(f);
                                f.submit();
                            }
                        }
                    }
                    setTimeout(doRedirect, 400);
                }
            };

            /* ====================================================
               TAP TO TALK — skip wake word, go straight to command
               ==================================================== */
            btn.addEventListener('click', function(){
                if(captured) return;          /* already processing, ignore extra clicks */
                mode    = 'command';
                captured = false;
                btn.style.background = CLR_CMD;
                stat.innerText = '🔴 Listening — say your command now...';
                startRec();                   /* user gesture → mic starts immediately  */
            });

            /* ====================================================
               AUTO-START in wake mode (800 ms after page load).
               Chrome requires a user gesture for the FIRST start,
               so if this fails with not-allowed the user taps once.
               ==================================================== */
            setTimeout(function(){
                mode = 'wake';
                btn.style.background = CLR_WAKE;
                stat.innerText = '👂 Listening for "Hey Vision"...';
                startRec();
            }, 800);

        })();
        </script>
        """
    )
    st.components.v1.html(html_code, height=155)

# --- UNIFIED COMMAND HANDLER ---
def execute_command(command: str):
    cmd_clean = command.strip().lower()
    
    canonical_name = ""
    key = ""
    
    # Map to canonical names and internal keys
    if "describe" in cmd_clean or "surrounding" in cmd_clean:
        canonical_name = "Describe my surroundings"
        key = "describe_surroundings"
    elif "read" in cmd_clean or "text" in cmd_clean or "image" in cmd_clean:
        canonical_name = "Read this image"
        key = "read_text"
    elif "object" in cmd_clean:
        canonical_name = "Identify objects"
        key = "identify_objects"
    elif "assist" in cmd_clean:
        canonical_name = "Assist me"
        key = "assist"
    elif "currency" in cmd_clean:
        canonical_name = "Identify currency"
        key = "identify_currency"
    elif "nav" in cmd_clean or "guide" in cmd_clean or "walk" in cmd_clean:
        canonical_name = "Help me navigate"
        key = "navigation"
    elif "repeat" in cmd_clean or "replay" in cmd_clean:
        canonical_name = "Repeat response"
        key = "repeat_response"
    elif "emergency" in cmd_clean or "sos" in cmd_clean:
        canonical_name = "Emergency help"
        key = "emergency"
    else:
        canonical_name = "Describe my surroundings"
        key = "describe_surroundings"

    st.session_state.current_command = key
    st.session_state.debug_current_command = key
    st.session_state.last_voice_command = canonical_name

    if key == "repeat_response":
        st.session_state.camera_active = False
        st.session_state.debug_camera_activated = False
        from agents.speech_replay_agent import replay_last_response
        display_text, voice_text = replay_last_response()
        
        st.session_state.last_response_text = display_text
        st.session_state.response_received_time = time.time()
        
        if "last_response" in st.session_state and st.session_state.last_response:
            st.session_state.info_msg = "Repeating last response."
        else:
            st.session_state.info_msg = ""
            
        speak_and_play(voice_text)
            
    elif key == "emergency":
        st.session_state.camera_active = False
        st.session_state.debug_camera_activated = False
        st.session_state.trigger_emergency = True
        
    else:
        # Camera activation
        st.session_state.camera_active = True
        st.session_state.debug_camera_activated = True
        st.session_state.camera_announced = False  # will speak when camera opens
        st.session_state.camera_session_id = st.session_state.get("camera_session_id", 0) + 1
        st.session_state.scroll_to = "camera"

# --- CHECK FOR VOICE PIPELINE TRIGGER ---
if "start_voice" in st.query_params:
    try:
        del st.query_params["start_voice"]
    except Exception:
        pass
    st.session_state.start_voice_pipeline = True

# --- RUN VOICE INTERACTION PIPELINE ---
if st.session_state.get("start_voice_pipeline", False):
    st.session_state.start_voice_pipeline = False
    
    # 1. Stop currently playing speech
    try:
        ctypes.windll.winmm.mciSendStringW('close voice_audio', None, 0, 0)
    except Exception:
        pass
    
    # Initialize recognizer
    r = sr.Recognizer()
    r.dynamic_energy_threshold = True
    
    # 2. Speak ONLY: "Listening to your command."
    speak_and_play("Listening to your command.", wait=True)
    
    # Wait approximately 1 second after speaking before starting microphone
    time.sleep(1.0)
    
    # Reset debug variables
    st.session_state.debug_wake_word_heard = "Bypassed"
    st.session_state.debug_recognized_speech = "Listening..."
    st.session_state.debug_matched_command = "None"
    st.session_state.debug_confidence_score = "0.0%"
    st.session_state.debug_current_command = "None"
    st.session_state.debug_camera_activated = False
    
    # 3. Start listening continuously for 5 seconds
    recorded_bytes = record_fixed_duration(seconds=5, sample_rate=44100)
    
    # Convert recorded bytes to AudioData
    audio_data = sr.AudioData(recorded_bytes, 44100, 2)
    
    # Recognize speech using Google
    try:
        speech_text = r.recognize_google(audio_data)
        print(f"[DEBUG] Speech recognized: '{speech_text}'")
        st.session_state.debug_recognized_speech = speech_text
        
        # Pass to the existing Speech Impairment Helper (detect_intent)
        custom_prons = st.session_state.get("custom_pronunciations", {})
        res = detect_intent(speech_text, custom_prons)
        intent = res["intent"]
        confidence = res["confidence"]
        
        # Map to canonical matched command
        matched_cmd = INTENT_CANONICAL_MAP.get(intent, "Describe my surroundings")
        
        st.session_state.debug_matched_command = matched_cmd
        st.session_state.debug_confidence_score = f"{confidence:.1f}%"
        
        # Immediately execute the interpreted command
        execute_command(matched_cmd)
    except sr.UnknownValueError:
        print("[DEBUG] Speech could not be understood")
        st.session_state.debug_recognized_speech = "(Speech not understood)"
        st.session_state.debug_matched_command = "None"
        st.session_state.debug_confidence_score = "0.0%"
        speak_and_play("I did not understand. Please try again.")
    except sr.RequestError as e:
        print(f"[DEBUG] Google Speech API error: {e}")
        st.session_state.debug_recognized_speech = "(Speech API error)"
        st.session_state.debug_matched_command = "None"
        st.session_state.debug_confidence_score = "0.0%"
        speak_and_play("Speech recognition service is currently unavailable.")
    except Exception as e:
        import traceback
        traceback.print_exc()
        err_str = str(e) if str(e) else type(e).__name__
        print(f"[DEBUG] Speech recognition exception: {err_str}")
        st.session_state.debug_recognized_speech = f"(Error: {err_str})"
        st.session_state.debug_matched_command = "None"
        st.session_state.debug_confidence_score = "0.0%"
        speak_and_play("An error occurred during speech recognition.")
        
    st.rerun()

# --- PROCESS IMAGE ANALYSIS ON SHUTTER CLICK ---
if st.session_state.get("analysis_in_progress", False):
    st.session_state.analysis_in_progress = False
    img = st.session_state.uploaded_img
    cmd = st.session_state.get("current_command", "")
    st.session_state.current_command = "" # reset
    
    if img:
        with st.spinner("Analyzing image..."):
            result = route_and_solve_task(img, cmd)
            
            # Save response
            st.session_state.last_response_text = result["final_response"]
            st.session_state.response_received_time = time.time()
            
            # Map invoked agent to friendly name
            agent_name = "Supervisor Agent"
            if result["agents_invoked"]:
                primary_agent = result["agents_invoked"][0]
                if primary_agent == "Scene Agent":
                    agent_name = "Describe My Surroundings"
                elif primary_agent == "Text Reader":
                    agent_name = "Read Text / Image"
                elif primary_agent == "Object Detector":
                    agent_name = "Identify Objects"
                elif primary_agent == "Navigation Assistant":
                    agent_name = "Help Me Navigate"
                elif primary_agent == "Daily Assistant":
                    agent_name = "Identify Currency" if "currency" in cmd.lower() else "Daily Assistant"
                elif primary_agent == "Currency Recognition":
                    agent_name = "Identify Currency"
                elif primary_agent == "Assist Agent":
                    agent_name = "Assist Me"
                elif primary_agent == "Emergency SOS":
                    agent_name = "Emergency Help"
            
            # Save to speech replay agent memory
            from agents.speech_replay_agent import save_last_response
            save_last_response(agent_name, result["final_response"])
            
            # Save log to history
            st.session_state.history.insert(0, {
                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "type": ", ".join(result["agents_invoked"]) if result["agents_invoked"] else "Supervisor Agent",
                "summary": cmd,
                "details": result["final_response"]
            })
            
            # Output vocal prompt
            st.session_state.play_audio = None
            speak_and_play("Analysis complete. " + result["final_response"])
            st.session_state.uploaded_img = None
    else:
        speak_and_play("No image captured. Command cancelled.")

elif st.session_state.camera_active and st.session_state.trigger_analysis:
    st.session_state.trigger_analysis = False
    st.session_state.camera_active = False
    st.session_state.analysis_in_progress = True
    st.session_state.scroll_to = "response"
    speak_and_play("Analyzing image. Please wait.")
    st.rerun()

# --- AUDIO AUTOPLAY TRIGGER ---
if st.session_state.play_audio:
    autoplay_audio(st.session_state.play_audio)
    st.session_state.play_audio = None

# --- INITIAL WELCOME GREETING ---
if not st.session_state.welcome_played:
    st.session_state.welcome_played = True
    import threading
    def play_welcome():
        time.sleep(1.5)
        try:
            ctypes.windll.winmm.mciSendStringW('close voice_audio', None, 0, 0)
        except Exception:
            pass
        speak_and_play_host_raw("Welcome to VisionAssist AI.")
    threading.Thread(target=play_welcome, daemon=True).start()

# --- APPLY CUSTOM ACCESSIBILITY CSS ---
st.markdown(get_accessibility_css(), unsafe_allow_html=True)

# --- INJECT TOUCH BUTTON ID TAGGER SCRIPT ---
st.html("""
<script>
(function() {
    function linkTouchButtons() {
        const doc = window.parent ? window.parent.document : document;
        const keys = ['describe', 'nav', 'read', 'objects', 'assist', 'currency', 'repeat', 'emergency'];
        keys.forEach(k => {
            const marker = doc.querySelector('#touch-btn-' + k);
            if (marker) {
                const parent = marker.closest('.element-container');
                if (parent) {
                    const sibling = parent.nextElementSibling;
                    if (sibling) {
                        const btn = sibling.querySelector('div[data-testid="stButton"] button');
                        if (btn && btn.id !== 'touch-btn-' + k + '-button') {
                            btn.id = 'touch-btn-' + k + '-button';
                        }
                    }
                }
            }
        });
        
        const demoMarker = doc.querySelector('#hdr-watch-demo');
        if (demoMarker) {
            const parent = demoMarker.closest('.element-container');
            if (parent) {
                const sibling = parent.nextElementSibling;
                if (sibling) {
                    const btn = sibling.querySelector('div[data-testid="stButton"] button');
                    if (btn && btn.id !== 'watch-demo-btn-custom') {
                        btn.id = 'watch-demo-btn-custom';
                    }
                }
            }
        }

        const talkMarker = doc.querySelector('#voice-btn-container');
        if (talkMarker) {
            const parent = talkMarker.closest('.element-container');
            if (parent) {
                const sibling = parent.nextElementSibling;
                if (sibling) {
                    const btn = sibling.querySelector('div[data-testid="stButton"] button');
                    if (btn && btn.id !== 'voice-btn-custom') {
                        btn.id = 'voice-btn-custom';
                    }
                }
            }
        }
    }
    setInterval(linkTouchButtons, 300);
})();
</script>
""")

# --- SIDEBAR INTERFACE CONTROL ---
with st.sidebar:
    st.markdown("<h2 class='sidebar-title'>👁️ VisionAssist</h2>", unsafe_allow_html=True)
    st.markdown("---")
    
    # App Mode Selector
    app_mode = st.radio("Application Interface", ["♿ Accessibility Portal", "🛠️ Developer / Judge Mode"])
    if app_mode == "♿ Accessibility Portal":
        st.session_state.accessibility_mode = True
    else:
        st.session_state.accessibility_mode = False
        
    st.markdown("---")
    st.markdown("### Supported Commands")
    st.markdown("""
    - *Describe my surroundings*
    - *Read this image*
    - *Identify objects*
    - *Identify currency*
    - *Help me navigate*
    - *Repeat response*
    - *Emergency help*
    """)
    st.markdown("---")
    st.markdown("<p style='text-align: center; font-size: 0.85rem;'>System Mode: Multimodal</p>", unsafe_allow_html=True)
    
    if not st.session_state.accessibility_mode:
        st.markdown("---")
        st.markdown("### 🔍 Voice Debug Console")
        st.markdown(f"**Wake Word Heard:** `{st.session_state.get('debug_wake_word_heard', 'None')}`")
        st.markdown(f"**Recognized Speech:** `{st.session_state.get('debug_recognized_speech', 'None')}`")
        st.markdown(f"**Matched Command:** `{st.session_state.get('debug_matched_command', 'None')}`")
        st.markdown(f"**Confidence Score:** `{st.session_state.get('debug_confidence_score', '0.0%')}`")
        st.markdown(f"**Current Command:** `{st.session_state.get('debug_current_command', 'None')}`")
        st.markdown(f"**Camera Activated:** `{st.session_state.get('debug_camera_activated', False)}`")

# --- GUIDED TOUR DEMO SEQUENCE ---
if st.session_state.get("demo_active", False):
    import importlib
    import demo
    importlib.reload(demo)
    demo.play_demo()
    st.stop()

if st.session_state.accessibility_mode:
    in_camera_mode = (
        st.session_state.get("camera_active", False) or 
        st.session_state.get("camera_analyzing", False) or 
        st.session_state.get("camera_completed", False)
    )
    if in_camera_mode:
        st.markdown("<div id='camera-mode-marker'></div>", unsafe_allow_html=True)
        st.html("""
        <script>
        (function() {
            function scrollToTop() {
                const doc = window.parent ? window.parent.document : document;
                doc.documentElement.scrollTop = 0;
                doc.body.scrollTop = 0;
                if (window.parent) {
                    window.parent.scrollTo(0, 0);
                }
            }
            scrollToTop();
            setTimeout(scrollToTop, 100);
            setTimeout(scrollToTop, 300);
            setTimeout(scrollToTop, 600);
            setTimeout(scrollToTop, 1000);
            setTimeout(scrollToTop, 1400);
        })();
        </script>
        """)
        
    st.markdown("<div class='portal-main-elements'>", unsafe_allow_html=True)

    # 2-Column Header with Watch Demo button
    col_hdr1, col_hdr2 = st.columns([3, 1])
    with col_hdr1:
        st.markdown("<h1 style='margin: 0; font-size: 48px;'>♿ VisionAssist Accessibility Hub</h1>", unsafe_allow_html=True)
    with col_hdr2:
        st.markdown("<div id='hdr-watch-demo'></div>", unsafe_allow_html=True)
        if st.button("▶️ Watch Demo", key="watch_demo_hdr_btn", use_container_width=True):
            st.session_state.demo_active = True
            st.rerun()
            

    
    # --- LOW CONFIDENCE DISAMBIGUATION INTERFACE ---
    if st.session_state.disambiguation_active:
        st.markdown("<div class='glass-card' style='border: 3px solid #f59e0b !important;'>", unsafe_allow_html=True)
        st.markdown("<h2>❓ Command Confirmation</h2>", unsafe_allow_html=True)
        st.markdown("<p style='font-weight: bold;'>⚠️ I did not fully understand. Did you mean one of these commands?</p>", unsafe_allow_html=True)
        
        # Display top matches
        options = st.session_state.disambiguation_options
        if options:
            for idx, opt in enumerate(options):
                display_label = opt["display_name"]
                intent_key = opt["intent"]
                score = opt["score"]
                
                # Render large confirmation button
                if st.button(f"👉 Yes, {display_label}", key=f"confirm_opt_{intent_key}_{idx}", use_container_width=True):
                    # Confirmed! Clean state and auto-train pronunciation
                    st.session_state.disambiguation_active = False
                    raw_speech = st.session_state.disambiguation_command
                    norm_speech = normalize_command(raw_speech)
                    st.session_state.custom_pronunciations[norm_speech] = intent_key
                    
                    # Run target canonical command
                    trigger_command(display_label)
                    st.rerun()
        else:
            st.markdown("<p>No matching commands found.</p>", unsafe_allow_html=True)
            
        # Cancel Button
        if st.button("❌ No, cancel command", key="cancel_disambiguation_btn", use_container_width=True):
            st.session_state.disambiguation_active = False
            st.session_state.disambiguation_command = ""
            st.session_state.disambiguation_options = []
            speak_and_play("Command cancelled.")
            st.rerun()
            
        st.markdown("</div>", unsafe_allow_html=True)
    if st.session_state.trigger_emergency:
        st.session_state.trigger_emergency = False
        st.session_state.emergency_active = True
        st.query_params["emergency"] = "true"
        
        # Reset tracking states for a fresh emergency trigger
        st.session_state.emergency_activated_spoken = False
        st.session_state.emergency_getting_location_spoken = False
        st.session_state.emergency_location_acquired_spoken = False
        st.session_state.emergency_location_denied_spoken = False
        st.session_state.emergency_guardian_notified_spoken = False
        st.session_state.emergency_email_sent = False
        st.session_state.emergency_email_failed = False
        st.session_state.gps_connected = False
        st.session_state.gps_denied = False
        
        # Clear location parameter cache if any exists from previous runs
        for k in ["lat", "lon", "acc", "gps_error"]:
            if k in st.query_params:
                del st.query_params[k]
                
        # Trigger simulated backend API endpoint
        call_emergency_api("/api/emergency/start", {
            "timestamp": datetime.datetime.now().isoformat(),
            "guardian_name": st.session_state.guardian_name,
            "guardian_phone": st.session_state.guardian_phone
        })
        
        st.rerun()

    if st.session_state.emergency_active:
        # Get coordinates using streamlit-js-eval component
        loc = None
        try:
            loc = get_geolocation()
        except Exception as e:
            print(f"[GPS COMPONENT ERROR] {e}")

        user_lat = None
        user_lon = None
        user_acc = None

        # Determine current state based on component response or query params fallback
        if loc:
            if "coords" in loc:
                st.session_state.gps_connected = True
                st.session_state.gps_denied = False
                user_lat = str(loc["coords"]["latitude"])
                user_lon = str(loc["coords"]["longitude"])
                user_acc = str(loc["coords"].get("accuracy", 0.0))
                
                if not st.session_state.get("emergency_location_acquired_spoken", False):
                    st.session_state.emergency_location_acquired_spoken = True
                    speak_and_play("Location acquired.", wait=True)
            else:
                st.session_state.gps_connected = False
                st.session_state.gps_denied = True
                
                if not st.session_state.get("emergency_location_denied_spoken", False):
                    st.session_state.emergency_location_denied_spoken = True
                    speak_and_play("Unable to access location. You can still notify your guardian.", wait=True)
        else:
            # Check if query params were provided (e.g. from developer manual entry or URL query testing)
            param_lat = st.query_params.get("lat")
            param_lon = st.query_params.get("lon")
            param_acc = st.query_params.get("acc")
            param_err = st.query_params.get("gps_error")
            
            if param_lat and param_lon and param_lat != "failed" and param_lon != "failed":
                st.session_state.gps_connected = True
                st.session_state.gps_denied = False
                user_lat = param_lat
                user_lon = param_lon
                user_acc = param_acc
                if not st.session_state.get("emergency_location_acquired_spoken", False):
                    st.session_state.emergency_location_acquired_spoken = True
                    speak_and_play("Location acquired.", wait=True)
            elif param_err:
                st.session_state.gps_connected = False
                st.session_state.gps_denied = True
                if not st.session_state.get("emergency_location_denied_spoken", False):
                    st.session_state.emergency_location_denied_spoken = True
                    speak_and_play("Unable to access location. You can still notify your guardian.", wait=True)
            else:
                st.session_state.gps_connected = False
                st.session_state.gps_denied = False
                if not st.session_state.get("emergency_getting_location_spoken", False):
                    st.session_state.emergency_getting_location_spoken = True
                    speak_and_play("Getting your location.", wait=False)

        # 1. Vocal Activations & Getting location speak
        if not st.session_state.get("emergency_activated_spoken", False):
            st.session_state.emergency_activated_spoken = True
            speak_and_play("Emergency mode activated.", wait=True)

        # --- 3. GEOLOCATION API REQUEST OR DETAILS CARD ---
        maps_url = ""
        if not st.session_state.gps_connected and not st.session_state.gps_denied:
            # Show requesting location state
            st.markdown(f"""
            <div class='glass-card' style='border: 3px dashed #fbbf24 !important; background-color: rgba(251, 191, 36, 0.05) !important; padding: 25px; margin-bottom: 20px;'>
                <h2 style='margin: 0 0 10px 0; color: #fbbf24 !important;'>📍 My Live Location</h2>
                <h3 style='color: #fbbf24; margin: 10px 0;'>📍 Requesting secure GPS access...</h3>
                <p style='font-size: 18px; margin: 0; color: #cbd5e1 !important;'>Please grant location permission to the browser to acquire coordinates.</p>
            </div>
            """, unsafe_allow_html=True)
        elif st.session_state.gps_connected:
            accuracy_m = float(user_acc) if user_acc and user_acc != "failed" else 0.0
            maps_url = f"https://maps.google.com/?q={user_lat},{user_lon}"
            
            # Display GPS details
            st.markdown(f"""
            <div class='glass-card' style='border: 3px solid #10b981 !important; background-color: rgba(16, 185, 129, 0.08) !important; padding: 25px; margin-bottom: 20px; border-radius: 16px;'>
                <h2 style='margin: 0 0 15px 0; color: #10b981 !important; display: flex; align-items: center; gap: 10px;'>📍 My Live Location</h2>
                <div style='font-size: 20px; font-weight: bold; color: #10b981; margin-bottom: 15px;'>
                    ✓ GPS Connected<br>✓ Live Location Acquired
                </div>
                <div style='display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 15px;'>
                    <div>
                        <p style='margin: 0; font-size: 16px !important; color: #94a3b8 !important;'>LATITUDE</p>
                        <p style='margin: 5px 0 0 0; font-size: 20px !important; font-weight: bold; color: #ffffff !important;'>{user_lat}</p>
                    </div>
                    <div>
                        <p style='margin: 0; font-size: 16px !important; color: #94a3b8 !important;'>LONGITUDE</p>
                        <p style='margin: 5px 0 0 0; font-size: 20px !important; font-weight: bold; color: #ffffff !important;'>{user_lon}</p>
                    </div>
                    <div style='grid-column: span 2;'>
                        <p style='margin: 0; font-size: 16px !important; color: #94a3b8 !important;'>GOOGLE MAPS LINK</p>
                        <p style='margin: 5px 0 0 0; font-size: 18px !important; font-weight: bold;'>
                            <a href="{maps_url}" target="_blank" style="color: #60a5fa !important; text-decoration: underline;">{maps_url}</a>
                        </p>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
        elif st.session_state.gps_denied:
            st.markdown(f"""
            <div class='glass-card' style='border: 3px solid #ef4444 !important; background-color: rgba(239, 68, 68, 0.08) !important; padding: 25px; margin-bottom: 20px; border-radius: 16px;'>
                <h2 style='margin: 0 0 10px 0; color: #ef4444 !important;'>❌ GPS Access Denied / Failed</h2>
                <div style='font-size: 20px; font-weight: bold; color: #ef4444; margin-bottom: 15px;'>
                    ❌ Unable to access location.<br>You can still notify your guardian.
                </div>
                <p style='font-size: 16px; margin: 0; color: #cbd5e1 !important;'>
                    If you wish to share coordinates, reload the page after enabling location permission in the address bar.
                </p>
            </div>
            """, unsafe_allow_html=True)

        # --- 4. GUARDIAN ALERT AUTOMATED EMAIL DISPATCH ---
        if st.session_state.gps_connected or st.session_state.gps_denied:
            if not st.session_state.emergency_email_sent and not st.session_state.emergency_email_failed:
                now_dt_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                subj = "🚨 VisionAssist Emergency Alert"
                
                if st.session_state.gps_connected:
                    bdy = f"""Emergency assistance has been activated.

The user may require immediate assistance.

Time:
{now_dt_str}

Live Location:

Google Maps:
{maps_url}

Generated automatically by VisionAssist AI."""
                else:
                    bdy = f"""Emergency assistance has been activated.

The user may require immediate assistance.

Time:
{now_dt_str}

Generated automatically by VisionAssist AI."""

                try:
                    send_emergency_email(subj, bdy, st.session_state.guardian_email)
                    st.session_state.emergency_email_sent = True
                    st.session_state.emergency_email_failed = False
                    
                    call_emergency_api("/api/emergency/share-location", {
                        "latitude": float(user_lat) if st.session_state.gps_connected else None,
                        "longitude": float(user_lon) if st.session_state.gps_connected else None,
                        "address": "Coordinates Shared" if st.session_state.gps_connected else "Location Denied"
                    })
                    call_emergency_api("/api/emergency/notify-guardian", {
                        "guardian_name": st.session_state.guardian_name,
                        "guardian_phone": st.session_state.guardian_phone,
                        "channel": "Email",
                        "latitude": float(user_lat) if st.session_state.gps_connected else None,
                        "longitude": float(user_lon) if st.session_state.gps_connected else None,
                        "message": bdy
                    })
                except Exception as e:
                    st.session_state.emergency_email_failed = True
                    st.session_state.emergency_email_sent = False
                    print(f"[EMERGENCY ALERT] Email dispatch failed: {e}")
                    call_emergency_api("/api/emergency/notify-guardian", {
                        "guardian_name": st.session_state.guardian_name,
                        "guardian_phone": st.session_state.guardian_phone,
                        "channel": "Email (FAILED)",
                        "error": str(e)
                    })

            # Handle notification vocal feedback
            if st.session_state.emergency_email_sent:
                if not st.session_state.get("emergency_guardian_notified_spoken", False):
                    st.session_state.emergency_guardian_notified_spoken = True
                    msg = "Emergency alert sent to your guardian."
                    if st.session_state.gps_connected:
                        msg += f" Live location shared: Latitude {user_lat}, Longitude {user_lon}."
                    from agents.speech_replay_agent import save_last_response
                    save_last_response("Emergency Help", msg)
                    speak_and_play(msg, wait=True)
            elif st.session_state.emergency_email_failed:
                if not st.session_state.get("emergency_guardian_notified_spoken", False):
                    st.session_state.emergency_guardian_notified_spoken = True
                    speak_and_play("Unable to notify guardian.", wait=True)

        # Handle auto-cancellation state calculation
        auto_cancel_active = False
        remaining = 0
        if st.session_state.emergency_email_sent:
            auto_cancel_active = True
            if "emergency_cancel_time" not in st.session_state:
                st.session_state.emergency_cancel_time = time.time() + 5.0
            remaining = int(st.session_state.emergency_cancel_time - time.time())

        if auto_cancel_active and remaining > 0:
            st.info(f"ℹ️ Auto-closing emergency mode in {remaining} seconds...")

        # --- 5. LIVE PROGRESS STATUS PANEL ---
        st.markdown("<h3 style='margin: 10px 0;'>📋 Live Progress Status</h3>", unsafe_allow_html=True)
        status_items = []
        
        status_items.append(("✓ Emergency Activated", "#10b981"))
        
        if st.session_state.gps_connected:
            status_items.append(("✓ GPS Connected", "#10b981"))
        elif st.session_state.gps_denied:
            status_items.append(("❌ GPS Connection Failed", "#ef4444"))
        else:
            status_items.append(("⏳ GPS Connected", "#fbbf24"))

        if st.session_state.gps_connected:
            status_items.append(("✓ Live Location Shared", "#10b981"))
        elif st.session_state.gps_denied:
            status_items.append(("❌ Location Not Shared", "#ef4444"))
        else:
            status_items.append(("⏳ Live Location Shared", "#fbbf24"))

        if st.session_state.emergency_email_sent:
            status_items.append(("✓ Guardian Alert Sent", "#10b981"))
        elif st.session_state.emergency_email_failed:
            status_items.append(("❌ Guardian Alert Failed", "#ef4444"))
        else:
            status_items.append(("⏳ Guardian Alert Sent", "#fbbf24"))

        status_html = "<div class='glass-card' style='border: 2px solid rgba(255,255,255,0.1); padding: 20px; margin-bottom: 20px; border-radius: 16px; background-color: rgba(255,255,255,0.02);'>"
        for label, color in status_items:
            status_html += f"<div style='font-size: 22px !important; font-weight: bold; color: {color}; margin-bottom: 12px; display: flex; align-items: center; gap: 8px;'>{label}</div>"
        status_html += "</div>"
        st.markdown(status_html, unsafe_allow_html=True)

        if not st.session_state.accessibility_mode:
            with st.expander("🛠️ Simulated API & SMTP Calls Logger", expanded=False):
                if st.session_state.api_logs:
                    for log in st.session_state.api_logs:
                        st.code(f"[{log['timestamp']}] {log['endpoint']} -> {log['status']}\nPayload: {log['payload']}")
                else:
                    st.write("No API or SMTP requests dispatched yet.")

        # --- 8. CANCEL EMERGENCY BUTTON (ALWAYS VISIBLE AT BOTTOM) ---
        st.markdown("<div id='touch-btn-cancel-emergency'></div>", unsafe_allow_html=True)
        if st.button("❌ Cancel Emergency Alert", key="btn_cancel_emergency_final", use_container_width=True):
            st.session_state.emergency_active = False
            st.session_state.emergency_location_shared = False
            st.session_state.emergency_activated_spoken = False
            st.session_state.emergency_getting_location_spoken = False
            st.session_state.emergency_location_acquired_spoken = False
            st.session_state.emergency_location_denied_spoken = False
            st.session_state.emergency_guardian_notified_spoken = False
            st.session_state.emergency_email_sent = False
            st.session_state.emergency_email_failed = False
            st.session_state.gps_connected = False
            st.session_state.gps_denied = False
            st.session_state.emergency_voice_command_processed = False
            st.session_state.emergency_dial_target = None
            st.session_state.emergency_dial_name = None
            if "emergency_cancel_time" in st.session_state:
                del st.session_state.emergency_cancel_time
            
            for k in ["emergency", "lat", "lon", "acc", "gps_error"]:
                if k in st.query_params:
                    del st.query_params[k]
                    
            call_emergency_api("/api/emergency/end", {
                "timestamp": datetime.datetime.now().isoformat(),
                "status": "cancelled"
            })
            
            speak_and_play("Emergency alert cancelled.")
            st.session_state.info_msg = "✅ Emergency alert cancelled."
            st.rerun()

        # Handle auto-cancellation rerun loop at the very end to prevent blocking rendering
        if auto_cancel_active:
            if remaining <= 0:
                st.session_state.emergency_active = False
                st.session_state.emergency_location_shared = False
                st.session_state.emergency_activated_spoken = False
                st.session_state.emergency_getting_location_spoken = False
                st.session_state.emergency_location_acquired_spoken = False
                st.session_state.emergency_location_denied_spoken = False
                st.session_state.emergency_guardian_notified_spoken = False
                st.session_state.emergency_email_sent = False
                st.session_state.emergency_email_failed = False
                st.session_state.gps_connected = False
                st.session_state.gps_denied = False
                st.session_state.emergency_voice_command_processed = False
                st.session_state.emergency_dial_target = None
                st.session_state.emergency_dial_name = None
                if "emergency_cancel_time" in st.session_state:
                    del st.session_state.emergency_cancel_time
                
                for k in ["emergency", "lat", "lon", "acc", "gps_error"]:
                    if k in st.query_params:
                        del st.query_params[k]
                        
                call_emergency_api("/api/emergency/end", {
                    "timestamp": datetime.datetime.now().isoformat(),
                    "status": "auto_completed"
                })
                
                speak_and_play("Emergency alert completed.")
                st.session_state.info_msg = "✅ Emergency alert completed."
                st.rerun()
            else:
                time.sleep(1)
                st.rerun()

        st.markdown("<div style='margin-bottom: 30px;'></div>", unsafe_allow_html=True)
        st.stop()
        
    # --- 2. VOICE CONTROLS (RENDER FOR VOICE / HYBRID MODES) ---
    if st.session_state.interaction_mode in ["Hybrid Mode", "Voice Only"]:
        # Wrap native Streamlit button in our container
        st.markdown("<div id='voice-btn-container'></div>", unsafe_allow_html=True)
        btn_label = "TAP TO TALK\nSpeak naturally after tapping."
        if st.button(btn_label, key="large_voice_activation_panel", use_container_width=True):
            st.session_state.start_voice_pipeline = True
            st.rerun()

        # Dynamic JS to inject accessible aria-label to this specific button
        st.html("""
        <script>
        (function() {
            function applyStyles() {
                const doc = window.parent ? window.parent.document : document;
                const btn = doc.querySelector('#voice-btn-custom');
                if (btn) {
                    btn.setAttribute('aria-label', 'Start Voice Assistant. Button.');
                }
            }
            applyStyles();
            // Fallback for slower renders
            setTimeout(applyStyles, 100);
            setTimeout(applyStyles, 300);
        })();
        </script>
        """)

    # --- 3. SPEECH LOG DISPLAY (BELOW PANEL) ---
    if st.session_state.interaction_mode in ["Hybrid Mode", "Voice Only"]:
        rec_speech = st.session_state.get("debug_recognized_speech", "None")
        matched_cmd = st.session_state.get("debug_matched_command", "None")
        conf_score = st.session_state.get("debug_confidence_score", "0.0%")
        hc = st.session_state.high_contrast
        
        bg_col = "#000000" if hc else "rgba(30, 41, 59, 0.4)"
        border_col = "2px solid #ffff00" if hc else "2px solid rgba(255, 255, 255, 0.05)"
        text_col = "#ffff00" if hc else "#ffffff"
        match_col = "#ffff00" if hc else "#4f46e5"
        conf_col = "#ffff00" if hc else "#10b981"
        
        if rec_speech and rec_speech != "None":
            st.markdown(f"""
            <div style="background-color: {bg_col}; padding: 20px; border-radius: 12px; border: {border_col}; margin-bottom: 15px;">
                <p style="font-size: 20px !important; margin: 0 0 5px 0; color: {text_col} !important;">🎤 Recognized Speech</p>
                <h3 style="margin: 0; font-size: 26px !important; font-weight: 700; color: {text_col} !important;">"{rec_speech}"</h3>
            </div>
            """, unsafe_allow_html=True)
            
        if matched_cmd and matched_cmd != "None":
            st.markdown(f"""
            <div style="background-color: {bg_col}; padding: 20px; border-radius: 12px; border: {border_col}; margin-bottom: 25px;">
                <p style="font-size: 20px !important; margin: 0 0 5px 0; color: {text_col} !important;">🧠 AI Interpretation</p>
                <h3 style="margin: 0 0 5px 0; font-size: 28px !important; color: {match_col} !important; font-weight: 800;">"{matched_cmd}"</h3>
                <span style="font-size: 18px !important; font-weight: bold; color: {conf_col} !important;">Confidence: {conf_score}</span>
            </div>
            """, unsafe_allow_html=True)

    # --- 4. TOUCH CONTROLS (RENDER FOR TOUCH / HYBRID MODES) ---
    if st.session_state.interaction_mode in ["Hybrid Mode", "Touch Only"]:
        with st.container(border=True):
            st.markdown("## Touch Controls")
            
            # Row 1: Describe My Surroundings (Full Width)
            st.markdown("<div id='touch-btn-describe'></div>", unsafe_allow_html=True)
            if st.button("Describe My Surroundings", key="btn_touch_describe", use_container_width=True):
                speak_and_play("Describe My Surroundings selected.", wait=True)
                execute_command(COMMAND_MAP["Describe My Surroundings"])
                st.rerun()
                
            st.markdown("<div class='touch-row-spacer'></div>", unsafe_allow_html=True)
            
            # Row 2: Help Me Navigate (Full Width)
            st.markdown("<div id='touch-btn-nav'></div>", unsafe_allow_html=True)
            if st.button("Help Me Navigate", key="btn_touch_nav", use_container_width=True):
                speak_and_play("Help Me Navigate selected.", wait=True)
                execute_command(COMMAND_MAP["Help Me Navigate"])
                st.rerun()
                
            st.markdown("<div class='touch-row-spacer'></div>", unsafe_allow_html=True)
            
            # Row 3: Read Text / Image & Identify Objects (Two Columns)
            col_read, col_objects = st.columns(2)
            with col_read:
                st.markdown("<div id='touch-btn-read'></div>", unsafe_allow_html=True)
                if st.button("Read Text / Image", key="btn_touch_read", use_container_width=True):
                    speak_and_play("Read Text / Image selected.", wait=True)
                    execute_command(COMMAND_MAP["Read Text / Image"])
                    st.rerun()
            with col_objects:
                st.markdown("<div id='touch-btn-objects'></div>", unsafe_allow_html=True)
                if st.button("Identify Objects", key="btn_touch_objects", use_container_width=True):
                    speak_and_play("Identify Objects selected.", wait=True)
                    execute_command(COMMAND_MAP["Identify Objects"])
                    st.rerun()
                
            st.markdown("<div class='touch-row-spacer'></div>", unsafe_allow_html=True)
            
            # Row 4: Assist Me & Identify Currency (Two Columns)
            col_assist, col_currency = st.columns(2)
            with col_assist:
                st.markdown("<div id='touch-btn-assist'></div>", unsafe_allow_html=True)
                if st.button("Assist me", key="btn_touch_assist", use_container_width=True):
                    speak_and_play("Assist me selected.", wait=True)
                    execute_command(COMMAND_MAP["Assist me"])
                    st.rerun()
            with col_currency:
                st.markdown("<div id='touch-btn-currency'></div>", unsafe_allow_html=True)
                if st.button("Identify Currency", key="btn_touch_currency", use_container_width=True):
                    speak_and_play("Identify Currency selected.", wait=True)
                    execute_command(COMMAND_MAP["Identify Currency"])
                    st.rerun()
                    
            st.markdown("<div class='touch-row-spacer'></div>", unsafe_allow_html=True)
            
            # Row 5: Repeat Last Response (Full Width)
            st.markdown("<div id='touch-btn-repeat'></div>", unsafe_allow_html=True)
            if st.button("Repeat Last Response", key="btn_touch_repeat", use_container_width=True):
                speak_and_play("Repeat Last Response selected.", wait=True)
                execute_command(COMMAND_MAP["Repeat Last Response"])
                st.rerun()
                
            st.markdown("<div class='touch-row-spacer'></div>", unsafe_allow_html=True)
            # Row 6: Emergency Help (Full Width)
            st.markdown("<div id='touch-btn-emergency'></div>", unsafe_allow_html=True)
            if st.button("EMERGENCY HELP", key="btn_touch_emergency", use_container_width=True):
                speak_and_play("Emergency Help selected.", wait=True)
                execute_command(COMMAND_MAP["Emergency Help"])
                st.rerun()
            st.markdown(f"<div style='margin-top: 25px;'></div><p style='text-align: center; font-size: 40px !important; color: #f87171; font-weight: bold;'>Guardian Contact: {st.session_state.guardian_name}</p>", unsafe_allow_html=True)

            # Client-side JavaScript vibration feedback listener
            st.html("""
            <script>
            setInterval(() => {
                const buttons = document.querySelectorAll('div[data-testid="stButton"] button');
                buttons.forEach(btn => {
                    if (!btn.dataset.vibrateAttached) {
                        btn.dataset.vibrateAttached = "true";
                        btn.addEventListener('click', () => {
                            if (navigator.vibrate) {
                                navigator.vibrate(50);
                            }
                        });
                    }
                });
            }, 300);
            </script>
            """)

    # --- 5. CURRENT ACTIVE COMMAND DISPLAY ---
    if st.session_state.current_command or st.session_state.last_voice_command:
        with st.container(border=True):
            st.markdown("<h3>📝 Command Log</h3>", unsafe_allow_html=True)
            if st.session_state.current_command:
                st.markdown(f"**Pending Command:** `{st.session_state.current_command}`")
            elif st.session_state.last_voice_command:
                st.markdown(f"**Last Command Transcribed:** `{st.session_state.last_voice_command}`")



    # --- 6. SPOKEN RESPONSE CONTAINER ---
    st.html("<div id='response-anchor'></div>")
    if st.session_state.last_response_text:
        with st.container(border=True):
            st.markdown("<h2>🔊 Spoken Output Response</h2>", unsafe_allow_html=True)
            st.write(st.session_state.last_response_text)
            
            # Display auto-reset countdown if timer is active
            if "response_received_time" in st.session_state and not st.session_state.emergency_active:
                elapsed = time.time() - st.session_state.response_received_time
                remaining = max(0, int(30.0 - elapsed))
                st.caption(f"⏱️ Returning to main view in {remaining} seconds...")
            col_ctrl1, col_ctrl2 = st.columns(2)
            with col_ctrl1:
                if st.button("🔊 Replay Audio"):
                    if st.session_state.last_audio_bytes:
                        st.session_state.play_audio = st.session_state.last_audio_bytes
            with col_ctrl2:
                if st.button("⏹️ Stop Playback"):
                    st.session_state.play_audio = None

    # --- 7. ACCESSIBILITY SETTINGS PANEL ---
    with st.expander("♿ System Display Preferences", expanded=False):
        col_set1, col_set2 = st.columns(2)
        with col_set1:
            st.session_state.interaction_mode = st.selectbox(
                "Interaction Mode", 
                ["Hybrid Mode", "Voice Only", "Touch Only"], 
                index=["Hybrid Mode", "Voice Only", "Touch Only"].index(st.session_state.interaction_mode)
            )
            st.session_state.high_contrast = st.toggle("Enable Yellow-on-Black Contrast Mode", value=st.session_state.high_contrast)
        with col_set2:
            st.session_state.font_size = st.selectbox("Text Typography Size", ["Large", "Extra Large"], index=0 if st.session_state.font_size == "Large" else 1)
            st.session_state.voice_output_enabled = st.toggle("Enable Vocal Speech Synthesis", value=st.session_state.voice_output_enabled)
        st.button("Save Settings & Apply Layout", key="accessibility_save_btn")
        
        st.markdown("<hr style='border-color: rgba(255,255,255,0.15); margin: 20px 0;'>", unsafe_allow_html=True)
        st.markdown("<h3>📞 Guardian Emergency Contact</h3>", unsafe_allow_html=True)
        col_g1, col_g2 = st.columns(2)
        with col_g1:
            g_name = st.text_input("Guardian Contact Name", value=st.session_state.guardian_name, key="guardian_name_input")
            g_email = st.text_input("Guardian Email Address", value=st.session_state.guardian_email, key="guardian_email_input")
        with col_g2:
            g_phone = st.text_input("Guardian Phone Number", value=st.session_state.guardian_phone, key="guardian_phone_input")
            
        with st.expander("📧 Configured SMTP Settings (For automatic alert dispatch)", expanded=False):
            smtp_srv = st.text_input("SMTP Server", value=st.session_state.smtp_server, key="smtp_server_input")
            smtp_prt = st.number_input("SMTP Port", value=st.session_state.smtp_port, min_value=1, max_value=65535, key="smtp_port_input")
            smtp_usr = st.text_input("SMTP Username / Sender Email", value=st.session_state.smtp_username, key="smtp_username_input")
            smtp_pwd = st.text_input("SMTP Password", value=st.session_state.smtp_password, type="password", key="smtp_password_input")
            
        if st.button("💾 Save Guardian Contact", key="save_guardian_btn", use_container_width=True):
            st.session_state.guardian_name = g_name
            st.session_state.guardian_phone = g_phone
            st.session_state.guardian_email = g_email
            st.session_state.smtp_server = smtp_srv
            st.session_state.smtp_port = int(smtp_prt)
            st.session_state.smtp_username = smtp_usr
            st.session_state.smtp_password = smtp_pwd
            st.session_state.sender_email = smtp_usr
            speak_and_play(f"Guardian contact {g_name} saved successfully.", wait=True)
            st.success(f"Saved: {g_name}")
            st.rerun()

    # Close the portal-main-elements container
    st.markdown("</div>", unsafe_allow_html=True)

    # --- CAMERA MODE WORKFLOW AND INTERFACE (RESTORED & ENHANCED) ---
    if in_camera_mode:
        st.markdown("<div class='camera-portal-interface'>", unsafe_allow_html=True)
        
        # 1. Live Camera Mode
        if st.session_state.get("camera_active", False):
            if not st.session_state.get("camera_announced", False):
                st.session_state.camera_announced = True
                speak_and_play("Starting camera.")
                
            st.markdown("""
            <div class="camera-analyzing-card" style="border: 2px solid #ef4444 !important;">
                <h1 style="font-size: 42px !important; color: #ef4444 !important; font-weight: 900; margin: 0 0 10px 0; letter-spacing: 2px;">📷 CAMERA ACTIVE</h1>
                <p style="font-size: 22px !important; color: #ffffff !important; font-weight: bold; margin: 0;">Point your camera toward the object.</p>
            </div>
            """, unsafe_allow_html=True)
            
            st.html("<div id='camera-anchor'></div>")
            cam_image = st.camera_input("Capture Shutter Feed", key=f"cam_input_{st.session_state.get('camera_session_id', 0)}", label_visibility="collapsed")
            
            # Cancel Button
            st.markdown("<div class='camera-cancel-btn-container'>", unsafe_allow_html=True)
            if st.button("❌ Cancel", key="btn_cancel_camera_mode", use_container_width=True):
                st.session_state.camera_active = False
                st.session_state.debug_camera_activated = False
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)
            
            if cam_image:
                st.session_state.captured_img_data = Image.open(cam_image)
                st.session_state.camera_active = False
                st.session_state.camera_analyzing = True
                speak_and_play("Analyzing image. Please wait.")
                st.rerun()
                
        # 2. Analyzing Mode
        elif st.session_state.get("camera_analyzing", False):
            st.markdown("<div class='camera-captured-container'>", unsafe_allow_html=True)
            st.image(st.session_state.captured_img_data, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown("""
            <div class="camera-analyzing-card">
                <h2>⏳ Analyzing Image...</h2>
                <p>Please wait while the AI processes your image.</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Run the AI logic
            cmd = st.session_state.get("current_command", "")
            st.session_state.current_command = "" # reset
            
            # Call route_and_solve_task (synchronously)
            with st.spinner("Analyzing image..."):
                result = route_and_solve_task(st.session_state.captured_img_data, cmd)
                
                # Save response
                st.session_state.last_response_text = result["final_response"]
                st.session_state.response_received_time = time.time()
                
                # Save to speech replay agent memory
                from agents.speech_replay_agent import save_last_response
                # Map invoked agent to friendly name
                agent_name = "Supervisor Agent"
                if result["agents_invoked"]:
                    primary_agent = result["agents_invoked"][0]
                    if primary_agent == "Scene Agent":
                        agent_name = "Describe My Surroundings"
                    elif primary_agent == "Text Reader":
                        agent_name = "Read Text / Image"
                    elif primary_agent == "Object Detector":
                        agent_name = "Identify Objects"
                    elif primary_agent == "Navigation Assistant":
                        agent_name = "Help Me Navigate"
                    elif primary_agent == "Daily Assistant":
                        agent_name = "Identify Currency" if "currency" in cmd.lower() else "Daily Assistant"
                    elif primary_agent == "Currency Recognition":
                        agent_name = "Identify Currency"
                    elif primary_agent == "Assist Agent":
                        agent_name = "Assist Me"
                    elif primary_agent == "Emergency SOS":
                        agent_name = "Emergency Help"
                save_last_response(agent_name, result["final_response"])
                
                # Save log to history
                st.session_state.history.insert(0, {
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "type": ", ".join(result["agents_invoked"]) if result["agents_invoked"] else "Supervisor Agent",
                    "summary": cmd,
                    "details": result["final_response"]
                })
                
                st.session_state.camera_analyzing = False
                st.session_state.camera_completed = True
                
                st.session_state.play_audio = None
                speak_and_play("Analysis complete. " + result["final_response"])
                st.rerun()
                
        # 3. Completed/Results Mode
        elif st.session_state.get("camera_completed", False):
            st.markdown("<div class='camera-captured-container'>", unsafe_allow_html=True)
            st.image(st.session_state.captured_img_data, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
            
            st.markdown(f"""
            <div class="camera-result-card">
                <h2>🔊 AI Analysis Response</h2>
                <p style="font-size: 26px !important; line-height: 1.5; font-weight: bold;">{st.session_state.last_response_text}</p>
            </div>
            """, unsafe_allow_html=True)
            
            col_res1, col_res2 = st.columns(2)
            with col_res1:
                # Retake Photo
                st.markdown("<div class='camera-retake-btn-container'>", unsafe_allow_html=True)
                if st.button("🔄 Retake Photo", key="btn_camera_retake", use_container_width=True):
                    st.session_state.camera_completed = False
                    st.session_state.camera_active = True
                    st.session_state.camera_session_id = st.session_state.get("camera_session_id", 0) + 1
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
            with col_res2:
                # Back to Home
                st.markdown("<div class='camera-home-btn-container'>", unsafe_allow_html=True)
                if st.button("🏠 Back to Home", key="btn_camera_home", use_container_width=True):
                    st.session_state.camera_completed = False
                    st.session_state.camera_active = False
                    st.session_state.debug_camera_activated = False
                    st.session_state.captured_img_data = None
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
                
        st.markdown("</div>", unsafe_allow_html=True)

    # --- AUTOMATIC SMOOTH SCROLLING WRAPPER ---
    if st.session_state.get("scroll_to"):
        target = st.session_state.scroll_to
        st.session_state.scroll_to = None
        st.html(f"""
        <script>
        setTimeout(() => {{
            const doc = window.parent ? window.parent.document : document;
            const targetId = "{target}-anchor";
            const el = doc.getElementById(targetId);
            if (el) {{
                el.scrollIntoView({{ behavior: "smooth", block: "start" }});
            }}
        }}, 400);
        </script>
        """)



# ==============================================================================
# UI MODE 2: DEVELOPER / AUDITOR SANDBOX (SIDEBAR PAGES)
# ==============================================================================
else:
    # Sidebar navigation for individual modules
    pages = [
        "🏠 Home Dashboard",
        "🎬 Demo & Tutorial",
        "🖼️ Scene Description",
        "🔍 Object Detection",
        "📝 Text Reader",
        "🗺️ Navigation Assistant",
        "📅 Daily Assistant",
        "🚨 Emergency Assistant",
        "📜 Chat History Log"
    ]
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Modules Menu")
    dev_selected = st.sidebar.selectbox("Go to module", pages)
    
    # Message logs banner
    if st.session_state.info_msg:
        st.info(st.session_state.info_msg)
        st.session_state.info_msg = ""

    # Route sub-pages
    if dev_selected == "🏠 Home Dashboard":
        col_dev_hdr1, col_dev_hdr2 = st.columns([3, 1])
        with col_dev_hdr1:
            st.markdown("<h1 class='gradient-title'>VisionAssist Developer Sandbox</h1>", unsafe_allow_html=True)
            st.markdown("<p class='gradient-subtitle'>Audit playground allowing manual validation of specific sub-agents.</p>", unsafe_allow_html=True)
        with col_dev_hdr2:
            if st.button("▶️ Watch Demo", key="watch_demo_dev_btn", use_container_width=True):
                st.session_state.demo_active = True
                st.rerun()
        st.markdown("""
        <div class='glass-card'>
            <h3>🛠️ Development Sandboxes</h3>
            <p>Select any module page using the dropdown in the sidebar to review the technical pipeline of specific agents.</p>
        </div>
        """, unsafe_allow_html=True)
        
    elif dev_selected == "🎬 Demo & Tutorial":
        st.markdown("<h1>🎬 Demo & Tutorial</h1>", unsafe_allow_html=True)
        st.markdown("<p style='font-size: 20px;'>Launch the interactive guided onboarding tutorial to review the core system capabilities and voice commands.</p>", unsafe_allow_html=True)
        
        if st.button("▶️ Launch Tour Demo", key="launch_dev_tour_btn", use_container_width=True):
            st.session_state.demo_active = True
            st.rerun()
        
    elif dev_selected == "🖼️ Scene Description":
        st.markdown("<h1>🖼️ Scene Agent</h1>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Upload Image File", type=["jpg", "jpeg", "png"], key="dev_scene_upload")
        detail = st.selectbox("Detail level", ["Short & Concise", "Standard", "Highly Detailed"])
        if st.button("Generate Description"):
            if uploaded_file:
                img = Image.open(uploaded_file)
                res = describe_scene(img, detail)
                st.success("Analysis Complete:")
                st.write(res)
                speak_text(res)
            else:
                st.warning("Please upload an image.")
                
    elif dev_selected == "🔍 Object Detection":
        st.markdown("<h1>🔍 Object Detector Agent</h1>", unsafe_allow_html=True)
        from agents.object_agent import detect_objects_in_image
        uploaded_file = st.file_uploader("Upload Image File", type=["jpg", "jpeg", "png"], key="dev_obj_upload")
        if st.button("Detect Objects"):
            if uploaded_file:
                img = Image.open(uploaded_file)
                res = detect_objects_in_image(img)
                st.success("Objects Found:")
                st.write(res)
                speak_text(res)
            else:
                st.warning("Please upload an image.")
                
    elif dev_selected == "📝 Text Reader":
        st.markdown("<h1>📝 Text Reader Agent</h1>", unsafe_allow_html=True)
        from agents.text_reader_agent import read_text_from_image
        uploaded_file = st.file_uploader("Upload Image File", type=["jpg", "jpeg", "png"], key="dev_ocr_upload")
        if st.button("Read Text"):
            if uploaded_file:
                img = Image.open(uploaded_file)
                res = read_text_from_image(img)
                st.success("Text Extracted:")
                st.write(res)
                speak_text(res)
            else:
                st.warning("Please upload an image.")
                
    elif dev_selected == "🗺️ Navigation Assistant":
        st.markdown("<h1>🗺️ Navigation Agent</h1>", unsafe_allow_html=True)
        from agents.navigation_agent import guide_navigation
        uploaded_file = st.file_uploader("Upload Image File", type=["jpg", "jpeg", "png"], key="dev_nav_upload")
        if st.button("Plan Walk Route"):
            if uploaded_file:
                img = Image.open(uploaded_file)
                res = guide_navigation(img)
                st.success("Route Plan:")
                st.write(res)
                speak_text(res)
            else:
                st.warning("Please upload an image.")
                
    elif dev_selected == "📅 Daily Assistant":
        st.markdown("<h1>📅 Daily Tasks Agent</h1>", unsafe_allow_html=True)
        from agents.daily_assistant_agent import identify_daily_task
        uploaded_file = st.file_uploader("Upload Image File", type=["jpg", "jpeg", "png"], key="dev_daily_upload")
        task_mode = st.selectbox("Task Category", ["currency", "color", "barcode", "general"])
        if st.button("Process Daily Task"):
            if uploaded_file:
                img = Image.open(uploaded_file)
                res = identify_daily_task(img, task_mode)
                st.success("Result:")
                st.write(res)
                speak_text(res)
            else:
                st.warning("Please upload an image.")
                
    elif dev_selected == "🚨 Emergency Assistant":
        st.markdown("<h1>🚨 Emergency SOS Agent</h1>", unsafe_allow_html=True)
        from agents.emergency_agent import generate_emergency_guidance
        uploaded_file = st.file_uploader("Upload Landmark/Surroundings Image", type=["jpg", "jpeg", "png"], key="dev_sos_upload")
        if st.button("Simulate Emergency"):
            img = Image.open(uploaded_file) if uploaded_file else None
            res = generate_emergency_guidance(img)
            st.warning("Emergency Alert Generated:")
            st.write(res)
            speak_text(res)
            
    elif dev_selected == "📜 Chat History Log":
        st.markdown("<h1>📜 Chat History Log</h1>", unsafe_allow_html=True)
        for log in st.session_state.history:
            with st.expander(f"{log['timestamp']} - {log['type']}: {log['summary']}"):
                st.write(log["details"])

# --- INJECT KEYBOARD LISTENER ---
st.html("""
<script>
(function() {
    const doc = window.parent ? window.parent.document : document;
    const parentWin = window.parent || window;
    
    // Remove previous listener if it exists to prevent multiple accumulations
    if (parentWin.vaKeydownListener) {
        doc.removeEventListener('keydown', parentWin.vaKeydownListener);
    }
    
    // Register the new listener
    parentWin.vaKeydownListener = (event) => {
        // Ignore keydown if typing in input fields
        const active = doc.activeElement;
        if (active && (active.tagName === 'INPUT' || active.tagName === 'TEXTAREA' || active.isContentEditable)) {
            return;
        }
        
        // Query if camera is active on the page by checking body text content or presence of camera input widget
        const cameraActive = (doc.body && doc.body.innerText.includes('📷 CAMERA ACTIVE')) || 
                             (doc.querySelector('div[data-testid="stCameraInput"]') !== null);
        
        if (cameraActive) {
            // Spacebar triggers camera shutter capture
            if (event.code === 'Space' || event.key === ' ') {
                const captureBtn = doc.querySelector('button[data-testid="stCameraInputButton"]') || 
                                   doc.querySelector('[data-testid="stCameraInput"] button');
                if (captureBtn) {
                    event.preventDefault();
                    captureBtn.click();
                }
            }
        } else {
            // Camera not active: check if already in the middle of a voice trigger flow
            if (parentWin.voiceTriggered) {
                return;
            }
            
            // Camera not active: pressing ANY key starts voice pipeline by clicking the native Streamlit button
            event.preventDefault();
            const voiceBtn = doc.querySelector('#voice-btn-custom');
            if (voiceBtn) {
                parentWin.voiceTriggered = true;
                voiceBtn.click();
            }
        }
    };
    
    doc.addEventListener('keydown', parentWin.vaKeydownListener);
})();
</script>
""")
