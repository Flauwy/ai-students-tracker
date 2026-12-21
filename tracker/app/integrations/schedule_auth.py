import base64
import hashlib
import hmac
import time
import uuid
import urllib.parse
from urllib.parse import parse_qs, urlsplit

import httpx
from jose import JWTError, jwt

from .. import db
from ..config import settings
from ..domain.session import StudentSession


class ScheduleAuthError(Exception):
    pass


def _launch_form(url: str) -> dict[str, str]:
    CONSUMER_KEY = settings.lti_consumer_key
    CONSUMER_SECRET = settings.lti_consumer_secret
    LAUNCH_URL = url
    if not CONSUMER_KEY or not CONSUMER_SECRET:
        raise ScheduleAuthError("Set LTI_CONSUMER_KEY and LTI_CONSUMER_SECRET in tracker/.env")
    params = {
        "lti_message_type": "basic-lti-launch-request",
        "lti_version": "LTI-1p0",
        "resource_link_id": "res_001",
        "user_id": "student_42",
        "roles": "Learner",
        "lis_person_name_full": "Тест Студентов",
        "lis_person_contact_email_primary": "test@uni.ru",
        "context_id": "course_101",
        "oauth_consumer_key": CONSUMER_KEY,
        "oauth_nonce": uuid.uuid4().hex,
        "oauth_timestamp": str(int(time.time())),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_version": "1.0",
    }
    base_string = "&".join([
        "POST",
        urllib.parse.quote(LAUNCH_URL, safe=""),
        urllib.parse.quote(
            "&".join(
                f"{urllib.parse.quote(k, safe='')}={urllib.parse.quote(v, safe='')}"
                for k, v in sorted(params.items())
            ),
            safe=""
        ),
    ])
    signing_key = f"{urllib.parse.quote(CONSUMER_SECRET, safe='')}&"
    sig = base64.b64encode(
        hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()
    ).decode()
    params["oauth_signature"] = sig
    return params


async def login_student(*, transport: httpx.AsyncBaseTransport | None = None) -> StudentSession:
    url = settings.schedule_api_url + "/lti/launch"
    if urlsplit(url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ScheduleAuthError("Эмулятор LTI доступен только для локального Schedule.")
    form = _launch_form(url)
    try:
        async with httpx.AsyncClient(
            timeout=settings.schedule_timeout, transport=transport, follow_redirects=False, trust_env=False
        ) as client:
            response = await client.post(url, data=form)
        if response.status_code == 403:
            raise ScheduleAuthError("Schedule отклонил вход. Проверьте тестовые ключи LTI.")
        if response.status_code != 302:
            raise ScheduleAuthError(f"Ошибка входа Schedule (HTTP {response.status_code}).")
        query = urlsplit(response.headers["location"]).query
        token, = parse_qs(query)["token"]
        claims = jwt.get_unverified_claims(token)
        if claims["sub"] != form["user_id"] or claims["role"] != "student":
            raise ScheduleAuthError("Schedule вернул другую учётную запись.")
        expiry = int(claims["exp"])
        if expiry <= time.time():
            raise ScheduleAuthError("Сессия истекла. Войдите повторно.")
    except httpx.HTTPError:
        raise ScheduleAuthError("Нет связи с Schedule. Проверьте адрес и запуск сервера.") from None
    except (JWTError, ValueError, KeyError, TypeError, OverflowError):
        raise ScheduleAuthError("Некорректный ответ авторизации Schedule.") from None

    name = form["lis_person_name_full"]
    with db.session() as conn:
        row = conn.execute(
            """INSERT INTO students (login, full_name, group_name) VALUES (?, ?, '')
               ON CONFLICT(login) DO UPDATE SET full_name=excluded.full_name
               RETURNING student_id""",
            ("schedule:" + claims["sub"], name),
        ).fetchone()
    return StudentSession(
        student_id=row["student_id"], moodle_user_id=claims["sub"], full_name=name,
        role=claims["role"], discipline_id=claims.get("discipline_id"),
        expires_at=expiry, token=token,
    )
