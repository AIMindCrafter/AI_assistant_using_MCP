import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from chat_service import MCPChatService


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str


class ClearResponse(BaseModel):
    status: str


BASE_DIR = os.path.dirname(__file__)
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
CONFIG_FILE = os.getenv("MCP_CONFIG_FILE", os.path.join(BASE_DIR, "mcp.json"))
service = MCPChatService(CONFIG_FILE)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await service.start()
    try:
        yield
    finally:
        await service.close()


app = FastAPI(title="MCP Chatbot", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    reply = await service.chat(payload.message)
    return ChatResponse(response=reply)


@app.post("/api/clear", response_model=ClearResponse)
async def clear():
    status = await service.clear()
    return ClearResponse(status=status)


@app.get("/")
async def home():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
