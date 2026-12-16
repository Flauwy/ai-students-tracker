# Email-уведомления — заглушка.
# Для активации: установить fastapi-mail, заполнить SMTP_* в .env
# и раскомментировать реализацию.

import logging

logger = logging.getLogger(__name__)


async def send_booking_confirmation(email: str, fullname: str, slot_info: dict):
    logger.info(
        "EMAIL STUB — booking confirmation to %s for slot %s %s %s-%s",
        email,
        slot_info.get("lab_name"),
        slot_info.get("date"),
        slot_info.get("time_start"),
        slot_info.get("time_end"),
    )


async def send_cancellation_notice(email: str, fullname: str, slot_info: dict):
    logger.info(
        "EMAIL STUB — cancellation notice to %s for slot %s %s",
        email,
        slot_info.get("lab_name"),
        slot_info.get("date"),
    )
