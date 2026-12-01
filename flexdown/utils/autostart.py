"""
أداة إدارة التشغيل التلقائي مع نظام ويندوز (Windows Autostart Helper).
Manages HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run registry entries
so FlexDown starts cleanly in the background / system tray on login.
"""

import sys
from pathlib import Path

from flexdown.constants import APP_NAME

RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def get_launch_command(minimized: bool = True) -> str:
    """Build the command string stored in the Windows Run registry key."""
    flag = " --minimized" if minimized else ""
    if getattr(sys, "frozen", False):
        exe_path = Path(sys.executable).resolve()
        return f'"{exe_path}"{flag}'
    main_script = Path(__file__).resolve().parent.parent.parent / "main.py"
    return f'"{sys.executable}" "{main_script}"{flag}'


def is_autostart_enabled() -> bool:
    """Return True if FlexDown is configured to launch at Windows startup."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_NAME)
            return bool(str(val).strip())
    except FileNotFoundError:
        return False
    except OSError:
        return False


def set_autostart_enabled(enabled: bool, minimized: bool = True) -> bool:
    """Enable or disable automatic FlexDown launch at Windows login."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            RUN_REG_PATH,
            0,
            winreg.KEY_SET_VALUE | winreg.KEY_READ,
        ) as key:
            if enabled:
                winreg.SetValueEx(
                    key,
                    APP_NAME,
                    0,
                    winreg.REG_SZ,
                    get_launch_command(minimized=minimized),
                )
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
