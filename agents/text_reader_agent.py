from PIL import Image
from utils.gemini_utils import generate_content_with_image

def read_text_from_image(image: Image.Image, query: str = "") -> str:
    """
    OCR + Reading Agent:
    Reads printed or handwritten text from an image and explains it in a simple,
    easy-to-understand way for visually impaired users.
    """
    # If the user has a specific query, answer it based on the text.
    # Otherwise, generate the standard structured OCR response.
    is_generic_command = not query or query.strip().lower() in [
        "none", "read this image", "read text / image", "read_text", "read text"
    ]
    
    if not is_generic_command:
        prompt = (
            f"You are the OCR + Reading Agent. Analyze the image to read all printed or handwritten text, "
            f"and answer this user question directly using that text: '{query}'.\n"
            "If the image is blurry, low quality, or unreadable, clearly tell the user:\n"
            "\"I cannot clearly read this image. Please move the camera closer or improve the lighting.\""
        )
        return generate_content_with_image(image, prompt)

    prompt = (
        "You are acting as the OCR + Reading Agent for a visually impaired user. "
        "Your only responsibility is to read printed or handwritten text from the image "
        "and explain it simply. Do NOT focus on describing the surroundings or identifying general objects.\n\n"
        
        "Follow these steps:\n"
        "1. Extract all visible text using OCR. Be accurate and preserve formatting.\n"
        "2. If the image is blurry, low quality, or unreadable, return EXACTLY this message and nothing else:\n"
        "\"I cannot clearly read this image. Please move the camera closer or improve the lighting.\"\n"
        "Do NOT include any headers, sections, or other text if it is unreadable.\n"
        "3. Otherwise, generate a structured response containing the exact sections below. "
        "Do NOT include any other introductory or concluding conversational text. Use the exact formatting and emojis:\n\n"
        
        "📄 Document Type\n"
        "[Identify what kind of document it is, e.g., Book Page, Medicine Label, Prescription, Restaurant Menu, Bill, Receipt, Notice, Street Sign, Product Label, Letter, Handwritten Note, Unknown Document, etc.]\n\n"
        
        "📝 Extracted Text\n"
        "[Transcribe ALL visible text exactly as written. Do NOT summarize in this section. Maintain formatting where possible.]\n\n"
        
        "📖 Simple Explanation\n"
        "[Explain the text in simple, easy-to-understand language.]\n\n"
        
        "📌 Important Information\n"
        "[Extract the most useful information. For example:\n"
        "- For medicines: medicine name, dosage, expiry, warnings, storage.\n"
        "- For prescriptions: medicine names, dosage schedule, doctor's instructions.\n"
        "- For restaurant menus: categories, dish names, prices.\n"
        "- For bills/receipts: total amount, tax, date, merchant name.\n"
        "- For books: main topic, important points.\n"
        "- For signs: main instructions, warnings, directions.]\n\n"
        
        "⚠ Warnings\n"
        "[List warnings prominently, or state 'No warnings detected.']\n\n"
        
        "📚 Summary\n"
        "[Provide a concise 3-5 sentence summary of the document/text.]\n\n"
        
        "====================================================\n"
        "VOICE RESPONSE\n"
        "====================================================\n"
        "[Read the extracted text naturally and explain it in simple language. Prioritize: 1. Warnings first, 2. Important information, 3. Summary.]"
    )
    return generate_content_with_image(image, prompt)
