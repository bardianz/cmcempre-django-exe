# Comic Empire Desktop (Windows x64)

این نسخه، پروژه Django موجود را با PyInstaller به یک فایل اجرایی ویندوزی تبدیل می‌کند.

## رفتار برنامه
- اجرای سرور محلی با Waitress روی `127.0.0.1` و پورت آزاد
- باز شدن خودکار مرورگر پس از آماده شدن سرور
- اجرای migrationها در شروع برنامه
- حفظ دیتابیس و فایل‌های Media در `%LOCALAPPDATA%\ComicEmpire`
- رابط گرافیکی کوچک برای وضعیت، باز کردن سایت و توقف سرور

## مسیر داده‌های کاربر
`%LOCALAPPDATA%\ComicEmpire\data\db.sqlite3`
`%LOCALAPPDATA%\ComicEmpire\media`
`%LOCALAPPDATA%\ComicEmpire\logs\app.log`

در اولین اجرا، دیتابیس و Media اولیه همراه پروژه به مسیر کاربر کپی می‌شوند. اجرای بعدی داده‌های موجود را بازنویسی نمی‌کند.

## Build محلی روی Windows
نیازمند Python 3.12 x64 فقط روی سیستم Build است؛ کارفرما به Python نیاز ندارد.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:DJANGO_SECRET_KEY='build-placeholder'
$env:DJANGO_DB_PATH="$env:TEMP\comic-empire-build.sqlite3"
$env:DJANGO_MEDIA_ROOT="$PWD\media"
$env:DJANGO_STATIC_DIR="$PWD\static"
$env:DJANGO_STATIC_ROOT="$PWD\staticfiles"
python manage.py collectstatic --noinput
pyinstaller --clean --noconfirm ComicEmpire.spec
```

خروجی: `dist\ComicEmpire.exe`

## GitHub Actions
فایل `.github/workflows/build.yml` با اجرای دستی یا push روی main/master فایل EXE را به‌صورت Artifact می‌سازد. برای انتشار در Releases یک tag مانند `v1.0.0` ایجاد و push کنید:

```bash
git tag v1.0.0
git push origin v1.0.0
```

## نکات استقرار
- این برنامه برای اجرای محلی تک‌کاربره طراحی شده است؛ SQLite برای چندین کاربر هم‌زمان روی شبکه مناسب نیست.
- آدرس سرور فقط روی loopback bind می‌شود و از شبکه محلی قابل دسترسی نیست.
- درگاه Zibal و هر سرویس بیرونی طبیعتاً به اینترنت نیاز دارد.
- استخراج فایل‌های RAR ممکن است به ابزار استخراج سازگار مانند 7-Zip نیاز داشته باشد؛ این ابزار در این نسخه به‌صورت خودکار همراه EXE قرار نگرفته است.
- فایل EXE هنوز امضای دیجیتال Authenticode ندارد؛ ویندوز ممکن است در اولین اجرا هشدار ناشر ناشناس نشان دهد.
- فایل `db.sqlite3` اولیه و محتوای `media` حفظ شده‌اند؛ پوشه‌های `venv` و `media/_cdp-profile3` در آرشیو ورودی وجود نداشتند/حذف شده‌اند.

## ساختار
- `launcher/main.py`: رابط اجرا و مدیریت سرور
- `ComicEmpire.spec`: تنظیمات PyInstaller
- `.github/workflows/build.yml`: ساخت و انتشار خودکار
