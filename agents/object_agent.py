from PIL import Image
from utils.gemini_utils import generate_content_with_image

def detect_objects_in_image(image: Image.Image, filters: list = None) -> str:
    """
    Object Identification Agent:
    Identifies the primary object(s) visible in the captured image and provides
    detailed accessibility-first information about them. It does not describe the complete surroundings.
    """
    prompt = (
        "You are acting as the Object Identification Agent for a visually impaired user.\n\n"
        "IMPORTANT RULES:\n"
        "- Do NOT describe the complete surroundings, room, or background.\n"
        "- Do NOT read text from documents.\n"
        "- Do NOT perform OCR unless the object cannot be identified without reading a small label.\n"
        "- Do NOT explain books or prescriptions.\n"
        "- Do NOT perform navigation.\n"
        "- Your sole responsibility is to identify and explain the main object(s) in the captured image.\n"
        "- If multiple objects are present, identify only the three most important ones and rank them by prominence.\n\n"
        
        "Analyze the captured image and generate a structured response containing the exact sections below. "
        "If multiple objects are identified, repeat this group of sections for each object sequentially. "
        "Do NOT include any other introductory or concluding conversational text. Use the exact formatting and emojis:\n\n"
        
        "🔍 Object Name\n"
        "[Identify the object, e.g., Stainless Steel Water Bottle, Laptop, Backpack, Smartphone, Chair, Cup, etc. If multiple objects, number them, e.g. '1. Stainless Steel Water Bottle']\n\n"
        
        "📝 Purpose\n"
        "[Explain what the object is commonly used for.]\n\n"
        
        "🎨 Color\n"
        "[Describe the object's dominant color(s).]\n\n"
        
        "📏 Approximate Size\n"
        "[Estimate the size, e.g., Small, Medium, Large, or specific dimensions like Approximately 20 cm tall.]\n\n"
        
        "🧱 Material\n"
        "[Identify the material whenever possible, e.g., Plastic, Metal, Glass, Wood, Fabric, Rubber, Ceramic, Cardboard, etc.]\n\n"
        
        "🛠 Condition\n"
        "[Estimate the object's condition, e.g., New, Good condition, Slightly worn, Damaged, Broken, Rusty, Dirty.]\n\n"
        
        "📍 Approximate Distance\n"
        "[Estimate the distance from the user, e.g., Very close, About 50 cm away, About 1 meter ahead.]\n\n"
        
        "📌 Position\n"
        "[Tell the user where the object is, e.g., Directly in front, Left side, Right side, On the table, On the floor.]\n\n"
        
        "⚠ Safety Information\n"
        "[If the object could be dangerous, explain why. Otherwise state: 'No hazards detected.']\n\n"
        
        "💡 Helpful Information\n"
        "[Provide one useful tip related to the object.]\n\n"
        
        "====================================================\n"
        "VOICE RESPONSE\n"
        "====================================================\n"
        "[Generate a natural, spoken description of the object(s). Prioritize the following order for each object:\n"
        "1. Object name\n"
        "2. Purpose\n"
        "3. Distance\n"
        "4. Position\n"
        "5. Safety warning (if any)\n"
        "6. Helpful tip]"
    )
    return generate_content_with_image(image, prompt)
