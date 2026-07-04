import string
from rapidfuzz import process, fuzz
import streamlit as st
from utils.gemini_utils import generate_text_content

# Mapping of standard commands to internal intent keys
INTENT_CANONICAL_MAP = {
    "describe_scene": "Describe my surroundings",
    "read_text": "Read this image",
    "identify_objects": "Identify objects",
    "identify_currency": "Identify currency",
    "navigation": "Help me navigate",
    "repeat_response": "Repeat response",
    "emergency": "Emergency help",
    "assist": "Assist me"
}

def normalize_command(command: str) -> str:
    """
    Normalizes command string by lowering, removing punctuation, and stripping extra whitespace.
    """
    if not command:
        return ""
    command = command.lower()
    # Remove punctuation
    translator = str.maketrans('', '', string.punctuation)
    command = command.translate(translator)
    # Remove extra spaces
    command = " ".join(command.split())
    return command

def expand_asr_synonyms(command: str) -> str:
    """
    Pre-correct common ASR misrecognitions before fuzzy matching.
    Handles Indian English accent patterns and browser STT quirks.
    """
    c = command.lower().strip()
    # "drive/tribe/scribe my surroundings" → describe surroundings intent
    for w in ["drive", "tribe", "tribe", "script", "described", "discribe", "prescribe"]:
        if w in c and ("surround" in c or "around" in c or "surrounding" in c):
            return "describe my surroundings"
    # "drive surroundings" without "my"
    if any(w in c for w in ["drive", "tribe"]) and "surround" in c:
        return "describe my surroundings"
    # "read this/the image/picture/photo"
    if any(w in c for w in ["reed", "real", "rid"]) and any(w in c for w in ["image", "photo", "picture", "this"]):
        return "read this image"
    # "identify/identify" → already fine
    # "help navigate" without "me"
    if "navigate" in c:
        return "help me navigate"
    # "emergency" / "help me" → emergency
    if "emergency" in c or "sos" in c or ("help" in c and "navigate" not in c and "surround" not in c):
        return "emergency help"
    return command   # no synonym found, return unchanged


def fuzzy_match_command(command: str, custom_pronunciations: dict = None) -> tuple:
    """
    Uses RapidFuzz to find the closest match.
    Checks against custom trained pronunciations first, then canonical mappings.
    Returns: (intent, score, best_matched_string) or (None, 0.0, "")
    """
    # Pre-correct common ASR errors
    command = expand_asr_synonyms(command)
    
    norm_cmd = normalize_command(command)
    if not norm_cmd:
        return None, 0.0, ""

    choices = {}
    
    # 1. Add custom pronunciations if available
    if custom_pronunciations:
        for pron, intent in custom_pronunciations.items():
            choices[normalize_command(pron)] = intent
            
    # 2. Add canonical descriptions
    for intent, canon in INTENT_CANONICAL_MAP.items():
        choices[normalize_command(canon)] = intent

    # Use rapidfuzz process to extract the best match
    match_list = list(choices.keys())
    best_match = process.extractOne(norm_cmd, match_list, scorer=fuzz.WRatio)
    
    if best_match:
        best_string, score, idx = best_match
        matched_intent = choices[best_string]
        return matched_intent, score, best_string
        
    return None, 0.0, ""

def classify_intent_with_llm(command: str) -> str:
    """
    Fallback classifier using Gemini when fuzzy matching confidence is low.
    """
    prompt = f"""
    You are an intent classifier for VisionAssist AI, an assistive visual application designed for the visually impaired.
    Determine which of these intents best matches the user's spoken command:
    - describe_scene (for describing surroundings, rooms, layout, what is around)
    - read_text (for reading signs, labels, menus, medicine, documents)
    - identify_objects (for detecting items, obstacles, chair, tables, bottles)
    - identify_currency (for identifying currency notes, money, bill)
    - navigation (for guiding paths, walking, sidewalk obstacle avoidance)
    - repeat_response (for repeating text, saying it again)
    - emergency (for SOS, help, danger, safety alerts)
    - assist (for task assistance, connecting things, electrical, step-by-step guidance, putting things together)

    User spoken command: "{command}"

    Return ONLY the best matching intent name from the list above. Do not output any other text or explanation. If no intent is matched, return "unrecognized".
    """
    try:
        response = generate_text_content(prompt)
        cleaned = response.strip().lower()
        
        # Extract intent key from response
        valid_intents = ["describe_scene", "read_text", "identify_objects", "identify_currency", "navigation", "repeat_response", "emergency", "assist"]
        for intent in valid_intents:
            if intent in cleaned:
                return intent
        return "unrecognized"
    except Exception:
        return "unrecognized"

def detect_intent(command: str, custom_pronunciations: dict = None) -> dict:
    """
    Unified intent detector using fuzzy matching and LLM fallback.
    Returns a dict with a guaranteed valid command intent out of the 7 supported actions.
    """
    # 1. Fuzzy matching (55% threshold)
    intent, score, matched_str = fuzzy_match_command(command, custom_pronunciations)
    if intent and score >= 55.0:
        return {
            "intent": intent,
            "confidence": score,
            "method": "fuzzy",
            "raw_command": command
        }
        
    # 2. LLM fallback
    llm_intent = classify_intent_with_llm(command)
    if llm_intent and llm_intent != "unrecognized":
        return {
            "intent": llm_intent,
            "confidence": 75.0,  # default fallback confidence
            "method": "llm",
            "raw_command": command
        }
        
    # 3. Last fallback: return best fuzzy match if present, otherwise default to describe_scene
    final_intent = intent if intent else "describe_scene"
    return {
        "intent": final_intent,
        "confidence": score if intent else 30.0,
        "method": "fallback_match",
        "raw_command": command
    }

def get_top_matches(command: str, custom_pronunciations: dict = None, limit: int = 3) -> list:
    norm_cmd = normalize_command(command)
    if not norm_cmd:
        return []
        
    choices = {}
    if custom_pronunciations:
        for pron, intent in custom_pronunciations.items():
            choices[normalize_command(pron)] = intent
    for intent, canon in INTENT_CANONICAL_MAP.items():
        choices[normalize_command(canon)] = intent

    match_list = list(choices.keys())
    best_matches = process.extract(norm_cmd, match_list, scorer=fuzz.WRatio, limit=limit)
    
    results = []
    seen_intents = set()
    for best_string, score, idx in best_matches:
        intent = choices[best_string]
        if intent not in seen_intents:
            seen_intents.add(intent)
            results.append({
                "intent": intent,
                "score": score,
                "display_name": INTENT_CANONICAL_MAP[intent]
            })
    return results
