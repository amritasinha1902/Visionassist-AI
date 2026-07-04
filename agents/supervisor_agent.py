import os
from PIL import Image
from google import genai
from utils.gemini_utils import get_gemini_client, generate_content_with_image, generate_text_content

# Import sub-agents
from agents.text_reader_agent import read_text_from_image
from agents.object_agent import detect_objects_in_image
from agents.navigation_agent import guide_navigation
from agents.emergency_agent import generate_emergency_guidance
from agents.daily_assistant_agent import identify_daily_task
from agents.scene_agent import describe_scene
from agents.assist_agent import run_assist_agent
from agents.currency_agent import recognize_currency


def route_and_solve_task(image: Image.Image, command: str = "") -> dict:
    """
    Supervisor Agent:
    1. Analyzes the image and user command to determine which sub-agent(s) should handle it.
    2. Runs the selected sub-agent(s) on the image.
    3. Combines the sub-agent responses into a single cohesive, spoken-first summary.
    """
    client = get_gemini_client()
    
    # Clean command
    command_clean = command.strip() if command else "None"
    cmd_lower = command_clean.lower()
    
    selected_agents_str = ""
    bypass_reasoning = ""
    
    # 1. Determine which agents to invoke
    if "describe_surroundings" in cmd_lower or "describe my surroundings" in cmd_lower:
        selected_agents_str = "scene agent"
        bypass_reasoning = "Touch/Voice bypass: Scene Agent forced"
    elif "read_text" in cmd_lower or "read this image" in cmd_lower:
        selected_agents_str = "text reader"
        bypass_reasoning = "Touch/Voice bypass: Text Reader forced"
    elif "navigation" in cmd_lower or "help me navigate" in cmd_lower:
        selected_agents_str = "navigation"
        bypass_reasoning = "Touch/Voice bypass: Navigation forced"
    elif "identify_objects" in cmd_lower or "identify objects" in cmd_lower:
        selected_agents_str = "object detector"
        bypass_reasoning = "Touch/Voice bypass: Object Detector forced"
    elif "assist" in cmd_lower:
        selected_agents_str = "assist agent"
        bypass_reasoning = "Touch/Voice bypass: Assist Agent forced"
    elif "identify_currency" in cmd_lower or "identify currency" in cmd_lower:
        selected_agents_str = "currency agent"
        bypass_reasoning = "Touch/Voice bypass: Currency Agent forced"
    else:
        classification_prompt = (
            "You are the Supervisor Agent for VisionAssist AI, an assistive tech app. "
            "Your task is to analyze the user's voice command and the image provided to select "
            "the best sub-agents to process this request. "
            "\nUser Command: " + command_clean +
            "\n\nAvailable Sub-agents:"
            "\n- 'Text Reader' (for reading documents, OCR, warning labels, package ingredients)"
            "\n- 'Object Detector' (for identifying specific items, counting, spatial layout, distances)"
            "\n- 'Scene Agent' (for general visual layout, room descriptions, scenery)"
            "\n- 'Navigation' (for detecting stairs, walking pathways, obstacle warnings, orientation)"
            "\n- 'Daily Assistant' (for colors, currency bill verification, barcode scanner)"
            "\n- 'Emergency' (for SOS requests, safety guidance, distress)"
            "\n- 'Assist Agent' (for step-by-step task guidance, combining objects together, tool instructions, wire/appliance safety)"
            "\n\nRules for automatic selection if user command is vague/empty:"
            "\n* If the image contains large text blocks, signs, or document pages → select 'Text Reader'."
            "\n* If the image contains walking hazards, hallways, sidewalks, or stairs → select 'Navigation'."
            "\n* If the image contains a medicine bottle/prescription → select both 'Text Reader' and 'Object Detector'."
            "\n* If it is a banknote or barcode or clothing item → select 'Daily Assistant'."
            "\n* If it's a general indoor/outdoor environment layout → select 'Scene Agent'."
            "\n\nYou MUST respond in this exact format:"
            "\n[AGENTS]: <comma-separated list of selected sub-agents>"
            "\n[REASONING]: <brief explanation>"
        )
        
        try:
            classification_result = generate_content_with_image(
                image,
                classification_prompt
            ) if image else generate_text_content(classification_prompt)
            
            # Parse output
            for line in classification_result.split("\n"):
                if line.startswith("[AGENTS]:"):
                    selected_agents_str = line.replace("[AGENTS]:", "").strip().lower()
                    break
        except Exception as e:
            # Fallback to general scene description if classifier fails
            selected_agents_str = "scene agent"
            classification_result = f"Error in classification: {str(e)}"
            
        if not selected_agents_str:
            selected_agents_str = "scene agent"
        
    # 2. Run selected agents
    sub_agent_responses = {}
    
    # Map matching names
    if "text reader" in selected_agents_str and image:
        sub_agent_responses["Text Reader"] = read_text_from_image(image, query=command_clean if command_clean != "None" else "")
    if "object detector" in selected_agents_str and image:
        sub_agent_responses["Object Detector"] = detect_objects_in_image(image)
    if "assist agent" in selected_agents_str and image:
        sub_agent_responses["Assist Agent"] = run_assist_agent(image)
    if "scene agent" in selected_agents_str and image:
        sub_agent_responses["Scene Agent"] = describe_scene(image)
    if "navigation" in selected_agents_str and image:
        sub_agent_responses["Navigation Assistant"] = guide_navigation(image)
    if "currency agent" in selected_agents_str and image:
        sub_agent_responses["Currency Recognition"] = recognize_currency(image, query=command_clean if command_clean != "None" else "")
    if "daily assistant" in selected_agents_str and image:
        # Check sub-types in command
        task_type = "general"
        if "color" in command_clean.lower() or "wear" in command_clean.lower() or "match" in command_clean.lower():
            task_type = "color"
        elif "barcode" in command_clean.lower() or "upc" in command_clean.lower() or "product" in command_clean.lower():
            task_type = "barcode"
        
        if "dollar" in command_clean.lower() or "currency" in command_clean.lower() or "note" in command_clean.lower() or "bill" in command_clean.lower() or "money" in command_clean.lower():
            sub_agent_responses["Currency Recognition"] = recognize_currency(image, query=command_clean if command_clean != "None" else "")
        else:
            sub_agent_responses["Daily Assistant"] = identify_daily_task(image, task_type)
    if "emergency" in selected_agents_str or "help" in command_clean.lower() or "sos" in command_clean.lower():
        sub_agent_responses["Emergency SOS"] = generate_emergency_guidance(image)
        
    # If no image and it's a general text request, or no agents matched
    if not sub_agent_responses:
        if "help" in command_clean.lower() or "sos" in command_clean.lower():
            sub_agent_responses["Emergency SOS"] = generate_emergency_guidance(image)
        else:
            sub_agent_responses["General Assistant"] = "No image was uploaded to analyze. Please upload or capture an image for visual assistance, or ask an emergency SOS question."
            
    # 3. Combine responses into a single voice-friendly explanation
    if len(sub_agent_responses) == 1:
        # Bypassing synthesis API call since only one specialized agent was run!
        # This saves 1.5 - 2.5 seconds of API request roundtrip time!
        final_answer = list(sub_agent_responses.values())[0]
    else:
        synthesis_prompt = (
            "You are VisionAssist AI, a helpful, conversational, and direct voice assistant for a visually impaired user. "
            "Synthesize the following observations from specialized agents into a single, cohesive, accessibility-first spoken response. "
            "\n\nRules:"
            "\n- Start immediately with any critical hazards, obstacles, or safety warnings (e.g. medicine expiration or physical obstacles) in bold."
            "\n- Speak directly to the user (use 'you' and 'your')."
            "\n- Keep it conversational, comforting, yet highly practical."
            "\n- Keep the length under 150 words so it is easy to listen to."
            "\n\nSpecialized Agent Observations:\n"
        )
        for agent, resp in sub_agent_responses.items():
            synthesis_prompt += f"--- {agent} Output ---\n{resp}\n\n"
            
        try:
            final_answer = generate_text_content(synthesis_prompt)
        except Exception as e:
            # Fallback combination
            final_answer = "\n\n".join([f"**{k}**: {v}" for k, v in sub_agent_responses.items()])
        
    return {
        "agents_invoked": list(sub_agent_responses.keys()),
        "final_response": final_answer,
        "raw_responses": sub_agent_responses
    }
