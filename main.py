#!/usr/bin/env python3
"""
ملف التشغيل الرئيسي لبرنامج فليكس داون (FlexDown Desktop Download Manager)
FlexDown Main Application Entry Point

يقوم هذا الملف بتهيئة بيئة التشغيل، وتطبيق التنسيقات (Dark/Light QSS)،
وضبط اتجاه الواجهة (RTL للعربية / LTR للإنجليزية)، وبدء تشغيل النافذة الرئيسية.
"""

import sys
import os
import json
from pathlib import Path

# إضافة مسار المشروع إلى sys.path لضمان استيراد الحزم بشكل صحيح
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# إضافة مجلد bin (FFmpeg) إلى PATH للنظام
BIN_DIR = BASE_DIR / "bin"
if BIN_DIR.exists() and str(BIN_DIR) not in os.environ.get("PATH", ""):
    os.environ["PATH"] = str(BIN_DIR) + os.pathsep + os.environ.get("PATH", "")

from PyQt6.QtWidgets import QApplication  # noqa: E402
from PyQt6.QtCore import Qt, QTimer, qInstallMessageHandler, QtMsgType  # noqa: E402
from PyQt6.QtGui import QIcon, QFont  # noqa: E402
from PyQt6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402


def _qt_message_handler(mode, context, message):
    # كتم رسائل التحذير غير الضارة الخاصة بالخطوط في Qt
    if "setPointSize" in message:
        return
    if mode in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        sys.stderr.write(f"Qt Error: {message}\n")


qInstallMessageHandler(_qt_message_handler)

from flexdown.constants import (  # noqa: E402
    APP_NAME,
    VERSION,
    ORGANIZATION_NAME,
)
from flexdown.utils.config import get_config  # noqa: E402
from flexdown.themes import load_theme  # noqa: E402
from flexdown.i18n.translator import get_translator  # noqa: E402
from flexdown.ui.main_window import MainWindow  # noqa: E402


_SINGLE_INSTANCE_IPC = "FlexDown_SingleInstance_IPC"
_SINGLE_INSTANCE_MUTEX_NAME = "FlexDown_SingleInstance_Mutex"
_MUTEX_HANDLE = None


def _acquire_windows_mutex() -> bool:
    """
    إنشاء كائن مزامنة (Mutex) خاص بنظام ويندوز لتمكين المثبّت (Inno Setup)
    من اكتشاف تشغيل البرنامج وضمان عدم فتح نسختين متعارضتين.
    Returns True if this is the first running instance (or non-Windows).
    """
    global _MUTEX_HANDLE
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, _SINGLE_INSTANCE_MUTEX_NAME)
        last_err = kernel32.GetLastError()
        _MUTEX_HANDLE = handle
        # ERROR_ALREADY_EXISTS == 183
        return last_err != 183
    except Exception:
        return True


def _notify_running_instance(initial_url: str = "") -> bool:
    """Send activate (+ optional URL) to an already running FlexDown instance."""
    socket = QLocalSocket()
    socket.connectToServer(_SINGLE_INSTANCE_IPC)
    if not socket.waitForConnected(400):
        return False
    payload = json.dumps({"action": "activate", "url": initial_url}).encode("utf-8")
    socket.write(payload)
    socket.flush()
    socket.waitForBytesWritten(400)
    socket.disconnectFromServer()
    return True


def _extract_cli_options():
    """Parse lightweight CLI flags (--minimized and optional URL)."""
    args = sys.argv[1:]
    minimized = "--minimized" in args
    url = next(
        (a.strip() for a in args if a.startswith(("http://", "https://", "magnet:"))),
        "",
    )
    return minimized, url


def main():
    """
    الدالة الرئيسية لبدء تشغيل التطبيق.
    Main function to initialize and run FlexDown application.
    """
    cli_minimized, initial_url = _extract_cli_options()

    # تهيئة تطبيق كيو تي (PyQt6 Application)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(ORGANIZATION_NAME)
    app.setApplicationDisplayName(f"{APP_NAME} - v{VERSION}")

    # ضمان تشغيل نسخة واحدة فقط وإعادة إظهار النسخة النشطة عند النقر مجدداً
    is_primary = _acquire_windows_mutex()
    if not is_primary or _notify_running_instance(initial_url=initial_url):
        if is_primary:
            # Already running via stale-free IPC check
            sys.exit(0)
        _notify_running_instance(initial_url=initial_url)
        sys.exit(0)

    # ضبط معرف التطبيق في ويندوز لضمان ظهور الأيقونة المخصصة في شريط المهام
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FlexDown.Downloader.App.1.0")
        except Exception:
            pass

    # ضبط أيقونة التطبيق الرسمية
    icon_path = BASE_DIR / "resources" / "icons" / "app.ico"
    if not icon_path.exists():
        icon_path = BASE_DIR / "resources" / "icons" / "app.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # تحميل الإعدادات
    config = get_config()

    # ضبط لغة واتجاه الواجهة (RTL للعربية)
    current_lang = config.language
    if current_lang == "ar":
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    else:
        app.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

    # ضبط الخط العام لدعم العربية والإنجليزية بوضوح
    app_font = QFont("Segoe UI", 10)
    app_font.setStyleHint(QFont.StyleHint.SansSerif)
    app.setFont(app_font)

    # تطبيق المظهر (Dark / Light)
    theme_name = "dark" if config.dark_mode else "light"
    stylesheet = load_theme(theme_name)
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # تهيئة مترجم النصوص
    translator = get_translator(current_lang)

    # إنشاء النافذة الرئيسية
    window = MainWindow(config=config, translator=translator)

    # خادم IPC محلي لاستقبال طلبات التركيز والروابط من النسخ اللاحقة
    QLocalServer.removeServer(_SINGLE_INSTANCE_IPC)
    ipc_server = QLocalServer(window)

    def _on_ipc_connection():
        conn = ipc_server.nextPendingConnection()
        if not conn:
            return
        if conn.waitForReadyRead(300):
            try:
                data = json.loads(bytes(conn.readAll()).decode("utf-8"))
            except Exception:
                data = {}
            window.showNormal()
            window.activateWindow()
            window.raise_()
            req_url = str(data.get("url", "")).strip()
            if req_url:
                QTimer.singleShot(100, lambda u=req_url: window._add_download_url(prefilled_url=u))
        else:
            window.showNormal()
            window.activateWindow()
            window.raise_()
        conn.close()

    ipc_server.newConnection.connect(_on_ipc_connection)
    ipc_server.listen(_SINGLE_INSTANCE_IPC)

    start_minimized = cli_minimized or bool(config.get("start_minimized", False))
    if start_minimized and not initial_url:
        window.hide()
    else:
        window.show()
        if initial_url:
            QTimer.singleShot(250, lambda: window._add_download_url(prefilled_url=initial_url))

    # بدء حلقة الأحداث (Event Loop)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
