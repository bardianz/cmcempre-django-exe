from __future__ import annotations
import os, sys, shutil, threading, time, socket, webbrowser, logging
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

APP_NAME = "Comic Empire"
URL_HOST = "127.0.0.1"
BASE_URL = "http://127.0.0.1"

def resource_dir() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))

def user_dir() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return base / "ComicEmpire"

def prepare_storage():
    bundled = resource_dir()
    data = user_dir()
    (data / "data").mkdir(parents=True, exist_ok=True)
    (data / "media").mkdir(parents=True, exist_ok=True)
    (data / "logs").mkdir(parents=True, exist_ok=True)
    db = data / "data" / "db.sqlite3"
    initial_db = bundled / "db.sqlite3"
    if not db.exists() and initial_db.exists():
        shutil.copy2(initial_db, db)
    # Copy initial media only on first run; subsequent runs never overwrite customer uploads.
    marker = data / ".initial_media_copied"
    source_media = bundled / "media"
    if not marker.exists() and source_media.exists():
        for item in source_media.iterdir():
            target = data / "media" / item.name
            if item.is_dir():
                if not target.exists(): shutil.copytree(item, target)
            elif not target.exists():
                shutil.copy2(item, target)
        marker.write_text("ok", encoding="utf-8")
    log_path = data / "logs" / "app.log"
    logging.basicConfig(filename=log_path, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", encoding="utf-8")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "comic_empire.settings")
    os.environ["DJANGO_DB_PATH"] = str(db)
    os.environ["DJANGO_MEDIA_ROOT"] = str(data / "media")
    os.environ["DJANGO_STATIC_DIR"] = str(bundled / "static")
    os.environ["DJANGO_STATIC_ROOT"] = str(bundled / "staticfiles")
    os.environ["DJANGO_DEBUG"] = "0"
    os.environ["DJANGO_ALLOWED_HOSTS"] = "127.0.0.1,localhost"
    os.environ.setdefault("DJANGO_SECRET_KEY", "comic-empire-local-desktop-runtime-key-change-for-production")
    return data

def free_port():
    with socket.socket() as s:
        s.bind((URL_HOST, 0))
        return s.getsockname()[1]

class Launcher:
    def __init__(self, root):
        self.root = root
        self.server = None
        self.port = free_port()
        self.url = f"{BASE_URL}:{self.port}/"
        self.ready = False
        self.root.title("Comic Empire")
        self.root.geometry("440x300")
        self.root.minsize(400, 270)
        self.root.configure(bg="#101827")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        tk.Label(root, text="COMIC EMPIRE", font=("Segoe UI", 19, "bold"),
                 fg="#ffffff", bg="#101827").pack(pady=(24, 4))
        tk.Label(root, text="Django Desktop Launcher", font=("Segoe UI", 9),
                 fg="#9fb0c7", bg="#101827").pack()
        self.status = tk.Label(root, text="در حال آماده‌سازی برنامه...", font=("Segoe UI", 10),
                               fg="#f4c76b", bg="#101827")
        self.status.pack(pady=(24, 8))
        self.url_label = tk.Label(root, text=self.url, font=("Segoe UI", 9),
                                  fg="#8bbcff", bg="#101827")
        self.url_label.pack(pady=4)
        self.open_btn = tk.Button(root, text="باز کردن وب‌سایت", command=self.open_site,
                                  state="disabled", bg="#2563eb", fg="white",
                                  activebackground="#1d4ed8", relief="flat", padx=18, pady=9)
        self.open_btn.pack(pady=14)
        self.stop_btn = tk.Button(root, text="توقف و خروج", command=self.close,
                                  bg="#263449", fg="white", relief="flat", padx=18, pady=8)
        self.stop_btn.pack()
        tk.Label(root, text="اطلاعات و دیتابیس در پوشه کاربری ویندوز نگهداری می‌شوند.",
                 font=("Segoe UI", 8), fg="#8292a8", bg="#101827").pack(side="bottom", pady=14)
        threading.Thread(target=self.start_server, daemon=True).start()

    def start_server(self):
        try:
            os.chdir(resource_dir())
            import django
            django.setup()
            from django.core.management import call_command
            call_command("migrate", interactive=False, verbosity=0)
            call_command("collectstatic", interactive=False, verbosity=0, clear=False)
            from django.core.wsgi import get_wsgi_application
            from waitress import create_server
            app = get_wsgi_application()
            self.server = create_server(app, host=URL_HOST, port=self.port, threads=8)
            threading.Thread(target=self.server.run, daemon=True).start()
            deadline = time.time() + 30
            while time.time() < deadline:
                try:
                    with socket.create_connection((URL_HOST, self.port), timeout=0.5):
                        self.ready = True
                        break
                except OSError:
                    time.sleep(0.25)
            if not self.ready:
                raise RuntimeError("سرور در زمان تعیین‌شده آماده نشد.")
            self.root.after(0, self.on_ready)
            logging.info("Server started at %s", self.url)
        except Exception as exc:
            logging.exception("Startup failed")
            error_message = str(exc)
            self.root.after(0, lambda msg=error_message: self.on_error(msg))

    def on_ready(self):
        self.status.config(text="سرور با موفقیت اجرا شد", fg="#5ee0a0")
        self.open_btn.config(state="normal")
        self.open_site()

    def on_error(self, message):
        self.status.config(text="اجرای برنامه با خطا مواجه شد", fg="#ff8585")
        messagebox.showerror("خطا در اجرای Comic Empire",
            f"{message}\n\nگزارش خطا: {self.root_dir / 'logs' / 'app.log'}")

    def open_site(self):
        webbrowser.open(self.url)

    def close(self):
        if self.server:
            try: self.server.close()
            except Exception: logging.exception("Server shutdown failed")
        self.root.destroy()

if __name__ == "__main__":
    data_dir = prepare_storage()
    root = tk.Tk()
    app = Launcher(root)
    app.root_dir = data_dir
    root.mainloop()
