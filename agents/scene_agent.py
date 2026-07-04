from PIL import Image
from utils.gemini_utils import generate_content_with_image

def describe_scene(image: Image.Image, detail_level: str = "Standard") -> str:
    """
    Scene Understanding Agent:
    Provides a visually impaired user with a complete understanding of their surroundings
    so they can safely understand and navigate their environment.
    """
    prompt = (
        "You are acting as the Scene Understanding Agent for a visually impaired user.\n\n"
        "IMPORTANT RULES:\n"
        "- Do NOT read text or focus on OCR.\n"
        "- Do NOT identify currency.\n"
        "- Do NOT explain documents.\n"
        "- Do NOT focus on only one object.\n"
        "- Your sole purpose is to help the user understand and safely move within their surroundings.\n\n"
        
        "Analyze the image and generate a structured response containing the exact sections below. "
        "Do NOT include any other introductory or concluding conversational text. Use the exact formatting and emojis:\n\n"
        
        "🏠 Overall Scene\n"
        "[Identify the environment, e.g., living room, kitchen, bedroom, road, market, hallway, park, bus stop, bathroom, etc.]\n\n"
        
        "📦 Objects Around You\n"
        "[List the important visible objects as bullet points using '•'. Ignore tiny unimportant objects unless they create danger. Example:\n"
        "• Sofa\n"
        "• Coffee table]\n\n"
        
        "📍 Relative Position\n"
        "[For every important object listed, describe its relative position from the user, e.g., in front of you, on your left, on your right, center, etc.]\n\n"
        
        "📏 Approximate Distance\n"
        "[Estimate the approximate distance of key objects from the user, e.g., about 50 cm, about 1 meter, about 2 meters, far away, very close.]\n\n"
        
        "🚧 Obstacles\n"
        "[Identify anything blocking movement, or state 'No immediate obstacles detected.' if the path is clear.]\n\n"
        
        "💡 Lighting Conditions\n"
        "[Describe lighting conditions, e.g., well lit, dim lighting, dark, bright sunlight, backlit, low visibility.]\n\n"
        
        "🚶 Safe Walking Path\n"
        "[Suggest the safest walking direction for the user, e.g., Clear path on your left, turn slightly right, avoid walking straight.]\n\n"
        
        "⚠ Hazards\n"
        "[Identify visible hazards like wet floor, stairs, open drawer, sharp objects, wires, or state 'No major hazards detected.']\n\n"
        
        "👤 Nearby People\n"
        "[Detect nearby people. Do NOT identify who they are or guess their identity. Only say things like: 'One person nearby', 'Two people standing on your right', 'Someone walking toward you', or 'No people nearby.']\n\n"
        
        "✅ Immediate Recommendation\n"
        "[Provide one short actionable recommendation, e.g., Walk slightly left, stop and avoid the chair ahead.]\n\n"
        
        "====================================================\n"
        "VOICE RESPONSE\n"
        "====================================================\n"
        "[Generate a natural, spoken description of the scene. Prioritize safety: start with hazards first, then the safe path, then the immediate recommendation, and finally describe the remaining scene context naturally.]"
    )
    return generate_content_with_image(image, prompt)
