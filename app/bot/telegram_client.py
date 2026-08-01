"""
Thin async wrapper around the Telegram Bot API (HTTP, no external SDK
dependency — keeps the requirements.txt minimal and avoids fighting a
heavier library's abstractions for a bot this size).
"""

import httpx

from app.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class TelegramClient:
    def __init__(self):
        settings = get_settings()
        self.token = settings.telegram_bot_token
        self.base_url = f"{settings.telegram_api_base}/bot{self.token}"

    async def _post(self, method: str, payload: dict) -> dict:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{self.base_url}/{method}", json=payload)

            if resp.status_code != 200:
                logger.error(
                    "Telegram API error on %s: %s",
                    method,
                    resp.text
                )

            resp.raise_for_status()
            return resp.json()

    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: dict | None = None,
        parse_mode: str | None = None,
    ) -> dict:

        payload = {
            "chat_id": chat_id,
            "text": text,
            "disable_web_page_preview": True,
        }

        if parse_mode:
            payload["parse_mode"] = parse_mode

        if reply_markup:
            payload["reply_markup"] = reply_markup

        return await self._post("sendMessage", payload)

    async def send_chat_action(
        self,
        chat_id: int,
        action: str = "typing"
    ) -> None:
        try:
            await self._post(
                "sendChatAction",
                {
                    "chat_id": chat_id,
                    "action": action,
                },
            )
        except Exception:
            logger.exception(
                "Failed to send chat action (non-fatal)."
            )

    async def answer_callback_query(
        self,
        callback_query_id: str,
        text: str | None = None,
    ) -> None:

        payload = {
            "callback_query_id": callback_query_id
        }

        if text:
            payload["text"] = text

        await self._post(
            "answerCallbackQuery",
            payload
        )

    async def set_webhook(
        self,
        url: str,
        secret_token: str
    ) -> dict:
        return await self._post(
            "setWebhook",
            {
                "url": url,
                "secret_token": secret_token,
            },
        )

    async def delete_webhook(self) -> dict:
        return await self._post(
            "deleteWebhook",
            {}
        )

    async def get_updates(
        self,
        offset: int | None = None,
        timeout: int = 30,
    ) -> dict:
        """Used only by the optional long-polling runner."""

        payload = {
            "timeout": timeout
        }

        if offset is not None:
            payload["offset"] = offset

        async with httpx.AsyncClient(
            timeout=timeout + 10
        ) as client:
            resp = await client.post(
                f"{self.base_url}/getUpdates",
                json=payload,
            )

            resp.raise_for_status()
            return resp.json()


_client: TelegramClient | None = None


def get_telegram_client() -> TelegramClient:
    global _client

    if _client is None:
        _client = TelegramClient()

    return _client