from PIL import Image
from utils.gemini_utils import generate_content_with_image

def recognize_currency(image: Image.Image, query: str = "") -> str:
    """
    Currency Recognition Agent:
    Recognizes visible currency notes and coins, counts the total amount,
    identifies denominations, and provides useful authenticity guidance and tips.
    It does not identify general objects or describe surroundings.
    """
    # Check if user asked specifically about authenticity (e.g. fake, genuine)
    q_lower = query.lower()
    authenticity_requested = any(w in q_lower for w in ["fake", "genuine", "real", "counterfeit", "authentic", "original"])

    prompt = (
        "You are acting as the Currency Recognition Agent for a visually impaired user.\n\n"
        "IMPORTANT RULES:\n"
        "- Do NOT describe the surroundings, background, or room details.\n"
        "- Do NOT read books or documents.\n"
        "- Do NOT perform general scene understanding.\n"
        "- Do NOT identify general household objects.\n"
        "- Do NOT provide navigation instructions.\n"
        "- Your sole responsibility is recognizing, counting, and summarizing visible currency (notes and coins).\n"
        "- Avoid unsupported claims about counterfeit detection. Never claim with certainty that a note is genuine or counterfeit from a single image.\n\n"
        
        "Analyze the captured image and generate a structured response containing the exact sections below. "
        "Do NOT include any other introductory or concluding conversational text. Use the exact formatting and emojis:\n\n"
        
        "💵 Currency Detected\n"
        "[Identify every visible note and coin, e.g. ₹500 Note, ₹100 Note, ₹10 Note, ₹5 Coin, ₹2 Coin. If none, state 'No currency detected.']\n\n"
        
        "🔢 Count\n"
        "[Display the quantity of each denomination, e.g. ₹500 × 1, ₹100 × 3. If none, state 'None']\n\n"
        
        "💰 Total Amount\n"
        "[Calculate and print the total value, e.g., Total Amount\n"
        "₹800. If none, state '₹0']\n\n"
        
        "📋 Denomination Summary\n"
        "Highest denomination:\n"
        "[value]\n\n"
        "Smallest denomination:\n"
        "[value]\n\n"
        "Total notes:\n"
        "[count]\n\n"
        "Total coins:\n"
        "[count]\n\n"
        
        "⚠ Uncertainty Detection\n"
        "[If a note is folded, blurry, partially hidden, or unclear, do NOT guess. Instead, output EXACTLY:\n"
        "\"I cannot confidently identify one or more notes because they are partially visible or unclear.\"\n"
        "Then recommend: \"Please flatten the notes or capture another image.\"\n"
        "Otherwise, state: 'All notes are clearly visible.']\n\n"
        
        "🛡 Authenticity Guidance\n"
        "A single photograph cannot reliably verify whether a currency note is genuine.\n"
        "[If visible, list any suspicious observations such as: Missing security thread, Blurry printing, Missing watermark area, Damaged note, Unclear serial number.]\n"
        "Please verify the watermark, security thread, latent image, colour-shifting ink, microprinting and other RBI security features, or use an official counterfeit detection method.\n\n"
        
        "💡 Helpful Advice\n"
        "[Provide one useful tip, e.g. Keep notes flat for easier identification, Separate denominations into different sections of your wallet, Arrange notes in consistent order.]\n\n"
        
        "====================================================\n"
        "VOICE RESPONSE\n"
        "====================================================\n"
        "[Generate a natural, spoken description of the currency detection. Prioritize information in this exact order:\n"
        "1. Total amount first\n"
        "2. Denominations detected\n"
        "3. Uncertainty (if any)\n"
        f"4. Authenticity guidance (Include this ONLY if authenticity was requested by the user. User authenticity request status: {authenticity_requested})\n"
        "5. Helpful advice\n"
        "Speak clearly and naturally.]"
    )
    return generate_content_with_image(image, prompt)
