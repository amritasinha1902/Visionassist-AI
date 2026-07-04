from PIL import Image
from utils.gemini_utils import generate_content_with_image

def identify_daily_task(image: Image.Image, task_type: str = "general") -> str:
    """
    Assists in day-to-day visual checks such as reading currency bills, matching
    clothing colors, or identifying package barcodes.
    """
    if task_type == "currency":
        prompt = (
            "Look at the banknote in this image. Identify its denomination and currency (e.g., $10 US Dollars, 20 Euros). "
            "State your confidence and whether the bill is fully visible."
        )
    elif task_type == "color":
        prompt = (
            "Identify the primary color of the clothing, fabric, or item in the center. "
            "Provide a simple color description (e.g., 'dark green', 'navy blue') and list "
            "2 or 3 matching colors that pair well with it for coordinating outfits."
        )
    elif task_type == "barcode":
        prompt = (
            "Scan this product packaging or label for barcodes, product brand names, and details. "
            "State the product name, size/weight, and check if any expiration date is visible."
        )
    else:
        prompt = (
            "Inspect the item in this image. Explain what it is, its purpose, and any obvious instructions or warnings "
            "printed on it (like a medicine bottle or food package)."
        )
        
    return generate_content_with_image(image, prompt)
