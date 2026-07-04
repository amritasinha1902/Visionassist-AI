import datetime
import streamlit as st

def save_last_response(agent_name: str, response: str):
    """
    Saves the most recent AI response details to Streamlit session state memory.
    """
    # Format timestamp as "12:34 PM"
    current_time = datetime.datetime.now().strftime("%I:%M %p")
    st.session_state.last_response = {
        "agent": agent_name,
        "response": response,
        "timestamp": current_time
    }

def replay_last_response() -> tuple:
    """
    Speech Replay Agent:
    Retrieves the latest saved AI response to be displayed and spoken.
    It does not capture new images, invoke Gemini, or perform any AI tasks.
    Returns: (display_text, voice_text)
    """
    if "last_response" not in st.session_state or not st.session_state.last_response:
        msg = "There is no previous response to replay. Please use one of the assistant features first."
        return msg, msg
        
    last = st.session_state.last_response
    agent = last["agent"]
    time_str = last["timestamp"]
    response = last["response"]
    
    # Format output for screen display
    display_text = (
        "----------------------------------------------------\n"
        "🔊 Replaying Last Response\n"
        "----------------------------------------------------\n\n"
        "Agent:\n"
        f"{agent}\n\n"
        "Time:\n"
        f"{time_str}\n\n"
        "Response:\n"
        f"\"{response}\""
    )
    
    # The voice response is replayed exactly as originally generated (without metadata)
    return display_text, response
