from PIL import Image
from utils.gemini_utils import generate_content_with_image

def generate_emergency_guidance(image: Image.Image = None) -> str:
    """
    Provides safety instructions and location description to aid in emergencies.
    Includes a mandatory warning that the app does not replace emergency services.
    """
    warning = (
        "IMPORTANT NOTICE: This application does not replace professional emergency services. "
        "If you are in immediate danger, please dial local emergency services (like 911 or 112) immediately.\n\n"
    )
    
    instructions = (
        "EMERGENCY STEPS:\n"
        "1. Find a secure place and stand still or sit down to prevent falls.\n"
        "2. An alert with your location coordinates has been generated for your guardians.\n"
        "3. Ensure your phone speaker is volume-up so you can receive callback guidance.\n"
    )
    
    if image is not None:
        try:
            prompt = (
                "Quickly analyze this scene for visual landmarks, indoor features, or distinct signs "
                "to help emergency contacts locate the user. Describe the location in 2 brief sentences."
            )
            location_details = generate_content_with_image(image, prompt)
            instructions += f"\nSURROUNDINGS IDENTIFIED:\n{location_details}\n"
        except Exception as e:
            pass
            
    return warning + instructions
