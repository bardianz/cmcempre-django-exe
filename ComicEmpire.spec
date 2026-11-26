# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
root = Path(SPECPATH)
datas = [
    (str(root / "comic_empire"), "comic_empire"),
    (str(root / "store"), "store"),
    (str(root / "templates"), "templates"),
    (str(root / "static"), "static"),
    (str(root / "media"), "media"),
    (str(root / "db.sqlite3"), "."),
]
hidden = [
    "django.template.backends.django", "django.contrib.admin",
    "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages",
    "django.contrib.staticfiles", "PIL._tkinter_finder",
    "waitress", "whitenoise.middleware", "rarfile",
]
a = Analysis(["launcher/main.py"], pathex=[str(root)], binaries=[], datas=datas,
             hiddenimports=hidden, hookspath=[], hooksconfig={}, runtime_hooks=[],
             excludes=["pytest", "IPython", "notebook"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="ComicEmpire",
          debug=False, bootloader_ignore_signals=False, strip=False,
          upx=False, console=False, disable_windowed_traceback=False,
          target_arch="x86_64", codesign_identity=None, entitlements_file=None)
