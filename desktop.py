# -*- coding: utf-8 -*-
"""
Tích hợp với màn hình máy tính:
  - Bảng tín hiệu: cửa sổ nhỏ (Edge/Chrome ở chế độ ứng dụng, không thanh địa chỉ) đặt ở góc phải màn hình, ghim trên
    cùng, liệt kê các coin có tín hiệu đã xác nhận và tự cập nhật.
  - Khởi động cùng Windows: lối tắt trong thư mục Startup chạy phần mềm ở chế độ nền (--khoi-dong).
Mọi thao tác đều "cố gắng hết sức": lỗi ở đây không được làm hỏng phần quét.
"""
import logging
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser

log = logging.getLogger("scanner")
IS_WIN = sys.platform.startswith("win")
WIDGET_TITLE = "Tín hiệu – Binance Scanner"   # tiêu đề cửa sổ bảng tín hiệu (dùng để tìm và ghim trên cùng)
STARTUP_NAME = "Binance Futures Scanner.lnk"


# ---------------------------------------------------------------- trình duyệt chế độ ứng dụng
def find_app_browser():
    """Edge (có sẵn trên Windows 10/11) hoặc Chrome/Chromium. Trả về đường dẫn hoặc None."""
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


def screen_size():
    if IS_WIN:
        try:
            import ctypes
            u = ctypes.windll.user32
            u.SetProcessDPIAware()
            return u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        except Exception:
            pass
    return 1920, 1080


def open_widget(url, profile_dir, width=400, height=640):
    """Mở bảng tín hiệu ở góc phải màn hình. Không có Edge/Chrome thì mở bằng trình duyệt mặc định."""
    exe = find_app_browser()
    if not exe:
        webbrowser.open(url)
        return False
    sw, sh = screen_size()
    x, y = max(0, sw - width - 16), 40
    os.makedirs(profile_dir, exist_ok=True)
    args = [exe, f"--app={url}", f"--window-size={width},{height}", f"--window-position={x},{y}",
            f"--user-data-dir={profile_dir}", "--autoplay-policy=no-user-gesture-required",
            "--no-first-run", "--no-default-browser-check", "--disable-features=Translate"]
    try:
        subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as e:
        log.warning("Không mở được bảng tín hiệu: %s", e)
        webbrowser.open(url)
        return False
    return True


def pin_on_top_async(title=WIDGET_TITLE, wait_s=20):
    """Windows: tìm cửa sổ bảng tín hiệu theo tiêu đề và ghim trên cùng (HWND_TOPMOST)."""
    if not IS_WIN:
        return
    threading.Thread(target=_pin, args=(title, wait_s), daemon=True, name="pin-widget").start()


def _pin(title, wait_s):
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        found = []
        proto = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def cb(hwnd, _):
            n = u.GetWindowTextLengthW(hwnd)
            if n and u.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                if title in buf.value:
                    found.append(hwnd)
            return True
        end = time.time() + wait_s
        while time.time() < end:
            found.clear()
            u.EnumWindows(proto(cb), 0)
            if found:
                for h in found:   # HWND_TOPMOST=-1, SWP_NOSIZE|SWP_NOMOVE|SWP_NOACTIVATE
                    u.SetWindowPos(h, wintypes.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
                return
            time.sleep(0.7)
    except Exception as e:
        log.warning("Không ghim được bảng tín hiệu trên cùng: %s", e)


# ---------------------------------------------------------------- khởi động cùng Windows
def startup_dir():
    appdata = os.environ.get("APPDATA")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup") if appdata else None


def startup_link():
    d = startup_dir()
    return os.path.join(d, STARTUP_NAME) if d else None


def startup_enabled():
    p = startup_link()
    return bool(p and os.path.exists(p))


def pythonw():
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return w if os.path.exists(w) else exe


def set_startup(on, app_py, icon=None):
    """Bật/tắt khởi động cùng Windows (lối tắt trong thư mục Startup của người dùng). Trả về (ok, thông báo)."""
    if not IS_WIN:
        return False, "Chỉ hỗ trợ trên Windows."
    link = startup_link()
    if not link:
        return False, "Không tìm thấy thư mục Startup."
    if not on:
        try:
            if os.path.exists(link):
                os.remove(link)
            return True, "Đã tắt khởi động cùng Windows."
        except OSError as e:
            return False, f"Không xoá được lối tắt: {e}"

    def q(s):
        return "'" + str(s).replace("'", "''") + "'"
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut({q(link)});"
          f"$s.TargetPath={q(pythonw())};$s.Arguments={q(chr(34) + app_py + chr(34) + ' --khoi-dong')};"
          f"$s.WorkingDirectory={q(os.path.dirname(app_py))};"
          + (f"$s.IconLocation={q(icon)};" if icon and os.path.exists(icon) else "")
          + "$s.Description='Binance Futures Scanner – chạy nền và báo tín hiệu';$s.Save()")
    try:
        r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", ps],
                           capture_output=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"Không tạo được lối tắt: {e}"
    if r.returncode != 0 or not os.path.exists(link):
        return False, "Không tạo được lối tắt khởi động (PowerShell báo lỗi)."
    return True, "Đã bật: phần mềm sẽ tự chạy nền khi bạn đăng nhập Windows."
