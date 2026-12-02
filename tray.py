"""Win32 notification-area icon. All shell and menu calls run on the UI thread."""
import ui_strings as ui_text
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path
import threading

ui = C.WinDLL("user32", use_last_error=True)
shell = C.WinDLL("shell32", use_last_error=True)
kernel = C.WinDLL("kernel32", use_last_error=True)

def bind(dll, name, result, *args):
    f = getattr(dll, name)
    f.argtypes, f.restype = args, result
    return f

PROC = C.WINFUNCTYPE(C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
class WindowClass(C.Structure):
    _fields_ = [("style", W.UINT), ("proc", PROC), ("clsExtra", C.c_int),
                ("wndExtra", C.c_int), ("instance", W.HANDLE), ("icon", W.HICON),
                ("cursor", W.HANDLE), ("background", W.HANDLE),
                ("menu", W.LPCWSTR), ("name", W.LPCWSTR)]

class IconData(C.Structure):
    _fields_ = [("size", W.DWORD), ("hwnd", W.HWND), ("id", W.UINT),
                ("flags", W.UINT), ("callback", W.UINT), ("icon", W.HICON),
                ("tip", W.WCHAR * 128), ("state", W.DWORD), ("mask", W.DWORD),
                ("info", W.WCHAR * 256), ("version", W.UINT),
                ("infoTitle", W.WCHAR * 64), ("infoFlags", W.DWORD),
                ("guid", C.c_ubyte * 16), ("balloonIcon", W.HICON)]

register = bind(ui, "RegisterClassW", W.ATOM, C.POINTER(WindowClass))
create = bind(ui, "CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD,
              C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HANDLE, C.c_void_p)
load_icon = bind(ui, "LoadImageW", W.HANDLE, W.HANDLE, W.LPCWSTR, W.UINT, C.c_int, C.c_int, W.UINT)
notify = bind(shell, "Shell_NotifyIconW", W.BOOL, W.DWORD, C.POINTER(IconData))
post = bind(ui, "PostMessageW", W.BOOL, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
default_proc = bind(ui, "DefWindowProcW", C.c_ssize_t, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
menu_new = bind(ui, "CreatePopupMenu", W.HMENU)
append = bind(ui, "AppendMenuW", W.BOOL, W.HMENU, W.UINT, C.c_size_t, W.LPCWSTR)
track = bind(ui, "TrackPopupMenu", W.UINT, W.HMENU, W.UINT, C.c_int, C.c_int, C.c_int, W.HWND, C.c_void_p)
bind(ui, "DestroyMenu", W.BOOL, W.HMENU)
bind(ui, "SetForegroundWindow", W.BOOL, W.HWND)
bind(ui, "SetWindowTextW", W.BOOL, W.HWND, W.LPCWSTR)
bind(ui, "GetCursorPos", W.BOOL, C.POINTER(W.POINT))
bind(ui, "DispatchMessageW", C.c_ssize_t, C.POINTER(W.MSG))
bind(ui, "DestroyWindow", W.BOOL, W.HWND)
bind(ui, "DestroyIcon", W.BOOL, W.HICON)
bind(ui, "GetMessageW", C.c_int, C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT)
bind(kernel, "GetModuleHandleW", W.HMODULE, W.LPCWSTR)

CLASS_NAME = "Switch2ProBridge.Tray"
CALLBACK, UPDATE, FINISHED = 0x8001, 0x8002, 0x8003

class Tray:
    def __init__(self, logfile, request_stop, allow_new):
        self.logfile = logfile
        self.request_stop = request_stop
        self.allow_new = allow_new
        self.status = ("idle", ui_text.STARTING)
        self.guard = threading.Lock()
        self.icons = {}
        self.procedure = PROC(self._message)
        self.taskbar_created = ui.RegisterWindowMessageW("TaskbarCreated")
        self.hwnd = None

    def set(self, kind, text):
        with self.guard:
            if self.status == (kind, text):
                return
            self.status = (kind, text)
        if self.hwnd:
            post(self.hwnd, UPDATE, 0, 0)

    def _icon(self, action):
        kind, text = self.status
        data = IconData()
        data.size, data.hwnd, data.id = C.sizeof(data), self.hwnd, 1
        data.flags, data.callback, data.icon = 1 | 2 | 4, CALLBACK, self.icons[kind]
        data.tip = ("Switch 2 Pro · " + text)[:126]
        ui.SetWindowTextW(self.hwnd, data.tip)
        return notify(action, C.byref(data))

    def _menu(self):
        menu = menu_new()
        try:
            append(menu, 1, 0, self.status[1])
            append(menu, 0x800, 0, None)
            append(menu, 1 if self.status[0] in ("usb", "ble") else 0, 3, ui_text.PAIR_OTHER)
            append(menu, 0, 1, ui_text.OPEN_LOG)
            append(menu, 0, 2, ui_text.EXIT)
            pt = W.POINT()
            ui.GetCursorPos(C.byref(pt))
            ui.SetForegroundWindow(self.hwnd)
            choice = track(menu, 0x100 | 0x02, pt.x, pt.y, 0, self.hwnd, None)
            post(self.hwnd, 0, 0, 0)
            if choice == 1:
                os.startfile(self.logfile)
            if choice == 2:
                self.request_stop()
            if choice == 3:
                self.allow_new()
        finally:
            ui.DestroyMenu(menu)

    def _message(self, hwnd, msg, wp, lp):
        if msg == CALLBACK and lp in (0x202, 0x205):
            self._menu()
        elif msg == UPDATE:
            if not self._icon(1):
                self._icon(0)
        elif msg == self.taskbar_created:
            self._icon(0)
        elif msg == 0x10:
            self.request_stop()
        elif msg == FINISHED:
            ui.DestroyWindow(hwnd)
        elif msg == 2:
            self._icon(2)
            ui.PostQuitMessage(0)
        else:
            return default_proc(hwnd, msg, wp, lp)
        return 0

    def run(self, worker):
        instance = kernel.GetModuleHandleW(None)
        wc = WindowClass(proc=self.procedure, instance=instance, name=CLASS_NAME)
        if not register(C.byref(wc)):
            raise C.WinError(C.get_last_error())
        for kind in ("idle", "ble", "usb", "error"):
            path = Path(__file__).with_name("icons") / (kind + ".ico")
            self.icons[kind] = load_icon(None, str(path), 1, 0, 0, 0x10 | 0x40)
            if not self.icons[kind]:
                raise C.WinError(C.get_last_error())
        self.hwnd = create(0, CLASS_NAME, "Switch 2 Pro", 0, 0, 0, 0, 0, None, None, instance, None)
        if not self.hwnd:
            raise C.WinError(C.get_last_error())
        self._icon(0)
        def work():
            try:
                worker()
            finally:
                post(self.hwnd, FINISHED, 0, 0)
        thread = threading.Thread(target=work, name="Controller")
        thread.start()
        try:
            msg = W.MSG()
            while ui.GetMessageW(C.byref(msg), None, 0, 0) > 0:
                ui.DispatchMessageW(C.byref(msg))
        finally:
            self.request_stop()
            thread.join()
            for icon in self.icons.values():
                ui.DestroyIcon(icon)
