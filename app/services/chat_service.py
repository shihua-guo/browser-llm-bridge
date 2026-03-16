import asyncio
from app.browser.driver import BrowserChatDriver


class ChatService:
    def __init__(self, settings):
        self.settings = settings
        self.driver = BrowserChatDriver(settings)
        self._semaphore = asyncio.Semaphore(max(1, settings.MAX_CONCURRENCY))

    async def chat_once(self, request_model: str | None, messages: list[dict]) -> tuple[str, str]:
        model = request_model or self.settings.DEFAULT_MODEL
        page_model = self.settings.model_map.get(model, model)

        # basic prompt flattening
        prompt = self._flatten_messages(messages)

        async with self._semaphore:
            content = await asyncio.to_thread(self.driver.ask, prompt, page_model)

        return model, content

    @staticmethod
    def _flatten_messages(messages: list[dict]) -> str:
        lines: list[str] = []
        for m in messages:
            role = m.get("role", "user")
            content = m.get("content", "")
            lines.append(f"{role}: {content}")
        return "\n".join(lines)
