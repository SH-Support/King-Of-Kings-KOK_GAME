"""Guided, one-time web installer for King of Kings.

On cPanel, first-run credentials are saved by the bootstrap wizard to a private
file outside the public web root. Railway continues to use Railway Variables.
"""
from flask import Blueprint, current_app, jsonify, render_template_string, request, session
from functools import wraps
import hmac
import hashlib
import os
import secrets
import time
from urllib.parse import urlparse
from pathlib import Path
import sys

from .config import get_value, load
from .db import connect, initialize

PAGE = r"""<!doctype html>
<html lang="fa" dir="rtl"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b0b0c"><title>King of Kings | Installer</title>
<style>
:root{color-scheme:dark;--bg:#090909;--panel:#141313;--edge:#382a25;--bronze:#c69b65;--ink:#f2e8dc;--muted:#a99b8d;--ok:#70bd88;--warn:#e3b46e;--bad:#e17b70}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -20%,#2a1713 0%,#111010 42%,#080808 78%);color:var(--ink);font-family:Tahoma,"Segoe UI",sans-serif;min-height:100vh;display:grid;place-items:center;padding:24px}
.wrap{width:min(720px,100%);margin:auto}.brand{text-align:center;margin:8px 0 28px}.crownmark{color:var(--bronze);font-size:28px;line-height:1.2;margin-bottom:6px;text-shadow:0 0 18px #c69b6540}.brandname{font-family:Georgia,serif;letter-spacing:.13em;color:var(--bronze);font-size:clamp(25px,6vw,42px);font-weight:700;text-shadow:0 3px 22px #a9473240}.tag{color:var(--muted);font-size:11px;letter-spacing:.22em;margin-top:8px}
.card{background:linear-gradient(145deg,#191616,#100f0f);border:1px solid var(--edge);border-radius:22px;padding:clamp(20px,5vw,36px);box-shadow:0 24px 80px #0009}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:12px;direction:ltr}.progress-meta{display:flex;justify-content:space-between;color:var(--muted);font-size:11px;margin:0 0 22px}.progress-track{height:5px;background:#302521;border-radius:20px;overflow:hidden;direction:ltr}.progress-fill{height:100%;width:25%;background:linear-gradient(90deg,#9b392b,var(--bronze));transition:width .35s ease}.step{height:4px;background:#3a302b;border-radius:20px}.step.active,.step.done{background:var(--bronze);box-shadow:0 0 13px #c69b6540}
.kicker{color:var(--bronze);font-size:12px;letter-spacing:.12em;margin-bottom:9px}.title{font-size:clamp(21px,4vw,27px);margin:0 0 9px}.desc{color:var(--muted);line-height:1.9;font-size:13px;margin:0 0 24px}
.panel{background:#0d0c0c;border:1px solid #302521;border-radius:14px;padding:16px;margin:14px 0}.row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:11px 0;border-bottom:1px solid #29211e}.row:last-child{border:0}.label{font-size:13px}.state{font-size:12px;color:var(--muted)}.state.ok{color:var(--ok)}.state.bad{color:var(--bad)}.state.wait{color:var(--warn)}
button{border:0;border-radius:11px;padding:13px 18px;font:inherit;font-weight:700;cursor:pointer;transition:.2s}button:disabled{opacity:.5;cursor:wait}.primary{background:linear-gradient(110deg,#8f3528,#b9573d);color:white;box-shadow:0 7px 22px #8f352833}.secondary{background:#29211e;color:#ddc5ad;border:1px solid #49372d}.actions{display:flex;gap:10px;justify-content:space-between;flex-wrap:wrap;margin-top:24px}.actions .primary{flex:1;min-width:170px}.lang{display:flex;justify-content:center;gap:8px;margin:0 0 15px}.lang button{padding:7px 12px;font-size:11px}.notice{font-size:12px;line-height:1.9;color:var(--muted);margin-top:16px}.log{font:12px/1.9 ui-monospace,monospace;direction:ltr;text-align:left;white-space:pre-wrap;color:#b9c9b9;max-height:180px;overflow:auto;background:#080908;padding:13px;border-radius:10px}.hidden{display:none!important}.successmark{font-size:38px;text-align:center;color:var(--bronze);margin:8px}.link{color:var(--bronze)}@media(max-width:520px){body{padding:14px}.card{border-radius:17px}.actions{flex-direction:column-reverse}.actions button{width:100%}}
</style></head><body><main class="wrap">
<header class="brand"><div class="crownmark">♛</div><div class="brandname">KING OF KINGS</div><div class="tag">IMPERIAL INSTALLATION SYSTEM</div></header>
<div class="lang"><button class="secondary" id="faBtn">فارسی</button><button class="secondary" id="enBtn">ENGLISH</button></div>
<section class="card">
<div class="steps"><div class="step active" id="bar1"></div><div class="step" id="bar2"></div><div class="step" id="bar3"></div><div class="step" id="bar4"></div></div><div class="progress-track"><div class="progress-fill" id="progressFill"></div></div><div class="progress-meta"><span data-fa="پیشرفت راه‌اندازی" data-en="Installation progress">پیشرفت راه‌اندازی</span><span id="progressPercent">25%</span></div>
<section id="screen1">
<div class="kicker" data-fa="مرحله ۰۱ · بررسی محیط" data-en="STEP 01 · ENVIRONMENT">مرحله ۰۱ · بررسی محیط</div>
<h1 class="title" data-fa="آماده‌سازی پادشاهی" data-en="Prepare the Kingdom">آماده‌سازی پادشاهی</h1>
<p class="desc" data-fa="نصب‌کننده رسمی شاه شاهان، تنظیمات ذخیره‌شده در فضای خصوصی هاست را بررسی می‌کند. در اولین راه‌اندازی، اطلاعات اولیه از همین نصب‌کننده دریافت و خارج از public_html ذخیره می‌شوند." data-en="The official installer checks the private host configuration. During first setup, credentials are collected here and stored outside the public web root.">نصب‌کننده رسمی شاه شاهان، تنظیمات موجود سرور را بررسی می‌کند.</p>
<div class="panel">
<div class="row"><span class="label" data-fa="محیط اجرا" data-en="Deployment target">محیط اجرا</span><span class="state" id="target">در حال تشخیص...</span></div>
<div class="row"><span class="label">Python / Runtime</span><span class="state" id="runtime">در انتظار بررسی</span></div>
<div class="row"><span class="label">Database variables</span><span class="state" id="env">در انتظار بررسی</span></div>
<div class="row"><span class="label">HTTPS / Webhook setup</span><span class="state" id="https">در انتظار بررسی</span></div>
</div>
<div class="notice" data-fa="توکن ربات، شناسه مدیر و دیتابیس در مرحله راه‌اندازی اولیه از همین صفحه دریافت می‌شوند. کلیدهای امنیتی و آدرس HTTPS به‌صورت خودکار ساخته و خارج از public_html ذخیره می‌شوند." data-en="Bot token, owner ID and database URL are entered in this installer. Security keys and the HTTPS origin are generated automatically and stored outside the public web root.">پیش‌نیازها: BOT_TOKEN، OWNER_TELEGRAM_ID، DATABASE_URL و WEB_ADMIN_SESSION_SECRET.</div>
<div class="panel"><div class="label" data-fa="تأیید هویت مدیر اصلی" data-en="Owner verification">تأیید هویت مدیر اصلی</div><div class="notice" data-fa="برای جلوگیری از نصب یا قفل‌کردن غیرمجاز، کد تأیید به گفت‌وگوی خصوصی ربات با مدیر اصلی ارسال می‌شود." data-en="To prevent unauthorized installation or locking, a verification code will be sent to the owner through the bot.">برای جلوگیری از نصب غیرمجاز، کد تأیید به مدیر ارسال می‌شود.</div><div class="actions"><button class="secondary" id="sendCode" data-fa="ارسال کد تأیید" data-en="Send verification code">ارسال کد تأیید</button></div><div id="verifyBox" class="hidden"><input id="ownerCode" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="کد ۶ رقمی / 6-digit code" style="width:100%;margin-top:12px;padding:13px;border-radius:10px;background:#0d0c0c;border:1px solid #49372d;color:#f2e8dc"><button class="primary" id="verifyCode" style="width:100%;margin-top:10px" data-fa="تأیید مدیر و ادامه" data-en="Verify owner and continue">تأیید مدیر و ادامه</button></div></div>

</section>
<section id="screen2" class="hidden">
<div class="kicker" data-fa="مرحله ۰۲ · اعتبارسنجی" data-en="STEP 02 · VALIDATION">مرحله ۰۲ · اعتبارسنجی</div>
<h1 class="title" data-fa="بررسی ارتباطات" data-en="Verify connections">بررسی ارتباطات</h1>
<p class="desc" data-fa="اتصال PostgreSQL و اعتبار توکن ربات بررسی می‌شود. هیچ داده‌ای در این مرحله حذف یا بازنویسی نمی‌شود." data-en="PostgreSQL connectivity and Telegram bot credentials are checked. No data is deleted or overwritten in this step.">اتصال PostgreSQL و اعتبار توکن ربات بررسی می‌شود.</p>
<div class="panel">
<div class="row"><span class="label">PostgreSQL</span><span class="state wait" id="dbcheck">در انتظار</span></div>
<div class="row"><span class="label">Telegram Bot API</span><span class="state wait" id="botcheck">در انتظار</span></div>
<div class="row"><span class="label">cPanel Webhook / Railway Polling</span><span class="state wait" id="modecheck">در انتظار</span></div>
</div>
<div class="log" id="log" aria-live="polite">Ready.</div>
<div class="actions"><button class="secondary" id="back2" data-fa="→ بازگشت" data-en="← Back">→ بازگشت</button><button class="primary" id="next2" disabled data-fa="ادامه به نصب ←" data-en="Continue to installation →">ادامه به نصب ←</button></div>
</section>
<section id="screen3" class="hidden">
<div class="kicker" data-fa="مرحله ۰۳ · نصب هسته" data-en="STEP 03 · CORE INSTALLATION">مرحله ۰۳ · نصب هسته</div>
<h1 class="title" data-fa="راه‌اندازی امپراتوری" data-en="Initialize the Empire">راه‌اندازی امپراتوری</h1>
<p class="desc" data-fa="ساختار دیتابیس به‌صورت امن و تکرارپذیر آماده می‌شود. جدول‌های موجود و اطلاعات بازیکنان حذف نخواهند شد." data-en="The database schema is initialized safely and idempotently. Existing tables and player data are preserved.">ساختار دیتابیس به‌صورت امن و تکرارپذیر آماده می‌شود.</p>
<div class="panel">
<div class="row"><span class="label" data-fa="آماده‌سازی ساختار دیتابیس" data-en="Initialize database schema">آماده‌سازی ساختار دیتابیس</span><span class="state wait" id="schemaState">در انتظار</span></div>
<div class="row"><span class="label" data-fa="قفل نصب یک‌باره" data-en="One-time installer lock">قفل نصب یک‌باره</span><span class="state wait" id="lockState">در انتظار</span></div>
</div>
<div class="actions"><button class="secondary" id="back3" data-fa="→ بازگشت" data-en="← Back">→ بازگشت</button><button class="primary" id="runInstall" data-fa="شروع نصب نهایی" data-en="Run final installation">شروع نصب نهایی</button></div>
</section>
<section id="screen4" class="hidden">
<div class="successmark">♛</div><div class="kicker" style="text-align:center" data-fa="پایان راه‌اندازی" data-en="INSTALLATION COMPLETE">پایان راه‌اندازی</div>
<h1 class="title" style="text-align:center" data-fa="پادشاهی آماده است" data-en="Your kingdom is ready">پادشاهی آماده است</h1>
<p class="desc" style="text-align:center" data-fa="ساختار دیتابیس بررسی و نصب یک‌باره قفل شد. نصب‌کننده از این پس اجازه اجرای مجدد عملیات نصب را نمی‌دهد." data-en="The database schema has been verified and the one-time installer is now locked. Installation actions cannot be run again.">ساختار دیتابیس بررسی و نصب یک‌باره قفل شد.</p>
<div class="panel"><div class="row"><span class="label">Database</span><span class="state ok">READY</span></div><div class="row"><span class="label">Installer</span><span class="state ok">LOCKED</span></div><div class="row"><span class="label">Runtime</span><span class="state ok" id="finalTarget">READY</span></div></div>
<div class="notice" id="cronNotice"></div><div class="actions"><a class="link" href="/health">Health check / بررسی سلامت</a></div>
</section>
<div id="locked" class="hidden"><div class="successmark">♛</div><h1 class="title" data-fa="نصب‌کننده قفل شده است" data-en="Installer is locked">نصب‌کننده قفل شده است</h1><p class="desc" data-fa="این پروژه قبلاً نصب شده است. برای محافظت از اطلاعات، اجرای دوباره نصب از طریق وب غیرفعال است." data-en="This project is already installed. Re-running installation from the web is disabled to protect your data.">این پروژه قبلاً نصب شده است.</p></div>
</section></main>
<script>
let csrf='',targetName='unknown';const $=id=>document.getElementById(id);
function tr(l){document.querySelectorAll('[data-fa]').forEach(n=>{n.textContent=n.dataset[l]||n.textContent});document.documentElement.lang=l;document.documentElement.dir=l==='fa'?'rtl':'ltr';$('faBtn').classList.toggle('primary',l==='fa');$('enBtn').classList.toggle('primary',l==='en')}
function show(n){for(let i=1;i<=4;i++){$('screen'+i).classList.toggle('hidden',i!==n);$('bar'+i).className='step '+(i<n?'done':i===n?'active':'')}const pct=n*25;$('progressFill').style.width=pct+'%';$('progressPercent').textContent=pct+'%'}
function state(id,ok,text){$(id).textContent=text;$(id).className='state '+(ok?'ok':'bad')}
function log(s){$('log').textContent+='\\n'+s;$('log').scrollTop=$('log').scrollHeight}
async function api(path){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({csrf})});const j=await r.json();if(!r.ok)throw new Error(j.error||'Request failed');return j}
async function init(){try{const r=await fetch('/install/api/status');const j=await r.json();csrf=j.csrf;targetName=j.target;$('target').textContent=j.targetLabel;$('runtime').textContent=j.runtime?'Ready':'Missing';$('env').textContent=j.configured?'Configured':'Missing';$('https').textContent=j.webReady?'Ready':'Needs configuration';if(j.locked){$('screen1').classList.add('hidden');document.querySelector('.steps').classList.add('hidden');$('locked').classList.remove('hidden')}}catch(e){$('target').textContent='Unavailable'}}
$('faBtn').onclick=()=>tr('fa');$('enBtn').onclick=()=>tr('en');
async function sendOwnerCode(){try{const j=await api('/install/api/send-code');$('verifyBox').classList.remove('hidden');$('sendCode').disabled=true;$('sendCode').textContent=(document.documentElement.lang==='fa'?'کد ارسال شد':'Code sent');alert(j.message)}catch(e){alert(e.message)}}$('sendCode').onclick=sendOwnerCode;$('verifyCode').onclick=async()=>{try{const r=await fetch('/install/api/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({csrf,code:$('ownerCode').value.trim()})});const j=await r.json();if(!r.ok)throw new Error(j.error||'Verification failed');show(2);$('log').textContent='Owner verified. Starting preflight checks...';runChecks()}catch(e){alert(e.message)}};
async function runChecks(){try{const j=await api('/install/api/check');state('dbcheck',j.database.ok,j.database.message);state('botcheck',j.telegram.ok,j.telegram.message);state('modecheck',j.runtime.ok,j.runtime.message);log(j.database.detail);log(j.telegram.detail);log(j.runtime.detail);$('next2').disabled=!(j.database.ok&&j.telegram.ok&&j.runtime.ok)}catch(e){log('ERROR: '+e.message);$('next2').disabled=true}}
$('back2').onclick=()=>show(1);$('next2').onclick=()=>show(3);$('back3').onclick=()=>show(2);
$('runInstall').onclick=async()=>{const b=$('runInstall');b.disabled=true;try{const j=await api('/install/api/run');state('schemaState',true,'READY');state('lockState',true,'LOCKED');$('finalTarget').textContent=j.target;$('cronNotice').textContent=j.notice||'';show(4)}catch(e){state('schemaState',false,'FAILED');log('INSTALL ERROR: '+e.message);b.disabled=false;alert(e.message)}};
tr('fa');init();
</script></body></html>"""

