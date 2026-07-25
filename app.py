import streamlit as st
import requests
import base64
from audio_recorder_streamlit import audio_recorder

# Production URL Endpoint mapping configuration
NBN_WEBHOOK_ENDPOINT = "https://revasamant383.app.n8n.cloud/webhook-test/f4ec194f-e987-4c04-974b-5abf5194e8ba"
st.set_page_config(page_title="Enterprise System Gateway", layout="wide")
st.markdown(
    """
    <div style="text-align: center; padding: 10px 0 5px 0;">
        <h1 style="font-family: 'Segoe UI', sans-serif; font-weight: 800; 
                   font-size: 48px; margin-bottom: 0; 
                   background: linear-gradient(90deg, #0EA5A8, #2563EB);
                   -webkit-background-clip: text;
                   -webkit-text-fill-color: transparent;">
            🩺 MedEcho <span style="color: #0F3D5C; -webkit-text-fill-color: #0F3D5C;">AI</span>
        </h1>
        <p style="font-family: 'Segoe UI', sans-serif; font-size: 16px; 
                   letter-spacing: 4px; color: #2563EB; font-weight: 600; margin-top: -5px;">
            AI HOSPITAL OPERATING SYSTEM
        </p>
    </div>
    """,
    unsafe_allow_html=True
)
st.markdown("---")

# Safe runtime memory states
if "triage_history" not in st.session_state:
    st.session_state["triage_history"] = []
if "ambulances" not in st.session_state:
    st.session_state["ambulances"] = 5
if "icu_beds" not in st.session_state:
    st.session_state["icu_beds"] = 10
if "last_audio" not in st.session_state:
    st.session_state["last_audio"] = None


def handle_response(response):
    """Shared handler so text and voice paths update the UI the same way."""
    if response.status_code == 200:
        raw_text = response.text
        if not raw_text or not raw_text.strip():
            st.warning("Received an empty response from the Gateway Node. Check the n8n execution log.")
        else:
            st.session_state["triage_history"].insert(0, raw_text)
            st.success("🤖 Complete Agent Graph Execution Loop Complete!")
            if "AMBULANCE_DISPATCH" in raw_text:
                st.error("🚨 CRITICAL RESPONSE SEQUENCE ENGAGED")
                if st.session_state["ambulances"] > 0:
                    st.session_state["ambulances"] -= 1
                if st.session_state["icu_beds"] > 0:
                    st.session_state["icu_beds"] -= 1
            st.toast("Telemetry matrix updated successfully.")
    else:
        st.error(f"Error from Gateway Node: {response.status_code} - {response.text}")


col1, col2 = st.columns([2, 1])

with col1:
    # ---------- TEXT INPUT ----------
    st.subheader("Simulate Patient Speech Input:")
    patient_query = st.text_area(
        label="Patient Speech Input Area",
        value="Occupant displaying blunt force trauma, crushing chest injuries, and profound respiratory distress. Vital signs are highly unstable. We are requesting immediate trauma team mobilization and an emergency ICU bed reservation at your facility.",
        height=150,
        label_visibility="collapsed"
    )
    process_btn = st.button("Process Patient Request Pipeline (Text)", use_container_width=True)

    st.markdown("---")

    # ---------- VOICE INPUT ----------
    st.subheader("🎙️ Or Speak the Patient Report:")
    audio_bytes = audio_recorder(
        text="Click to record",
        pause_threshold=2.0,
        sample_rate=16000
    )

    # Store audio in session_state as soon as it's captured, so it survives reruns
    if audio_bytes:
        st.session_state["last_audio"] = audio_bytes

    if st.session_state["last_audio"]:
        st.audio(st.session_state["last_audio"], format="audio/wav")

    process_voice_btn = st.button(
        "Process Patient Request Pipeline (Voice)",
        use_container_width=True,
        disabled=(st.session_state["last_audio"] is None)
    )

with col2:
    st.subheader("🏥 Live Hospital Telemetry Metrics")
    st.metric(label="Available Active Ambulances", value=st.session_state["ambulances"])
    st.metric(label="Critical Care ICU Beds Remaining", value=st.session_state["icu_beds"])

# ---------- TEXT PIPELINE ----------
if process_btn:
    if not patient_query.strip():
        st.warning("Please input a valid medical case description transcript.")
    else:
        with st.spinner("Broadcasting data through n8n visual mesh orchestrator..."):
            payload = {"query": patient_query, "type": "text"}
            try:
                response = requests.post(NBN_WEBHOOK_ENDPOINT, json=payload, timeout=30)
                handle_response(response)
            except Exception as e:
                st.error(f"Network error transmission fault: {e}")

# ---------- VOICE PIPELINE ----------
if process_voice_btn:
    if not st.session_state["last_audio"]:
        st.warning("No audio recorded. Please record your voice first.")
    else:
        with st.spinner("Transcribing and broadcasting voice input through n8n..."):
            audio_b64 = base64.b64encode(st.session_state["last_audio"]).decode("utf-8")
            payload = {"audio": audio_b64, "type": "voice"}
            try:
                response = requests.post(NBN_WEBHOOK_ENDPOINT, json=payload, timeout=60)
                handle_response(response)
            except Exception as e:
                st.error(f"Network error transmission fault: {e}")

st.markdown("### 📋 Core Engine Triage Routing History")
if st.session_state["triage_history"]:
    for record in st.session_state["triage_history"]:
        with st.container(border=True):
            st.text(record)
else:
    st.info("No dynamic triage processes executed in current runtime session.")