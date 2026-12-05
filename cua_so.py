# -*- coding: utf-8 -*-
"""
Cửa sổ ứng dụng trên Windows: mở giao diện trong Edge (có sẵn trên Windows 10/11) hoặc Chrome ở chế độ ỨNG DỤNG –
cửa sổ riêng, không thanh địa chỉ, không tab, có biểu tượng riêng trên thanh tác vụ. Không có thì mở trình duyệt mặc định.
Khởi động cùng Windows: lối tắt trong thư mục Startup chạy phần mềm ở chế độ nền (--nen).
"""
import logging
import os
import shutil
import subprocess
import sys
import webbrowser

log = logging.getLogger("coin_nong")
IS_WIN = sys.platform.startswith("win")
STARTUP_NAME = "Coin Nong.lnk"


def tim_trinh_duyet():
    cands = []
    if IS_WIN:
        for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            base = os.environ.get(env)
            if base:
                cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                          os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
    else:
        cands += [shutil.which(x) for x in ("microsoft-edge", "google-chrome", "chromium", "chromium-browser")]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def lenh_mo(exe, url, profile_dir):
    return [exe, f"--app={url}", f"--user-data-dir={profile_dir}", "--start-maximized", "--window-size=1440,900",
            "--no-first-run", "--no-default-browser-check", "--disable-features=Translate",
            "--autoplay-policy=no-user-gesture-required"]


def mo_cua_so(url, profile_dir):
    exe = tim_trinh_duyet()
    if not exe:
        webbrowser.open(url)
        return False
    os.makedirs(profile_dir, exist_ok=True)
    try:
        subprocess.Popen(lenh_mo(exe, url, profile_dir), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except OSError as e:
        log.warning("Không mở được cửa sổ ứng dụng: %s", e)
        webbrowser.open(url)
        return False


# ---------------------------------------------------------------- khởi động cùng Windows
def _startup_link():
    appdata = os.environ.get("APPDATA")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", STARTUP_NAME) if appdata else None


def khoi_dong_cung_windows():
    p = _startup_link()
    return bool(p and os.path.exists(p))


def _pythonw():
    w = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return w if os.path.exists(w) else sys.executable


def dat_khoi_dong(bat, app_py, icon=None):
    """Bật/tắt khởi động cùng Windows. Trả (ok, thông báo)."""
    if not IS_WIN:
        return False, "Chỉ có trên Windows."
    link = _startup_link()
    if not link:
        return False, "Không tìm thấy thư mục Startup."
    if not bat:
        try:
            if os.path.exists(link):
                os.remove(link)
            return True, "Đã tắt khởi động cùng Windows."
        except OSError as e:
            return False, f"Không xoá được lối tắt: {e}"

    def q(s):
        return "'" + str(s).replace("'", "''") + "'"
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut({q(link)});"
          f"$s.TargetPath={q(_pythonw())};$s.Arguments={q(chr(34) + app_py + chr(34) + ' --nen')};"
          f"$s.WorkingDirectory={q(os.path.dirname(app_py))};"
          + (f"$s.IconLocation={q(icon)};" if icon and os.path.exists(icon) else "")
          + "$s.Description='Coin Nóng – chạy nền và báo coin tăng nóng';$s.Save()")
    try:
        r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", ps],
                           capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"Không tạo được lối tắt: {e}"
    if r.returncode != 0 or not os.path.exists(link):
        return False, "Không tạo được lối tắt khởi động."
    return True, "Đã bật: phần mềm tự chạy nền khi bạn đăng nhập Windows."
