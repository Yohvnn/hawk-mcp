# gateway.py
"""
FastAPI Gateway - REST API interface for HAWK.

Note: This is an optional component. The primary interface is the CLI (main.py).
Requires: pip install fastapi uvicorn
"""
from contextlib import asynccontextmanager

try:
    from fastapi import FastAPI, HTTPException
    import uvicorn

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False

from core.orchestrator import LazyOrchestrator
from models import ChatRequest, ChatResponse, ChatMessage


orchestrator = LazyOrchestrator()


@asynccontextmanager
async def lifespan(_app):
    """Manage application lifespan."""
    await orchestrator.initialize()
    yield
    await orchestrator.shutdown()


if FASTAPI_AVAILABLE:
    app = FastAPI(title="HAWK Gateway", lifespan=lifespan)

    @app.get("/health")
    async def health():
        """Health check endpoint."""
        return {"status": "ok", "tools_loaded": orchestrator.available_tools_count}

    @app.post("/chat", response_model=ChatResponse)
    async def chat(request: ChatRequest):
        """Chat endpoint for LLM interaction."""
        try:
            messages = [m.model_dump() for m in request.messages]
            # Placeholder - needs AI coordinator integration
            return ChatResponse(
                message=ChatMessage(
                    role="assistant", content="Gateway not fully implemented"
                ),
                history=messages,
            )
        except (ValueError, KeyError) as e:
            raise HTTPException(status_code=500, detail=str(e)) from e

    if __name__ == "__main__":
        uvicorn.run(app, host="0.0.0.0", port=8000)
else:
    print("FastAPI not installed. Run: pip install fastapi uvicorn")
