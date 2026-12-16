"""
Эмулятор LTI launch для локального тестирования.
Запуск: python scripts/generate_lti_post.py
        python scripts/generate_lti_post.py --role instructor

Откроет HTML-форму, которая автоматически отправит LTI POST на бэкенд.
"""
import uuid, time, hmac, hashlib, base64, urllib.parse, webbrowser, tempfile, os, argparse

CONSUMER_KEY    = "test-key"       # должен совпадать с LTI_CONSUMER_KEY в .env
CONSUMER_SECRET = "test-secret"    # должен совпадать с LTI_CONSUMER_SECRET в .env
LAUNCH_URL      = "http://localhost:8000/lti/launch"

parser = argparse.ArgumentParser()
parser.add_argument("--role", choices=["student", "instructor"], default="student")
args = parser.parse_args()

role_lti = "Instructor" if args.role == "instructor" else "Learner"

params = {
    "lti_message_type":   "basic-lti-launch-request",
    "lti_version":        "LTI-1p0",
    "resource_link_id":   "res_001",
    "user_id":            "student_42" if args.role == "student" else "instructor_1",
    "roles":              role_lti,
    "lis_person_name_full": "Тест Студентов" if args.role == "student" else "Проф. Иванов",
    "lis_person_contact_email_primary": "test@uni.ru",
    "context_id":         "course_101",
    "oauth_consumer_key": CONSUMER_KEY,
    "oauth_nonce":        uuid.uuid4().hex,
    "oauth_timestamp":    str(int(time.time())),
    "oauth_signature_method": "HMAC-SHA1",
    "oauth_version":      "1.0",
}

# Подпись HMAC-SHA1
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

html = f"""<!DOCTYPE html>
<html>
<body onload="document.forms[0].submit()">
  <p>Отправляю LTI запрос как <strong>{args.role}</strong>...</p>
  <form method="POST" action="{LAUNCH_URL}">
    {"".join(f'<input type="hidden" name="{k}" value="{v}">' for k, v in params.items())}
  </form>
</body>
</html>"""

with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
    f.write(html)
    print(f"Открываю браузер ({args.role})...")
    webbrowser.open(f"file://{f.name}")
