# نصب شاه شاهان روی cPanel با نصب‌کننده وب

این روش برای هاست دارای Setup Python App، Python 3.11، Passenger و PostgreSQL است. ریشه برنامه Passenger باید خارج از `public_html` باشد؛ بعضی میزبان‌ها انتخاب `public_html` را به‌عنوان Application root ممنوع می‌کنند.

## ۱. فایل‌های پروژه

ZIP شاخه `main` را داخل `public_html` استخراج کن. پوشه سورس نمونه:

```
~/public_html/King-Of-Kings-KOK_GAME-main
```

فایل‌های سورس را حذف یا به پوشه دیگری منتقل نکن.

## ۲. ساخت Python App

در cPanel > Setup Python App:

- Python version: `3.11`
- Application root: `kok_game`  (داخل Home و بیرون public_html)
- Application URL: دامنه اصلی با مسیر `/`
- Startup file: `passenger_wsgi.py`
- Entry point: `application`

پس از ایجاد برنامه، مسیر virtualenv نمایش داده می‌شود. در این راهنما مسیر نمونه آن `~/virtualenv/kok_game/3.11` است.

## ۳. اتصال Passenger به سورس

فایل `~/kok_game/passenger_wsgi.py` باید wrapper زیر را داشته باشد. اگر نام پوشه استخراج‌شده متفاوت است، فقط مقدار `PROJECT` را مطابق مسیر واقعی تغییر بده:

```python
import imp
import os
import sys

PROJECT = os.path.expanduser("~/public_html/King-Of-Kings-KOK_GAME-main")
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

ENTRY = os.path.join(PROJECT, "passenger_wsgi.py")
wsgi = imp.load_source("kok_project_wsgi", ENTRY)
application = wsgi.application
```

فایل `.htaccess` مدیریت‌شده توسط CloudLinux/Passenger را با نسخه PHP جایگزین نکن. Application root را هم روی `public_html` قرار نده.

## ۴. نصب وابستگی‌ها

از مسیر واقعی virtualenv نمایش‌داده‌شده در cPanel استفاده کن:

```bash
cd ~/public_html/King-Of-Kings-KOK_GAME-main
~/virtualenv/kok_game/3.11/bin/python -m pip install --upgrade pip
~/virtualenv/kok_game/3.11/bin/python -m pip install -r requirements.txt
```

## ۵. راه‌اندازی از طریق وب

پس از Restart اولیه، کلید یک‌بارۀ نصب را از فایل خصوصی دریافت کن:

```bash
cat ~/.kok_game/install.key
```

این کلید را فقط در فرم نصب‌کننده وارد کن؛ آن را برای کسی ارسال نکن. بعد از تأیید موفق، کلید نصب حذف می‌شود.

هیچ‌کدام از متغیرهای `BOT_TOKEN`، `DATABASE_URL`، `OWNER_TELEGRAM_ID` یا کلیدهای امنیتی را لازم نیست دستی در Environment Variables وارد کنی.

1. برنامه Python را Restart کن.
2. آدرس `https://YOUR-DOMAIN/install/` را باز کن.
3. توکن ربات، شناسه عددی مدیر و آدرس PostgreSQL را در فرم نصب‌کننده وارد کن.
4. حالت SSL دیتابیس را انتخاب کن. برای PostgreSQL محلی که SSL ندارد، گزینه «غیرفعال» را انتخاب کن.
5. نصب‌کننده اتصال دیتابیس و Telegram Bot API را بررسی می‌کند و کد یک‌بارمصرف به مدیر می‌فرستد.
6. کد را وارد و تنظیمات را تأیید کن.

تنظیمات در فایل خصوصی `~/.kok_game/config.json` با دسترسی محدود ذخیره می‌شوند؛ این مسیر خارج از `public_html` است. کلید نشست و کلید Cron خودکار تولید می‌شوند. آدرس HTTPS از درخواست نصب‌کننده تشخیص داده می‌شود. پس از ذخیره، Passenger برای بارگذاری تنظیمات جدید Restart می‌شود.

اگر صفحه اعلام کرد Restart لازم است، در Setup Python App یک بار Restart را بزن و دوباره `/install/` را باز کن. بعد از پیکربندی اولیه، نصب‌کننده اصلی و پنل مدیریت در دسترس خواهند بود.

## ۶. Cron

در پایان نصب، خود نصب‌کننده دستور آماده اجرای `cpanel_cron.py` را نمایش می‌دهد. آن دستور را در cPanel > Cron Jobs با زمان‌بندی هر دقیقه ثبت کن. این اسکریپت همان فایل پیکربندی خصوصی را می‌خواند و نیازی به قراردادن توکن یا رمز دیتابیس در دستور Cron ندارد.

## ۷. بررسی اجرا

- نصب‌کننده: `/install/`
- سلامت برنامه: `/health`
- Webhook تلگرام: `/telegram/webhook`

برای یک توکن ربات فقط یک روش دریافت آپدیت فعال باشد. اگر Webhook این هاست فعال است، نمونه‌های Polling همان ربات را در Railway یا سرورهای دیگر متوقف کن.

## ۸. به‌روزرسانی

اسکریپت `update_cpanel.sh` یا `update_cpanel.py` را از مسیر سورس اجرا کن. پیش از به‌روزرسانی مهم، از دیتابیس نسخه پشتیبان بگیر. فایل خصوصی `~/.kok_game/config.json` نباید داخل ZIP یا مخزن Git قرار بگیرد.