def register_installer(app):
    bp = Blueprint("kok_installer", __name__)

    def is_locked():
        try:
            with connect() as conn:
                row = conn.execute("SELECT value FROM kok_settings WHERE key='kok_installer_completed'").fetchone()
            return bool(row and row.get("value") == "1")
        except Exception:
            return False

    def target():
        if os.getenv("RAILWAY_ENVIRONMENT") or os.getenv("RAILWAY_PROJECT_ID"):
            return "Railway"
        if get_value("PUBLIC_BASE_URL") or os.getenv("CPANEL") or os.getenv("PASSENGER_APP_ENV"):
            return "cPanel / Shared Hosting"
        return "Python hosting"

    def csrf_token():
        if "kok_install_csrf" not in session:
            session["kok_install_csrf"] = secrets.token_urlsafe(32)
        return session["kok_install_csrf"]

    def guarded(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            payload = request.get_json(silent=True) or {}
            supplied = str(payload.get("csrf") or "")
            expected = str(session.get("kok_install_csrf") or "")
            if not expected or not hmac.compare_digest(supplied, expected):
                return jsonify({"error": "Invalid session. Refresh the page and try again."}), 403
            if is_locked():
                return jsonify({"error": "Installer is locked because setup is already complete."}), 423
            return fn(*args, **kwargs)
        return wrapped

    @bp.get("/install/")
    @bp.get("/install")
    def page():
        return render_template_string(PAGE)

    @bp.get("/install/api/status")
    def status():
        s = load()
        cpanel = target().startswith("cPanel")
        base = get_value("PUBLIC_BASE_URL")
        web_ready = (not cpanel) or (base.startswith("https://") and len(get_value("CPANEL_CRON_SECRET")) >= 32)
        return jsonify({
            "csrf": csrf_token(), "locked": is_locked(), "target": target(),
            "targetLabel": target(), "runtime": True,
            "configured": bool(s.token and s.database_url and s.owner_id and len(s.session_secret) >= 32),
            "webReady": web_ready,
        })

    @bp.post("/install/api/send-code")
    def send_code():
        payload = request.get_json(silent=True) or {}
        supplied = str(payload.get("csrf") or "")
        expected = str(session.get("kok_install_csrf") or "")
        if not expected or not hmac.compare_digest(supplied, expected):
            return jsonify({"error": "Invalid session. Refresh the page and try again."}), 403
        if is_locked():
            return jsonify({"error": "Installer is already locked."}), 423
        now = int(time.time())
        window = int(session.get("kok_install_code_window") or 0)
        sends = int(session.get("kok_install_code_sends") or 0)
        if now - window > 900:
            window, sends = now, 0
        if sends >= 3:
            return jsonify({"error": "Too many verification requests. Try again in 15 minutes."}), 429
        try:
            s = load()
            bot = current_app.config.get("KOK_INSTALLER_BOT")
            if bot is None:
                import telebot
                bot = telebot.TeleBot(s.token, parse_mode="HTML", threaded=False)
            code = str(secrets.randbelow(900000) + 100000)
            bot.send_message(s.owner_id, "🔐 <b>کد تأیید نصب شاه شاهان</b>\n\nکد یک‌بارمصرف شما:\n<code>" + code + "</code>\n\nاعتبار: ۵ دقیقه")
            session["kok_install_otp_hash"] = hashlib.sha256((code + s.session_secret).encode("utf-8")).hexdigest()
            session["kok_install_otp_expiry"] = now + 300
            session["kok_install_otp_attempts"] = 0
            session["kok_install_code_window"] = window
            session["kok_install_code_sends"] = sends + 1
            return jsonify({"ok": True, "message": "A one-time code was sent to the owner account."})
        except Exception:
            current_app.logger.exception("Installer owner verification code could not be sent")
            return jsonify({"error": "Could not send verification code. Check bot access and server logs."}), 503

    @bp.post("/install/api/verify")
    def verify_owner():
        payload = request.get_json(silent=True) or {}
        supplied_csrf = str(payload.get("csrf") or "")
        expected_csrf = str(session.get("kok_install_csrf") or "")
        if not expected_csrf or not hmac.compare_digest(supplied_csrf, expected_csrf):
            return jsonify({"error": "Invalid session. Refresh the page and try again."}), 403
        if is_locked():
            return jsonify({"error": "Installer is already locked."}), 423
        now = int(time.time())
        expiry = int(session.get("kok_install_otp_expiry") or 0)
        attempts = int(session.get("kok_install_otp_attempts") or 0)
        if now > expiry or attempts >= 5:
            session.pop("kok_install_otp_hash", None)
            return jsonify({"error": "Verification code expired or too many attempts. Request a new code."}), 401
        code = str(payload.get("code") or "").strip()
        if not code.isdigit() or len(code) != 6:
            return jsonify({"error": "Enter the 6-digit verification code."}), 400
        s = load()
        digest = hashlib.sha256((code + s.session_secret).encode("utf-8")).hexdigest()
        if not hmac.compare_digest(digest, str(session.get("kok_install_otp_hash") or "")):
            session["kok_install_otp_attempts"] = attempts + 1
            return jsonify({"error": "Verification code is incorrect."}), 401
        session["kok_install_verified"] = True
        session.pop("kok_install_otp_hash", None)
        session.pop("kok_install_otp_expiry", None)
        return jsonify({"ok": True})

    @bp.post("/install/api/check")
    @guarded
    def check():
        if not session.get("kok_install_verified"):
            return jsonify({"error": "Verify the project owner before continuing."}), 401
        results = {
            "database": {"ok": False, "message": "FAILED", "detail": "PostgreSQL connection failed."},
            "telegram": {"ok": False, "message": "FAILED", "detail": "Telegram API check failed."},
            "runtime": {"ok": False, "message": "FAILED", "detail": "Runtime configuration incomplete."},
        }
        try:
            s = load()
            with connect() as conn:
                conn.execute("SELECT 1")
            results["database"] = {"ok": True, "message": "CONNECTED", "detail": "PostgreSQL connection successful."}
            import telebot
            bot = current_app.config.get("KOK_INSTALLER_BOT")
            if bot is None:
                bot = telebot.TeleBot(s.token, parse_mode="HTML", threaded=False)
            me = bot.get_me()
            if not me or not getattr(me, "id", None):
                raise RuntimeError("Telegram did not return a valid bot identity.")
            results["telegram"] = {"ok": True, "message": "VALID", "detail": "Telegram Bot API authentication successful."}
            if target().startswith("cPanel"):
                base = (get_value("PUBLIC_BASE_URL")).strip()
                secret = get_value("CPANEL_CRON_SECRET")
                parsed = urlparse(base)
                if parsed.scheme != "https" or not parsed.netloc or len(secret) < 32:
                    raise RuntimeError("cPanel requires HTTPS PUBLIC_BASE_URL and CPANEL_CRON_SECRET (32+ characters).")
                results["runtime"] = {"ok": True, "message": "CONFIGURED", "detail": "cPanel HTTPS and protected Cron configuration are present."}
            else:
                results["runtime"] = {"ok": True, "message": "CONFIGURED", "detail": "Python / Railway runtime is configured; Telegram polling remains the active update mode."}
        except Exception as exc:
            current_app.logger.exception("Installer preflight failed")
            if not results["database"]["ok"]:
                results["database"]["detail"] = type(exc).__name__ + ": configuration or database check failed."
            elif not results["telegram"]["ok"]:
                results["telegram"]["detail"] = type(exc).__name__ + ": Telegram validation failed."
            else:
                results["runtime"]["detail"] = str(exc)
        return jsonify(results)

    @bp.post("/install/api/run")
    @guarded
    def run_install():
        if not session.get("kok_install_verified"):
            return jsonify({"error": "Verify the project owner before continuing."}), 401
        try:
            s = load()
            with connect() as conn:
                conn.execute("SELECT 1")
            import telebot
            bot = current_app.config.get("KOK_INSTALLER_BOT")
            if bot is None:
                bot = telebot.TeleBot(s.token, parse_mode="HTML", threaded=False)
            bot.get_me()
            if target().startswith("cPanel"):
                base = get_value("PUBLIC_BASE_URL")
                secret = get_value("CPANEL_CRON_SECRET")
                parsed = urlparse(base)
                if parsed.scheme != "https" or not parsed.netloc or len(secret) < 32:
                    raise RuntimeError("Set valid HTTPS PUBLIC_BASE_URL and CPANEL_CRON_SECRET (32+ characters).")
            initialize()
            with connect() as conn:
                conn.execute(
                    "INSERT INTO kok_settings(key,value) VALUES('kok_installer_completed','1') "
                    "ON CONFLICT(key) DO UPDATE SET value='1'"
                )
                conn.execute(
                    "INSERT INTO kok_audit(actor,action,detail) VALUES(%s,'installer.completed',%s::jsonb)",
                    (s.owner_id, '{"source":"web-installer","mode":"guided"}'),
                )
            if target().startswith("cPanel"):
                cron_script = Path(__file__).resolve().parents[1] / "cpanel_cron.py"
                cron_command = f"{sys.executable} {cron_script}"
                notice = (
                    "در cPanel یک Cron Job با اجرای هر دقیقه بساز و دستور زیر را عیناً قرار بده:\\n"
                    + cron_command
                )
            else:
                notice = "Keep Railway Variables configured and verify a successful deployment. Railway continues to use polling."
            return jsonify({"ok": True, "target": target(), "notice": notice})
        except Exception as exc:
            current_app.logger.exception("Guided installer failed")
            return jsonify({"error": type(exc).__name__ + ": installation failed. Check server logs."}), 500

    app.register_blueprint(bp)
