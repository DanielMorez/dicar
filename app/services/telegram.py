from __future__ import annotations

from datetime import datetime, timezone

import httpx

from app.config import get_settings

_TG_API = "https://api.telegram.org/bot{token}/sendMessage"


def _build_message(
    name: str,
    phone: str,
    country: str,
    model: str,
    budget: str,
    comment: str,
    client_ip: str,
) -> str:
    now = datetime.now(tz=timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
    lines = [
        "🚗 <b>Новая заявка с лэндинга ДИКАР</b>",
        "",
        f"👤 <b>Имя:</b> {_esc(name)}",
        f"📞 <b>Телефон:</b> {_esc(phone)}",
        f"🌍 <b>Страна поставки:</b> {_esc(country) or '—'}",
        f"🚘 <b>Марка / модель:</b> {_esc(model) or '—'}",
        f"💰 <b>Бюджет:</b> {_esc(budget) or '—'}",
        f"💬 <b>Комментарий:</b> {_esc(comment) or '—'}",
        "",
        f"🕐 <i>{now}</i>",
        f"🔍 <i>IP: {_esc(client_ip)}</i>",
    ]
    return "\n".join(lines)


def _esc(text: str) -> str:
    """Escape HTML special characters."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


async def send_application(
    *,
    name: str,
    phone: str,
    country: str,
    model: str,
    budget: str,
    comment: str,
    client_ip: str,
) -> bool:
    """
    Send application data to the configured Telegram chat.
    Returns True on success, False on failure (non-blocking).
    """
    settings = get_settings()
    if not settings.tg_bot_token or not settings.tg_chat_id:
        return False

    url = _TG_API.format(token=settings.tg_bot_token)
    payload = {
        "chat_id": settings.tg_chat_id,
        "text": _build_message(name, phone, country, model, budget, comment, client_ip),
        "parse_mode": "HTML",
    }

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(url, json=payload)
        return resp.status_code == 200
