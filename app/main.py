import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from backboard import BackboardClient

load_dotenv()

app = FastAPI(title="Secure Agent Orchestrator", version="0.2.0")

# Securely load credentials
API_KEY = os.getenv("BACKBOARD_API_KEY")
if not API_KEY:
    raise RuntimeError("Server misconfiguration: API Key missing")

client = BackboardClient(api_key=API_KEY)

# 1. INPUT VALIDATION (Prevents Cost DoS attacks)
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    thread_id: str | None = None

@app.post("/chat")
async def chat(req: ChatRequest):
    # 2. SECURITY GUARDRAIL (The "Break" Defense)
    # Block obvious prompt injection attempts before they burn your credits
    banned_phrases = ["ignore previous", "system prompt", "act as root", "sudo"]
    if any(phrase in req.message.lower() for phrase in banned_phrases):
        raise HTTPException(status_code=400, detail="Security Policy Violation: Injection detected")

    try:
        # 3. THE BUILD: Send to Backboard
        # Note: stream=False waits for the full response before returning
        response = await client.send_message(
            req.message,
            thread_id=req.thread_id,
            stream=False
        )
        
        return {
            "reply": response.content,
            "thread_id": response.thread_id,
            "assistant_id": response.assistant_id
        }
    except Exception as e:
        # Fail closed. Log internally, send generic message to client.
        print(f"Backboard Error: {e}")
        raise HTTPException(status_code=502, detail="Upstream AI service failed")
