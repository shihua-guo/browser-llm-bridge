from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from pathlib import Path
import time


class BrowserChatDriver:
    def __init__(self, settings):
        self.settings = settings

    def ask(self, prompt: str, page_model_name: str | None = None) -> str:
        if not self.settings.CHAT_PAGE_URL:
            raise RuntimeError("CHAT_PAGE_URL is not configured")

        user_data_dir = str(Path(self.settings.BROWSER_USER_DATA_DIR).resolve())
        with sync_playwright() as p:
            launch_kwargs = {
                "user_data_dir": user_data_dir,
                "headless": self.settings.BROWSER_HEADLESS,
            }

            # If executable path is provided, use local browser binary directly.
            # This is useful in intranet/offline environments.
            if self.settings.BROWSER_EXECUTABLE_PATH:
                launch_kwargs["executable_path"] = self.settings.BROWSER_EXECUTABLE_PATH
            else:
                launch_kwargs["channel"] = self.settings.BROWSER_CHANNEL or None

            context = p.chromium.launch_persistent_context(**launch_kwargs)
            page = context.new_page()
            page.goto(self.settings.CHAT_PAGE_URL, wait_until="domcontentloaded", timeout=60000)

            # Optional model switch hook (keep lightweight: project-specific selector can be added later)
            # page_model_name currently preserved for compatibility

            try:
                page.wait_for_selector(self.settings.CHAT_INPUT_SELECTOR, timeout=20000)
                page.fill(self.settings.CHAT_INPUT_SELECTOR, prompt)
                page.click(self.settings.CHAT_SEND_SELECTOR)
            except PlaywrightTimeoutError as e:
                context.close()
                raise RuntimeError(f"input/send selector not ready: {e}") from e

            content = self._wait_response(page)
            context.close()
            return content

    def _wait_response(self, page) -> str:
        deadline = time.time() + self.settings.REQUEST_TIMEOUT_SECONDS
        last = ""
        stable_count = 0

        while time.time() < deadline:
            try:
                node = page.query_selector(self.settings.CHAT_RESPONSE_SELECTOR)
                text = (node.inner_text().strip() if node else "")
            except Exception:
                text = ""

            if text and text == last:
                stable_count += 1
            elif text:
                stable_count = 0
                last = text

            # treat response as complete after it stays unchanged for a short period
            if last and stable_count >= 4:
                return last

            time.sleep(self.settings.POLL_INTERVAL_MS / 1000)

        raise RuntimeError("timeout waiting browser response")
