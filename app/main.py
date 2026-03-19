from fastapi import FastAPI, HTTPException, Header
from app.config import settings
from app.core.schemas import ChatCompletionRequest, ModelItem, ModelListResponse, build_chat_response
from app.services.chat_service import ChatService

app = FastAPI(title="browser-llm-bridge", version="0.1.0")
service = ChatService(settings)


def verify_api_key(auth: str | None):
    if not settings.BRIDGE_API_KEY:
        return
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing bearer token")
    token = auth.split(" ", 1)[1]
    if token != settings.BRIDGE_API_KEY:
        raise HTTPException(status_code=401, detail="invalid token")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "browser-llm-bridge",
        "chat_page": settings.CHAT_PAGE_URL,
        "bridge_mode": settings.BRIDGE_MODE,
        "chat_api_url": settings.CHAT_API_URL,
        "default_model": settings.DEFAULT_MODEL,
    }


@app.get("/v1/models", response_model=ModelListResponse)
async def list_models(authorization: str | None = Header(default=None)):
    verify_api_key(authorization)
    items = [ModelItem(id=k) for k in settings.model_map.keys()]
    return ModelListResponse(data=items)


@app.post("/v1/chat/completions")
async def chat_completions(req: ChatCompletionRequest, authorization: str | None = Header(default=None)):
    verify_api_key(authorization)
    if req.stream:
        raise HTTPException(status_code=400, detail="stream=true not implemented in v0.1")
    if not req.messages:
        raise HTTPException(status_code=400, detail="messages is required")

    try:
        model, content = await service.chat_once(req.model, [m.model_dump() for m in req.messages])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    return build_chat_response(model=model, content=content)
