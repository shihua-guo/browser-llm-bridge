from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from pathlib import Path
import json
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

            if self.settings.BROWSER_EXECUTABLE_PATH:
                launch_kwargs["executable_path"] = self.settings.BROWSER_EXECUTABLE_PATH
            else:
                launch_kwargs["channel"] = self.settings.BROWSER_CHANNEL or None

            context = p.chromium.launch_persistent_context(**launch_kwargs)
            page = context.new_page()
            page.goto(self.settings.CHAT_PAGE_URL, wait_until="domcontentloaded", timeout=60000)

            try:
                mode = (self.settings.BRIDGE_MODE or "api_first").lower()
                if mode == "api_first" and self.settings.CHAT_API_URL:
                    try:
                        content = self._ask_via_api(page, prompt, page_model_name)
                        context.close()
                        return content
                    except Exception:
                        # fallback to DOM mode when API path fails
                        pass

                content = self._ask_via_dom(page, prompt)
                context.close()
                return content
            except Exception:
                context.close()
                raise

    def _ask_via_dom(self, page, prompt: str) -> str:
        try:
            page.wait_for_selector(self.settings.CHAT_INPUT_SELECTOR, timeout=20000)
            page.fill(self.settings.CHAT_INPUT_SELECTOR, prompt)
            page.click(self.settings.CHAT_SEND_SELECTOR)
        except PlaywrightTimeoutError as e:
            raise RuntimeError(f"input/send selector not ready: {e}") from e

        return self._wait_response(page)

    def _ask_via_api(self, page, prompt: str, page_model_name: str | None) -> str:
        body_template = self.settings.CHAT_API_BODY_TEMPLATE or "{}"
        body_str = body_template.replace("{prompt}", json.dumps(prompt, ensure_ascii=False)[1:-1])
        body_str = body_str.replace("{model}", json.dumps(page_model_name or "", ensure_ascii=False)[1:-1])

        result = page.evaluate(
            """
            async ({url, method, headers, body, timeoutMs}) => {
              const ctl = new AbortController();
              const timer = setTimeout(() => ctl.abort(), timeoutMs || 60000);
              try {
                const resp = await fetch(url, {
                  method,
                  headers,
                  body,
                  credentials: 'include',
                  signal: ctl.signal
                });
                const text = await resp.text();
                return { ok: resp.ok, status: resp.status, text };
              } finally {
                clearTimeout(timer);
              }
            }
            """,
            {
                "url": self.settings.CHAT_API_URL,
                "method": self.settings.CHAT_API_METHOD,
                "headers": self.settings.chat_api_headers,
                "body": body_str,
                "timeoutMs": self.settings.CHAT_API_TIMEOUT_MS,
            },
        )

        if not result.get("ok"):
            raise RuntimeError(f"api call failed: status={result.get('status')} body={result.get('text', '')[:500]}")

        text = result.get("text", "")
        try:
            payload = json.loads(text)
        except Exception:
            return text.strip()

        content = self._extract_content(payload)
        if not content:
            raise RuntimeError("api response parsed but no content extracted")
        return content

    def _extract_content(self, payload) -> str:
        for path in self.settings.chat_api_response_paths:
            value = payload
            ok = True
            for key in path.split('.'):
                if isinstance(value, dict) and key in value:
                    value = value[key]
                else:
                    ok = False
                    break
            if ok and isinstance(value, str) and value.strip():
                return value.strip()
        if isinstance(payload, str):
            return payload.strip()
        return ""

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
