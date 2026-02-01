# models.py
"""
Shared data models for the MCP Agent system.
Used by both the CLI agent and the FastAPI gateway.
"""
from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class ChatMessage(BaseModel):
    """A single chat message."""
    role: str
    content: str
    name: Optional[str] = None


class ChatRequest(BaseModel):
    """Request to the chat endpoint."""
    messages: List[ChatMessage]


class ChatResponse(BaseModel):
    """Response from the chat endpoint."""
    message: ChatMessage
    history: List[Dict[str, Any]]


class ToolInfo(BaseModel):
    """Information about a loaded tool."""
    name: str
    description: str
    owner: str


class SystemStatus(BaseModel):
    """System status response."""
    loaded_servers: List[str]
    available_tools: int
    tools: List[ToolInfo]

