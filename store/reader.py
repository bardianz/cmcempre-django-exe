from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

from django.conf import settings

from .models import file_extension

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.avif'}
ARCHIVE_EXTENSIONS = {'.cbz', '.zip', '.cbr'}
PDF_EXTENSIONS = {'.pdf'}
SOURCE_EXTENSIONS = ARCHIVE_EXTENSIONS | PDF_EXTENSIONS

MAX_PAGES = 2000
MAX_UNCOMPRESSED = 2 * 1024 * 1024 * 1024
MAX_DOWNLOAD_BYTES = 1024 * 1024 * 1024
DOWNLOAD_TIMEOUT = 120
DOWNLOAD_CHUNK = 1024 * 256


class ReaderError(Exception):
    pass


def _natural_key(value):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r'(\d+)', value)]


def _safe_relative(name):
    parts = []
    for part in PurePosixPath(str(name).replace('\\', '/')).parts:
        if part in ('', '.', '/', '..'):
            continue
        parts.append(part)
    return Path(*parts) if parts else None


def _cache_dir(path):
    stat = path.stat()
    token = f'{path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}'.encode('utf-8')
    digest = hashlib.sha1(token).hexdigest()[:24]
    return Path(settings.MEDIA_ROOT) / 'reader_cache' / digest


def _extract_zip(path, raw_dir):
    with zipfile.ZipFile(path) as archive:
        infos = [item for item in archive.infolist() if not item.is_dir()]
        if len(infos) > MAX_PAGES:
            raise ReaderError('تعداد صفحات این فایل بیش از حد مجاز است.')
        total = 0
        for item in infos:
            relative = _safe_relative(item.filename)
            if relative is None or relative.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            total += item.file_size
            if total > MAX_UNCOMPRESSED:
                raise ReaderError('حجم استخراج‌شده این فایل بیش از حد مجاز است.')
            target = raw_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(item) as source, open(target, 'wb') as destination:
                shutil.copyfileobj(source, destination)


def _extract_rar(path, raw_dir):
    try:
        import rarfile
    except ImportError:
        rarfile = None

    if rarfile is not None:
        try:
            with rarfile.RarFile(path) as archive:
                members = [item for item in archive.infolist() if not item.is_dir()]
                if len(members) > MAX_PAGES:
                    raise ReaderError('تعداد صفحات این فایل بیش از حد مجاز است.')
                total = 0
                for item in members:
                    relative = _safe_relative(item.filename)
                    if relative is None or relative.suffix.lower() not in IMAGE_EXTENSIONS:
                        continue
                    total += item.file_size
                    if total > MAX_UNCOMPRESSED:
                        raise ReaderError('حجم استخراج‌شده این فایل بیش از حد مجاز است.')
                    target = raw_dir / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(item) as source, open(target, 'wb') as destination:
                        shutil.copyfileobj(source, destination)
                return
        except ReaderError:
            raise
        except Exception:
            pass

    # CBR needs an external RAR extractor. bsdtar (Windows tar), 7z and unrar are tried.
    candidates = [
        ('tar', ['-xf', str(path), '-C', str(raw_dir)]),
        ('bsdtar', ['-xf', str(path), '-C', str(raw_dir)]),
        ('7z', ['x', '-y', f'-o{raw_dir}', str(path)]),
        ('unrar', ['x', '-o+', str(path), str(raw_dir) + '/']),
    ]
    for executable, arguments in candidates:
        resolved = shutil.which(executable)
        if not resolved:
            continue
        result = subprocess.run(
            [resolved, *arguments], capture_output=True, text=True, timeout=180,
        )
        if result.returncode == 0:
            return

    raise ReaderError(
        'برای خواندن فایل‌های CBR باید 7-Zip یا WinRAR روی سیستم نصب باشد. '
        'در صورت امکان فایل را به CBZ تبدیل کنید.'
    )


def _remote_cache_path(url):
    extension = file_extension(url)
    if f'.{extension}' not in SOURCE_EXTENSIONS:
        raise ReaderError('لینک باید به فایل CBR، CBZ، ZIP یا PDF اشاره کند.')
    digest = hashlib.sha1(url.encode('utf-8')).hexdigest()[:24]
    folder = Path(settings.MEDIA_ROOT) / 'reader_cache' / 'sources'
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f'{digest}.{extension}'


