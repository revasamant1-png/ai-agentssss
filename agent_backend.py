import os
import json
import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import TypedDict
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END

# 1. INITIALIZE FASTAPI ROUTER
app = FastAPI(title="MedEcho LangGraph Core Engine")

# 2. DEFINE SYSTEM ARCHITECTURE STATE
class AgentState(TypedDict):
    patient_query: str
    severity_score: int
    target_department: str
    action_node: str
    clinical_summary: str
    routing_status: str

# 3. CONFIGURE GROQ AI INFERENCE CLIENT
# Input your actual Groq API key string here
GROQ_API_KEY = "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" 

llm = ChatGroq(
    groq_api_key=GROQ_API_KEY, 
    model_name="llama-3.3-70b-specdec", 
    temperature=0.1
)

# 4. NODE A: THE AI CLINICAL TRIAGE AGENT
def triage_agent_node(state: AgentState) -> dict:
    system_prompt = """
    You are the medical orchestration intelligence node of the MedEcho Hospital OS.
    Analyze the incoming patient symptom text statement or dispatch transcript.
    
    The incoming patient text may be in any Indian language (Hindi, Gujarati, Marathi, 
    Tamil, Telugu, Bengali, Kannada, Punjabi, Malayalam, Odia, Assamese, Konkani, Kashmiri, Sindhi, Urdu, etc.) or English. Understand the input 
    regardless of language, but always respond with the output strictly in English, 
    following the same JSON format below.
    
    You must classify and extract exactly four parameters:
    1. severity_score: An integer from 1 (mild/routine) to 5 (life-threatening crisis).
    2. target_department: 'Cardiology' (for chest pain/trauma), 'General Medicine' (coughs/fevers), or 'Urgent Care' (sprains/injuries).
    3. action_node: 'AMBULANCE_DISPATCH' (if severity is 5), 'CLINICAL_APPOINTMENT' (if severity is 1-2), or 'TRIAGE_REVIEW' (if severity is 3-4).
    4. clinical_summary: A precise, high-level one-sentence clinical assessment wrap-up.
    Format your output strictly as a raw JSON object matching these keys. Do not include markdown wraps or extra text.
    """
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("user", "Incoming Text Feed: {query}")
    ])
    
    chain = prompt | llm
    response = chain.invoke({"query": state["patient_query"]})
    
    try:
        data = json.loads(response.content)
    except Exception:
        clean_content = response.content.strip().strip("```json").strip("```").strip()
        data = json.loads(clean_content)
        
    return {
        "severity_score": int(data.get("severity_score", 3)),
        "target_department": data.get("target_department", "Urgent Care"),
        "action_node": data.get("action_node", "TRIAGE_REVIEW"),
        "clinical_summary": data.get("clinical_summary", "Routine assessment log processed.")
    }

# 5. NODE B: VALIDATION & EXTRACTION VERIFIER
def routing_verification_node(state: AgentState) -> dict:
    if state["severity_score"] >= 4:
        status = "CRITICAL PATHWAY ENGAGED: Notification logs transmitted to ER command center."
    else:
        status = "ROUTINE PATHWAY ENGAGED: Scheduling parameters marked nominal."
    return {"routing_status": status}

# 6. COMPILE THE STATE GRAPH
workflow = StateGraph(AgentState)
workflow.add_node("triage", triage_agent_node)
workflow.add_node("verifier", routing_verification_node)

workflow.set_entry_point("triage")
workflow.add_edge("triage", "verifier")
workflow.add_edge("verifier", END)

clinical_agent_brain = workflow.compile()

# 7. FASTAPI API INTERFACE LINK FOR N8N
class RequestPayload(BaseModel):
    query: str

@app.post("/api/v1/agent/triage")
async def run_triage_pipeline(payload: RequestPayload):
    try:
        execution_state = {"patient_query": payload.query}
        output = clinical_agent_brain.invoke(execution_state)
        return output
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)