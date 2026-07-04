from gtts import gTTS
import io

def text_to_speech_bytes(text: str, lang: str = "en") -> bytes:
    """
    Converts text to speech using Google Text-to-Speech (gTTS)
    and returns the raw MP3 audio bytes.
    """
    if not text.strip():
        return b""
        
    try:
        tts = gTTS(text=text, lang=lang)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception as e:
        # Fallback or log error
        print(f"Error generating text-to-speech: {str(e)}")
        return b""
