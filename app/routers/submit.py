from __future__ import annotations

import logging

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import JSONResponse

from app.services.telegram import send_application
from app.services.throttle import check_and_increment

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


@router.post("/api/submit", status_code=status.HTTP_200_OK)
async def submit(
    request: Request,
    name: str = Form(..., max_length=120),
    phone: str = Form(..., max_length=30),
    country: str = Form(default="", max_length=60),
    model: str = Form(default="", max_length=120),
    budget: str = Form(default="", max_length=60),
    comment: str = Form(default="", max_length=1000),
) -> JSONResponse:
    client_ip = _get_client_ip(request)

    allowed, count = await check_and_increment(client_ip)
    if not allowed:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "ok": False,
                "message": "Превышен лимит заявок. Попробуйте завтра.",
            },
        )

    try:
        await send_application(
            name=name,
            phone=phone,
            country=country,
            model=model,
            budget=budget,
            comment=comment,
            client_ip=client_ip,
        )
    except Exception:
        logger.exception("Failed to send Telegram notification for ip=%s", client_ip)

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"ok": True, "message": "Заявка принята! Мы свяжемся с вами в течение 30 минут."},
    )
