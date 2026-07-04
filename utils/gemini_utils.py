from google import genai
import os
from PIL import Image
import time

def get_gemini_client():
    """
    Initializes and returns the Google GenAI Client using GEMINI_API_KEY from environment.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set. Please configure it to run AI tasks.")
    return genai.Client(api_key=api_key)

def generate_content_with_image(image: Image.Image, prompt: str, model_name: str = "gemini-2.0-flash") -> str:
    """
    Sends an image and a text prompt to Gemini and returns the textual response.
    Includes time-based retry backoff and automatic model fallback (gemini-2.0-flash -> gemini-2.0-flash-lite -> gemini-1.5-flash)
    to handle temporary 503 spikes or capacity limits.
    """
    client = get_gemini_client()
    
    # Optimize image for ultra-fast API upload by resizing and compressing
    if image:
        try:
            # We copy the image so we don't mutate the original
            img_optimized = image.copy()
            # Limit maximum dimension to 1024px while keeping aspect ratio
            img_optimized.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            
            # Convert to RGB if in RGBA or P mode (JPEG format requires RGB)
            if img_optimized.mode in ("RGBA", "P"):
                img_optimized = img_optimized.convert("RGB")
                
            image = img_optimized
        except Exception as img_err:
            print(f"[DEBUG] Image optimization failed: {img_err}")
            
    # Cascade fallback path
    models_to_try = [model_name, "gemini-2.0-flash-lite", "gemini-1.5-flash", "gemini-flash-latest"]
    models_to_try = list(dict.fromkeys(models_to_try)) # maintain order, remove duplicates
    
    last_error = None
    for model in models_to_try:
        # Retry up to 3 times per model for transient errors
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=[image, prompt]
                )
                # Successful call
                return response.text
            except Exception as e:
                last_error = str(e)
                # Check for rate-limiting, temporary overload, or 503 issues
                if any(err in last_error.lower() for err in ["503", "429", "unavailable", "exhausted"]):
                    # Wait and retry with backoff
                    sleep_time = 1.5 * (attempt + 1)
                    time.sleep(sleep_time)
                    continue
                else:
                    # Fail fast to next model for other exceptions
                    break
                    
    return f"Error communicating with Gemini API: {last_error}"

def generate_text_content(prompt: str, model_name: str = "gemini-2.0-flash") -> str:
    """
    Sends a text prompt to Gemini and returns the textual response.
    Includes time-based retry backoff and automatic model fallback.
    """
    client = get_gemini_client()
    models_to_try = [model_name, "gemini-2.0-flash-lite", "gemini-1.5-flash", "gemini-flash-latest"]
    models_to_try = list(dict.fromkeys(models_to_try))
    
    last_error = None
    for model in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )
                return response.text
            except Exception as e:
                last_error = str(e)
                if any(err in last_error.lower() for err in ["503", "429", "unavailable", "exhausted"]):
                    sleep_time = 1.5 * (attempt + 1)
                    time.sleep(sleep_time)
                    continue
                else:
                    break
    return f"Error: {last_error}"