def _download_remote(url):
    """Download an admin-provided source into the private cache and return its local path."""
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise ReaderError('لینک مطالعه معتبر نیست؛ فقط آدرس‌های http یا https پذیرفته می‌شوند.')

    target = _remote_cache_path(url)
    if target.exists() and target.stat().st_size > 0:
        return target

    part = target.with_name(target.name + '.part')
    request = urllib.request.Request(
        url, headers={'User-Agent': 'ComicEmpireReader/1.0', 'Accept': '*/*'},
    )
    try:
        with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT) as response:
            final = urlparse(response.geturl())
            if final.scheme not in ('http', 'https'):
                raise ReaderError('لینک مطالعه به آدرس نامعتبر هدایت شد.')
            content_type = (response.headers.get('Content-Type') or '').split(';', 1)[0].strip().lower()
            if content_type in ('text/html', 'application/xhtml+xml'):
                raise ReaderError('لینک مطالعه به یک صفحه وب اشاره می‌کند، نه فایل کامیک.')
            length = response.headers.get('Content-Length')
            if length and length.isdigit() and int(length) > MAX_DOWNLOAD_BYTES:
                raise ReaderError('حجم فایل این کامیک بیش از حد مجاز است.')
            written = 0
            with open(part, 'wb') as destination:
                while True:
                    chunk = response.read(DOWNLOAD_CHUNK)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > MAX_DOWNLOAD_BYTES:
                        raise ReaderError('حجم فایل این کامیک بیش از حد مجاز است.')
                    destination.write(chunk)
        if written == 0:
            raise ReaderError('فایل دریافتی خالی است.')
        part.replace(target)
    except ReaderError:
        part.unlink(missing_ok=True)
        raise
    except Exception as exc:
        part.unlink(missing_ok=True)
        raise ReaderError('دریافت فایل از لینک مطالعه ناموفق بود. اتصال لینک را بررسی کنید.') from exc
    return target


def prepare_source(file_field=None, download_url=''):
    """Return a dict describing how a comic/episode source can be read.

    ``download_url`` is fetched and cached server-side; it is never returned to the client.
    The legacy ``file_field`` is used only when no URL is stored.
    """
    download_url = (download_url or '').strip()
    error_message = 'برای این کامیک لینک مطالعه ثبت نشده است.'

    if download_url:
        path = _download_remote(download_url)
    elif file_field:
        try:
            path = Path(file_field.path)
        except (ValueError, NotImplementedError) as exc:
            raise ReaderError('فایل این کامیک در دسترس نیست.') from exc
        if not path.exists():
            raise ReaderError('فایل این کامیک روی سرور پیدا نشد.')
    else:
        raise ReaderError(error_message)

    extension = path.suffix.lower()
    if extension in PDF_EXTENSIONS:
        return {'mode': 'pdf', 'path': path, 'pages': [], 'page_count': 0}

    if extension not in ARCHIVE_EXTENSIONS:
        raise ReaderError('فرمت این فایل پشتیبانی نمی‌شود. فرمت‌های مجاز: CBR، CBZ، ZIP و PDF.')

    cache_dir = _cache_dir(path)
    manifest = cache_dir / 'pages.json'
    if manifest.exists():
        try:
            pages = json.loads(manifest.read_text(encoding='utf-8'))
            if pages and all((cache_dir / 'pages' / item['file']).exists() for item in pages):
                return {
                    'mode': 'archive', 'path': path, 'cache_dir': cache_dir,
                    'pages': pages, 'page_count': len(pages),
                }
        except (OSError, ValueError, KeyError):
            pass

    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)
    raw_dir = cache_dir / 'raw'
    pages_dir = cache_dir / 'pages'
    raw_dir.mkdir(parents=True, exist_ok=True)
    pages_dir.mkdir(parents=True, exist_ok=True)

    if extension in ('.cbz', '.zip'):
        _extract_zip(path, raw_dir)
    else:
        _extract_rar(path, raw_dir)

    images = [
        item for item in raw_dir.rglob('*')
        if item.is_file() and item.suffix.lower() in IMAGE_EXTENSIONS
    ]
    images.sort(key=lambda item: _natural_key(str(item.relative_to(raw_dir))))
    if not images:
        shutil.rmtree(cache_dir, ignore_errors=True)
        raise ReaderError('تصویری داخل این فایل پیدا نشد.')
    if len(images) > MAX_PAGES:
        shutil.rmtree(cache_dir, ignore_errors=True)
        raise ReaderError('تعداد صفحات این فایل بیش از حد مجاز است.')

    pages = []
    for index, image in enumerate(images, start=1):
        target_name = f'{index:04d}{image.suffix.lower()}'
        shutil.copyfile(image, pages_dir / target_name)
        pages.append({
            'file': target_name,
            'name': str(image.relative_to(raw_dir)),
        })
    manifest.write_text(json.dumps(pages, ensure_ascii=False), encoding='utf-8')
    shutil.rmtree(raw_dir, ignore_errors=True)
    return {
        'mode': 'archive', 'path': path, 'cache_dir': cache_dir,
        'pages': pages, 'page_count': len(pages),
    }
