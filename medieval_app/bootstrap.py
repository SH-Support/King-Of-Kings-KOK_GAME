"""First-run cPanel setup page, served before the main app is configured."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import time
from urllib.parse import urlparse

import psycopg
import telebot
from flask import Flask, jsonify, render_template_string, request, session
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import config_directory, save_private_config


BOOTSTRAP_PAGE = r"""<!doctype html>
<html lang="fa" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#090909"><title>King of Kings | First Setup</title>
<style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;padding:22px;display:grid;place-items:center;background:radial-gradient(ellipse at 50% -20%,#2a1713,#111010 48%,#080808 82%);color:#f2e8dc;font-family:Tahoma,Arial,sans-serif}
main{width:min(650px,100%)}header{text-align:center;margin:10px 0 25px}.crown{font-size:34px;color:#c69b65}.brand{font:700 clamp(25px,6vw,40px) Georgia,serif;letter-spacing:.12em;color:#c69b65}.tag{font-size:11px;color:#a99b8d;letter-spacing:.2em;margin-top:8px}
.card{background:linear-gradient(145deg,#191616,#100f0f);border:1px solid #382a25;border-radius:20px;padding:clamp(20px,5vw,34px);box-shadow:0 24px 80px #0009}
h1{font-size:24px;margin:0 0 10px}.desc{font-size:13px;color:#b8a99a;line-height:2;margin:0 0 22px}
label{display:block;font-size:13px;margin:15px 0 7px;color:#e6d7c8}input,select{width:100%;padding:13px;border:1px solid #49372d;border-radius:10px;background:#0d0c0c;color:#f2e8dc;font:inherit;direction:ltr;text-align:left}input:focus,select:focus{outline:2px solid #c69b6560;border-color:#c69b65}
button{width:100%;margin-top:18px;padding:14px;border:0;border-radius:11px;background:linear-gradient(110deg,#8f3528,#b9573d);color:white;font:700 14px Tahoma;cursor:pointer}button:disabled{opacity:.55;cursor:wait}
.note{font-size:11px;line-height:1.9;color:#a99b8d;margin-top:15px}.status{display:none;margin-top:16px;padding:13px;border:1px solid #49372d;border-radius:10px;background:#0d0c0c;font-size:12px;line-height:1.9;white-space:pre-wrap}.status.show{display:block}.status.error{color:#ffaaa0;border-color:#8b3c34}.status.ok{color:#a7e4ba;border-color:#376b47}
#verify{display:none;border-top:1px solid #382a25;margin-top:22px;padding-top:18px}#verify.show{display:block}.code{letter-spacing:.35em;text-align:center;font-size:22px}
</style></head><body><main>
<header><div class="crown">♛</div><div class="brand">KING OF KINGS</div><div class="tag">IMPERIAL INSTALLATION SYSTEM</div></header>
<section class="card">
<h1>راه‌اندازی اولیه پادشاهی</h1>
<p class="desc">اطلاعات اتصال ربات و پایگاه داده را همین‌جا وارد کن. تنظیمات به‌صورت رمزگذاری‌نشده در صفحه یا مرورگر نگهداری نمی‌شوند و فایل پیکربندی با دسترسی محدود، خارج از public_html ذخیره خواهد شد. پس از تأیید مالکیت، برنامه آماده راه‌اندازی می‌شود.</p>
<form id="setup">
<label for="setup_key">کلید یک‌بارۀ دسترسی نصب (از فایل خصوصی هاست)</label><input id="setup_key" name="setup_key" type="password" autocomplete="off" required placeholder="کلید دسترسی نصب">
<label for="token">توکن ربات تلگرام (BOT_TOKEN)</label><input id="token" name="token" type="password" autocomplete="off" required placeholder="123456:ABC..." minlength="20">
<label for="owner">شناسه عددی مدیر اصلی (OWNER_TELEGRAM_ID)</label><input id="owner" name="owner" inputmode="numeric" pattern="[0-9]+" required placeholder="123456789">
<label for="database">آدرس اتصال PostgreSQL (DATABASE_URL)</label><input id="database" name="database" type="password" autocomplete="off" required placeholder="postgresql://user:password@host:5432/database">
<label for="ssl">تنظیم SSL دیتابیس</label><select id="ssl" name="ssl"><option value="auto">خودکار (پیشنهادی)</option><option value="disable">غیرفعال (برای PostgreSQL محلی هاست)</option><option value="require">اجباری</option></select>
<button id="send" type="submit">بررسی اطلاعات و ارسال کد تأیید</button>
</form>
<div id="verify">
<label for="code">کد شش‌رقمی ارسال‌شده به تلگرام مدیر</label><input class="code" id="code" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="••••••">
<button id="confirm" type="button">تأیید و ذخیره امن تنظیمات</button>
</div>
<div id="status" class="status" role="status" aria-live="polite"></div>
<p class="note">نکته امنیتی: این صفحه فقط برای راه‌اندازی اولیه است. کد تأیید ۵ دقیقه اعتبار دارد و حداکثر ۵ بار می‌توان آن را امتحان کرد. پس از ذخیره تنظیمات، صفحه نصب‌کننده اصلی و پنل مدیریت فعال می‌شوند.</p>
</section></main>
<script>
let csrf="";
const el=id=>document.getElementById(id);
function message(text,kind){const box=el("status");box.textContent=text;box.className="status show "+(kind||"")}
async function api(url,data){const response=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...data,csrf})});const result=await response.json();if(!response.ok)throw new Error(result.error||"درخواست ناموفق بود");return result}
(async()=>{try{const r=await fetch("/install/bootstrap/status");const j=await r.json();csrf=j.csrf;if(j.configured){location.reload()}}catch(e){message(e.message,"error")}})();
el("setup").addEventListener("submit",async event=>{event.preventDefault();const button=el("send");button.disabled=true;try{const j=await api("/install/bootstrap/send-code",{setup_key:el("setup_key").value.trim(),token:el("token").value.trim(),owner:el("owner").value.trim(),database_url:el("database").value.trim(),database_ssl:el("ssl").value});el("verify").classList.add("show");message(j.message||"کد تأیید ارسال شد.","ok")}catch(e){message(e.message,"error")}finally{button.disabled=false}});
el("confirm").addEventListener("click",async()=>{const button=el("confirm");button.disabled=true;try{const j=await api("/install/bootstrap/verify",{code:el("code").value.trim()});message(j.message||"تنظیمات ذخیره شد. برنامه در حال راه‌اندازی مجدد است.","ok");el("setup").style.display="none";el("verify").style.display="none";setTimeout(()=>location.reload(),8000)}catch(e){message(e.message,"error");button.disabled=false}});
</script></body></html>"""


def _secret_file():
    directory = config_directory()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "bootstrap.key"
    if not path.exists():
        try:
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as handle:
                handle.write(secrets.token_hex(48))
        except FileExistsError:
            pass
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return path


def _secret():
    return _secret_file().read_text(encoding="ascii").strip()


def _setup_key_file():
    directory = config_directory()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / "install.key"
    if not path.exists():
        try:
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as handle:
                handle.write(secrets.token_urlsafe(36))
        except FileExistsError:
            pass
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return path


def _setup_key():
    return _setup_key_file().read_text(encoding="ascii").strip()


def _pending_path(session_id):
    digest = hashlib.sha256(session_id.encode("utf-8")).hexdigest()
    return config_directory() / ("pending-" + digest + ".json")


def _write_pending(path, data):
    temp = path.with_suffix(".tmp")
    fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(data, handle)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, path)
    path.chmod(0o600)


def create_bootstrap_app():
    app = Flask(__name__)
    app.secret_key = _secret()
    _setup_key_file()
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=True, MAX_CONTENT_LENGTH=16 * 1024)

    def csrf():
        if "kok_bootstrap_csrf" not in session:
            session["kok_bootstrap_csrf"] = secrets.token_urlsafe(32)
        if "kok_bootstrap_sid" not in session:
            session["kok_bootstrap_sid"] = secrets.token_urlsafe(32)
        return session["kok_bootstrap_csrf"]

    def validate_request():
        payload = request.get_json(silent=True) or {}
        supplied = str(payload.get("csrf") or "")
        expected = str(session.get("kok_bootstrap_csrf") or "")
        if not expected or not hmac.compare_digest(supplied, expected):
            return None, (jsonify({"error": "نشست معتبر نیست؛ صفحه را تازه‌سازی کن."}), 403)
        return payload, None

    @app.get("/install/")
    @app.get("/install")
    def page():
        csrf()
        return render_template_string(BOOTSTRAP_PAGE)

    @app.get("/install/bootstrap/status")
    def status():
        from .config import is_configured
        return jsonify({"csrf": csrf(), "configured": is_configured()})

    @app.post("/install/bootstrap/send-code")
    def send_code():
        payload, error = validate_request()
        if error:
            return error
        supplied_setup_key = str(payload.get("setup_key") or "").strip()
        if not supplied_setup_key or not hmac.compare_digest(supplied_setup_key, _setup_key()):
            return jsonify({"error": "کلید دسترسی نصب معتبر نیست. کلید را از فایل خصوصی هاست دریافت کن."}), 403
        token = str(payload.get("token") or "").strip()
        owner = str(payload.get("owner") or "").strip()
        database_url = str(payload.get("database_url") or "").strip()
        ssl = str(payload.get("database_ssl") or "auto").lower()
        if not token or len(token) < 20 or not owner.isdigit():
            return jsonify({"error": "توکن ربات یا شناسه مدیر معتبر نیست."}), 400
        if not database_url.startswith(("postgresql://", "postgres://")):
            return jsonify({"error": "آدرس دیتابیس باید با postgresql:// یا postgres:// شروع شود."}), 400
        if ssl not in ("auto", "disable", "require"):
            return jsonify({"error": "حالت SSL معتبر نیست."}), 400
        pending_path = _pending_path(session["kok_bootstrap_sid"])
        if pending_path.exists():
            try:
                old = json.loads(pending_path.read_text(encoding="utf-8"))
                if int(old.get("expires", 0)) > int(time.time()):
                    return jsonify({"error": "کد قبلی هنوز معتبر است؛ همان کد را وارد کن."}), 429
            except Exception:
                pass
        try:
            kwargs = {"connect_timeout": 10}
            if ssl == "disable":
                kwargs["sslmode"] = "disable"
            elif ssl == "require":
                kwargs["sslmode"] = "require"
            with psycopg.connect(database_url, **kwargs) as connection:
                connection.execute("SELECT 1")
            bot = telebot.TeleBot(token, parse_mode="HTML", threaded=False)
            identity = bot.get_me()
            if not identity or not getattr(identity, "id", None):
                raise RuntimeError("Telegram bot identity check failed")
            code = str(secrets.randbelow(900000) + 100000)
            bot.send_message(int(owner), "🔐 <b>کد تأیید نصب شاه شاهان</b>\n\nکد یک‌بارمصرف:\n<code>" + code + "</code>\n\nاعتبار: ۵ دقیقه")
            pending = {
                "token": token, "owner": owner, "database_url": database_url,
                "database_ssl": ssl,
                "code_hash": hashlib.sha256((code + _secret() + session["kok_bootstrap_sid"]).encode()).hexdigest(),
                "expires": int(time.time()) + 300, "attempts": 0,
            }
            _write_pending(pending_path, pending)
            return jsonify({"ok": True, "message": "اتصال دیتابیس و ربات تأیید شد؛ کد شش‌رقمی به تلگرام مدیر ارسال شد."})
        except Exception:
            app.logger.warning("Initial cPanel configuration validation failed (%s)", type(__import__("sys").exc_info()[1]).__name__)
            return jsonify({"error": "بررسی اتصال یا ارسال کد ناموفق بود. توکن، دسترسی مدیر و اطلاعات دیتابیس را بررسی کن."}), 400

    @app.post("/install/bootstrap/verify")
    def verify():
        payload, error = validate_request()
        if error:
            return error
        pending_path = _pending_path(session["kok_bootstrap_sid"])
        if not pending_path.exists():
            return jsonify({"error": "درخواست تأیید پیدا نشد؛ دوباره کد بگیر."}), 400
        try:
            pending = json.loads(pending_path.read_text(encoding="utf-8"))
        except Exception:
            return jsonify({"error": "درخواست تأیید نامعتبر است؛ دوباره کد بگیر."}), 400
        if int(time.time()) > int(pending.get("expires", 0)) or int(pending.get("attempts", 0)) >= 5:
            pending_path.unlink(missing_ok=True)
            return jsonify({"error": "کد منقضی شده یا تعداد تلاش‌ها تمام شده است."}), 401
        code = str(payload.get("code") or "").strip()
        expected = hashlib.sha256((code + _secret() + session["kok_bootstrap_sid"]).encode()).hexdigest()
        if not code.isdigit() or len(code) != 6 or not hmac.compare_digest(expected, str(pending.get("code_hash") or "")):
            pending["attempts"] = int(pending.get("attempts", 0)) + 1
            _write_pending(pending_path, pending)
            return jsonify({"error": "کد تأیید اشتباه است."}), 401
        base_url = request.url_root.rstrip("/")
        parsed = urlparse(base_url)
        if parsed.scheme != "https" or not parsed.netloc:
            return jsonify({"error": "نصب‌کننده را با آدرس HTTPS دامنه باز کن."}), 400
        config = {
            "BOT_TOKEN": pending["token"],
            "OWNER_TELEGRAM_ID": pending["owner"],
            "DATABASE_URL": pending["database_url"],
            "DATABASE_SSL": pending["database_ssl"],
            "WEB_ADMIN_SESSION_SECRET": secrets.token_urlsafe(48),
            "PUBLIC_BASE_URL": base_url,
            "CPANEL_CRON_SECRET": secrets.token_urlsafe(48),
        }
        try:
            save_private_config(config)
            pending_path.unlink(missing_ok=True)
            _setup_key_file().unlink(missing_ok=True)
            _secret_file().unlink(missing_ok=True)
            # Passenger watches this marker and restarts the application.
            app_root = Path(os.getenv("KOK_PASSENGER_APP_ROOT") or (Path.home() / "kok_game"))
            restart_dir = app_root / "tmp"
            restart_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            (restart_dir / "restart.txt").touch()
            return jsonify({"ok": True, "message": "تنظیمات با دسترسی خصوصی ذخیره شد. برنامه در حال راه‌اندازی مجدد است؛ چند ثانیه دیگر صفحه را تازه‌سازی کن."})
        except Exception:
            app.logger.exception("Could not save private cPanel configuration")
            return jsonify({"error": "ذخیره تنظیمات ناموفق بود؛ فضای خصوصی هاست را بررسی کن."}), 500

    return app
