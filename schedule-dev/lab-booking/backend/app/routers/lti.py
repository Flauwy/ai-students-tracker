from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, JSONResponse
from pylti.common import verify_request_common, LTIException
from app.config import settings
from app.services.lti_service import create_session_token

router = APIRouter(tags=["lti"])

CONSUMERS = {
    settings.LTI_CONSUMER_KEY: {"secret": settings.LTI_CONSUMER_SECRET}
}


@router.post("/lti/launch")
async def lti_launch(request: Request):
    body = await request.form()
    params = dict(body)
    headers = dict(request.headers)
    url = str(request.url)
    # За nginx-прокси запрос приходит как http://, но Moodle подписывал https://
    if request.headers.get("x-forwarded-proto") == "https":
        url = url.replace("http://", "https://", 1)

    try:
        verify_request_common(CONSUMERS, url, "POST", headers, params)
    except LTIException as e:
        return JSONResponse(
            status_code=403,
            content={"error": f"LTI verification failed: {e}"},
        )

    user_id   = params.get("user_id", "")
    email     = params.get("lis_person_contact_email_primary", "")
    fullname  = params.get("lis_person_name_full", "")
    roles     = params.get("roles", "")
    course_id = params.get("context_id", "")

    role = (
        "instructor"
        if "Instructor" in roles or "Administrator" in roles
        else "student"
    )

    # Предзаданная дисциплина: задаётся в настройках LTI-инструмента Moodle
    # через поле «Пользовательские параметры»: discipline_id=<N>
    raw_disc_id = params.get("custom_discipline_id")
    discipline_id = int(raw_disc_id) if raw_disc_id and raw_disc_id.isdigit() else None

    token = create_session_token(
        user_id, email, fullname, role, course_id,
        discipline_id=discipline_id,
    )

    return RedirectResponse(
        url=f"{settings.FRONTEND_URL}?token={token}",
        status_code=302,
    )
