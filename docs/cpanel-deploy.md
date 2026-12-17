# نصب و به‌روزرسانی روی cPanel با ریشه public_html

این روش برای هاست اشتراکی دارای **Setup Python App**، Python 3.11، Passenger، PostgreSQL و Cron Jobs طراحی شده است. در این چیدمان، ریشه دامنه و ریشه برنامه Python هر دو روی `public_html` قرار می‌گیرند؛ بنابراین آدرس نصب‌کننده مستقیماً `https://YOUR-DOMAIN/install/` خواهد بود.

## ۱. استخراج ZIP و انتقال امن سورس به public_html

فایل ZIP شاخه `main` را در `public_html` استخراج کنید. ابتدا پوشه‌ای مانند `King-Of-Kings-KOK_GAME-main` ساخته می‌شود. سپس از Terminal اجرا کنید:

```bash
cd ~/public_html/King-Of-Kings-KOK_GAME-main
python3 prepare_cpanel_public_html.py
```

این اسکریپت فایل‌های پروژه را به ریشه `public_html` کپی می‌کند، فایل‌های هم‌نام قبلی را بیرون از web root در `~/.kok-public-html-backups/` پشتیبان می‌گیرد و فایل‌های محرمانه، `.htaccess` موجود و تنظیمات Passenger را بازنویسی نمی‌کند. پوشه استخراج‌شده را فعلاً حذف نکنید.

## ۲. ساخت Python App روی public_html

در cPanel وارد **Setup Python App** شوید و برنامه را با این مشخصات بسازید یا تنظیم کنید:

- Python version: `3.11`
- Application root: `public_html`
- Application URL: دامنه موردنظر با مسیر `/` (ریشه دامنه)
- Startup file: `passenger_wsgi.py`
- Entry point: `application`

همچنین در بخش **Domains** بررسی کنید Document Root دامنه روی `public_html` باشد.

**مهم:** فایل `.htaccess` مربوط به Passenger را خود cPanel هنگام ساخت Python App مدیریت/ایجاد می‌کند. فایل `.htaccess` را با نمونه‌های PHP یا فایل Mirza جایگزین نکنید؛ آن قواعد بازنویسی برای برنامه PHP میرزا هستند و جایگزین تنظیمات Passenger نیستند.

## ۳. نصب وابستگی‌ها

بعد از ساخت برنامه، cPanel مسیر virtualenv را در صفحه Setup Python App نمایش می‌دهد. از همان مسیر استفاده کنید. نمونه متداول برای Application root برابر `public_html`:

```bash
source ~/virtualenv/public_html/3.11/bin/activate
cd ~/public_html
python -m pip install --upgrade pip
pip install -r requirements.txt
```

اگر نام یا مسیر virtualenv در cPanel متفاوت بود، دقیقاً همان مسیر نمایش‌داده‌شده در صفحه را جایگزین کنید.

## ۴. متغیرهای محیطی

در صفحه **Setup Python App** این متغیرها را تنظیم کنید:

- `BOT_TOKEN`: توکن ربات
- `OWNER_TELEGRAM_ID`: شناسه عددی مالک
- `DATABASE_URL`: نشانی PostgreSQL
- `WEB_ADMIN_SESSION_SECRET`: کلید تصادفی حداقل ۳۲ نویسه
- `DATABASE_SSL=false`: اگر دیتابیس محلی هاست SSL پشتیبانی نمی‌کند
- `PUBLIC_BASE_URL`: آدرس عمومی HTTPS، مانند `https://your-domain.example`
- `CPANEL_CRON_SECRET`: کلید تصادفی مستقل و طولانی

برای تولید کلیدهای تصادفی در Terminal:

```bash
openssl rand -hex 32
```

کلیدها را فقط در Environment Variables خود cPanel قرار دهید و در چت یا GitHub ارسال نکنید.

## ۵. آماده‌سازی دیتابیس و راه‌اندازی

با فعال بودن virtualenv برنامه:

```bash
cd ~/public_html
python cpanel_setup.py
```

پس از موفقیت، در **Setup Python App** روی **RESTART** بزنید. Passenger فایل `passenger_wsgi.py` را از ریشه `public_html` اجرا می‌کند و Webhook تلگرام را روی مسیر زیر ثبت می‌کند:

```
https://your-domain.example/telegram/webhook
```

مسیر سلامت برنامه `/health` است و نصب‌کننده وب در `/install/` قرار دارد.

**مهم:** برای یک توکن ربات، فقط یک روش دریافت به‌روزرسانی فعال باشد. وقتی Webhook هاست را فعال می‌کنید، نمونه‌های قبلی Polling همان ربات را در Railway یا سرورهای دیگر متوقف کنید.

## ۶. تنظیم Cron

در cPanel وارد **Cron Jobs** شوید و یک کار جدید با اجرای هر دقیقه بسازید:

- Minute: `*`
- Hour: `*`
- Day: `*`
- Month: `*`
- Weekday: `*`

فرمان زیر را وارد کنید و مقدار نمونه را با همان مقدار `CPANEL_CRON_SECRET` تنظیم‌شده در Environment Variables جایگزین کنید:

```bash
curl -fsS -X POST -H 'X-KOK-Cron-Key: YOUR_CRON_SECRET' https://your-domain.example/internal/cron >/dev/null 2>&1
```

این درخواست فقط با کلید محرمانه پذیرفته می‌شود. قفل PostgreSQL از اجرای هم‌زمان چند نوبت Cron جلوگیری می‌کند.

## ۷. به‌روزرسانی سورس

از این پس updater را از ریشه برنامه اجرا کنید:

```bash
cd ~/public_html
bash update_cpanel.sh
```

اسکریپت آخرین commit شاخه `main` را دریافت می‌کند، فایل‌های سورس را به‌روزرسانی می‌کند، وابستگی‌های `requirements.txt` را نصب می‌کند و Passenger را با `tmp/restart.txt` برای راه‌اندازی مجدد علامت می‌زند. فایل‌های محرمانه، `.htaccess`، لاگ‌ها و داده‌های دیتابیس حفظ می‌شوند.

## نکات مهم

- اگر `/install/` هنوز ۴۰۴ می‌دهد، ابتدا مطمئن شوید Python App با Application root برابر `public_html` و Application URL برابر ریشه دامنه ساخته شده است.
- کپی سورس یا موفقیت updater به‌تنهایی به معنی تست زنده ربات نیست؛ پس از راه‌اندازی، `/health` و سپس `/start` ربات را بررسی کنید.
- پیش از به‌روزرسانی مهم، از PostgreSQL بکاپ مستقل بگیرید.
