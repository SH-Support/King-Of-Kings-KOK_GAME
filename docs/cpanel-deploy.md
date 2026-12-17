# نصب و به‌روزرسانی روی هاست cPanel

این روش برای هاست اشتراکی دارای **Setup Python App**، Python 3.11، Passenger و Cron Jobs طراحی شده است. در این حالت Passenger پنل و Webhook تلگرام را سرو می‌کند و Cron کارهای اقتصاد و جنگ را به‌صورت کوتاه و زمان‌بندی‌شده اجرا می‌کند.

## نصب‌کننده تحت وب

پس از استقرار سورس و راه‌اندازی Passenger، مسیر `https://YOUR-DOMAIN/install/` را باز کنید. نصب‌کننده کد تأیید را به مدیر اصلی تلگرام می‌فرستد، اتصال دیتابیس و توکن را بررسی می‌کند و سپس ساختار دیتابیس را به‌صورت امن آماده می‌کند. جزئیات در [راهنمای نصب‌کننده وب](web-installer.md) آمده است.

## ۱. تنظیم برنامه Python

در cPanel یک برنامه Python 3.11 بسازید و ریشه آن را روی پوشه پروژه قرار دهید. وابستگی‌ها را با ترمینال نصب کنید:

```bash
cd ~/king-of-kings
source ~/virtualenv/king-of-kings/3.11/bin/activate
pip install -r requirements.txt
```

نام پوشه و مسیر virtualenv را مطابق برنامه خودتان تنظیم کنید.

## ۲. متغیرهای محیطی

در صفحه **Setup Python App** این متغیرها را تنظیم کنید:

- `BOT_TOKEN`: توکن ربات
- `OWNER_TELEGRAM_ID`: شناسه عددی مالک
- `DATABASE_URL`: نشانی PostgreSQL
- `WEB_ADMIN_SESSION_SECRET`: کلید تصادفی حداقل ۳۲ نویسه
- `DATABASE_SSL=false`: برای دیتابیس محلی هاست، در صورتی که SSL پشتیبانی نمی‌شود
- `PUBLIC_BASE_URL`: آدرس عمومی HTTPS، مانند `https://your-domain.example`
- `CPANEL_CRON_SECRET`: یک کلید تصادفی مستقل و طولانی

برای ساخت کلیدهای تصادفی می‌توانید در Terminal اجرا کنید:

```bash
openssl rand -hex 32
```

خروجی را مستقیماً در فیلد متغیر مربوطه قرار دهید؛ کلیدها را در GitHub یا پیام عمومی منتشر نکنید.

## ۳. آماده‌سازی دیتابیس و راه‌اندازی

اگر دیتابیس هنوز آماده نشده است، پس از تنظیم متغیرها، preflight پروژه را با همان virtualenv اجرا کنید:

```bash
cd ~/king-of-kings
source ~/virtualenv/king-of-kings/3.11/bin/activate
python cpanel_setup.py
```

پس از موفقیت، به **Setup Python App** برگردید و برنامه را Restart کنید. آدرس `PUBLIC_BASE_URL` باید HTTPS معتبر داشته باشد؛ Passenger هنگام شروع، Webhook تلگرام را روی مسیر زیر ثبت می‌کند:

```
https://your-domain.example/telegram/webhook
```

مسیر `/health` برای بررسی در دسترس بودن برنامه است.

**مهم:** برای یک توکن ربات، فقط یک روش دریافت به‌روزرسانی فعال باشد. وقتی Webhook هاست را فعال می‌کنید، نمونه‌های قبلی Polling همان ربات را در Railway یا سرورهای دیگر متوقف کنید.

## ۴. تنظیم Cron

در cPanel وارد **Cron Jobs** شوید و یک کار جدید با اجرای هر دقیقه بسازید:

- Minute: `*`
- Hour: `*`
- Day: `*`
- Month: `*`
- Weekday: `*`

فرمان زیر را وارد کنید و مقدار `YOUR_CRON_SECRET` را با همان مقدار `CPANEL_CRON_SECRET` که در متغیرهای برنامه ثبت کرده‌اید جایگزین کنید:

```bash
curl -fsS -X POST -H 'X-KOK-Cron-Key: YOUR_CRON_SECRET' https://your-domain.example/internal/cron >/dev/null 2>&1
```

این درخواست فقط با کلید محرمانه پذیرفته می‌شود. قفل PostgreSQL از اجرای هم‌زمان چند نوبت Cron جلوگیری می‌کند. اگر هاست شما حداقل فاصله اجرای Cron را بیشتر از یک دقیقه تعیین کرده است، همان محدودیت میزبان را رعایت کنید.

## ۵. به‌روزرسانی سورس از آخرین نسخه

برای اولین اجرا، اگر فایل‌های به‌روزرسانی هنوز روی هاست نیستند، آن‌ها را مستقیماً از مخزن رسمی دریافت کنید:

```bash
cd ~/king-of-kings
curl -fsSL https://raw.githubusercontent.com/SH-Support/King-Of-Kings-KOK_GAME/main/update_cpanel.py -o update_cpanel.py
curl -fsSL https://raw.githubusercontent.com/SH-Support/King-Of-Kings-KOK_GAME/main/update_cpanel.sh -o update_cpanel.sh
bash update_cpanel.sh
```

در دفعات بعد، فقط همین فرمان کافی است:

```bash
cd ~/king-of-kings
bash update_cpanel.sh
```

اسکریپت آخرین commit شاخه `main` مخزن رسمی را دریافت می‌کند، فایل‌های سورس را به‌روزرسانی می‌کند، وابستگی‌های `requirements.txt` را نصب می‌کند و Passenger را با `tmp/restart.txt` برای راه‌اندازی مجدد علامت می‌زند.

این اسکریپت فایل‌های تنظیمات محرمانه، فایل‌های لاگ، پوشه‌های بکاپ و داده‌های دیتابیس را جایگزین نمی‌کند. نسخه قبلی فایل‌های سورس که تغییر کرده‌اند در پوشه `.update-backups/` نگهداری می‌شود. با این حال، پیش از هر به‌روزرسانی مهم، از PostgreSQL بکاپ مستقل بگیرید.

اگر فرمان `bash update_cpanel.sh` به‌دلیل مسیر Python خطا داد، ابتدا virtualenv برنامه را فعال کنید و سپس دوباره اجرا کنید:

```bash
source ~/virtualenv/king-of-kings/3.11/bin/activate
python update_cpanel.py
```

## نکات مهم

- این روش به Cron Jobs و پشتیبانی هاست از درخواست HTTPS خروجی نیاز دارد.
- اجرای موفق اسکریپت به‌روزرسانی، به معنی تست زنده تمام قابلیت‌های ربات نیست؛ پس از به‌روزرسانی، `/health` و سپس فرمان `/start` ربات را بررسی کنید.
- اگر Webhook ثبت نشد، ابتدا مقدار `PUBLIC_BASE_URL`، اعتبار گواهی HTTPS و لاگ Passenger را بررسی کنید.
- هرگز دو نمونه Polling یا یک Polling و یک Webhook را هم‌زمان برای یک توکن اجرا نکنید.
