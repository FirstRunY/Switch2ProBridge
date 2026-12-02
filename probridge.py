"""One Switch 2 Pro controller, via USB or BLE, to one Windows XInput slot."""
import asyncio
import contextlib
import ctypes
import json
import logging
import os
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path
import sys
import time

import hid
import haptics
import winusb
from vigem import Btn, X360Pad, ViGEmError, check_bus
from tray import Tray

log = logging.getLogger("Switch2Pro")
STOP_NAME = r"Local\Switch2ProBridge.stop.v1"
CLOCK = time.monotonic
DATA = Path(os.environ["LOCALAPPDATA"]) / "Switch2ProBridge"

class Binding:
    def __init__(self, path):
        self.path = path
        self.address = None
        self.pair_until = 0
        if path.exists():
            try:
                value = json.loads(path.read_text(encoding="utf-8-sig"))["bluetooth_address"].upper()
                if re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", value):
                    self.address = value
            except (OSError, ValueError, KeyError, AttributeError, TypeError):
                log.warning("Could not load saved controller; SYNC can register it again")

    def allow_new(self):
        self.pair_until = CLOCK() + 60

    def accepts(self, address, target, host):
        if target not in (0, host):
            return False
        if address == self.address:
            return True
        if self.address is None:
            return True
        return target == 0 and CLOCK() < self.pair_until

    def remember(self, address):
        if self.address != address:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps({"bluetooth_address": address}), encoding="utf-8")
            tmp.replace(self.path)
            self.address = address
        self.pair_until = 0
# Nintendo face buttons follow their physical Xbox positions. GL = X and GR = A.
UNIFIED = (
    (Btn.X, Btn.Y, Btn.A, Btn.B, 0, 0, Btn.RIGHT_SHOULDER, 0),
    (Btn.BACK, Btn.START, Btn.RIGHT_THUMB, Btn.LEFT_THUMB, Btn.GUIDE, 0, 0, 0),
    (Btn.DPAD_DOWN, Btn.DPAD_UP, Btn.DPAD_RIGHT, Btn.DPAD_LEFT, 0, 0, Btn.LEFT_SHOULDER, 0),
    (Btn.A, Btn.X, 0, 0, 0, 0, 0, 0),
)
COMPACT = (
    (Btn.A, Btn.B, Btn.X, Btn.Y, Btn.RIGHT_SHOULDER, 0, Btn.START, Btn.RIGHT_THUMB),
    (Btn.DPAD_DOWN, Btn.DPAD_RIGHT, Btn.DPAD_LEFT, Btn.DPAD_UP, Btn.LEFT_SHOULDER, 0, Btn.BACK, Btn.LEFT_THUMB),
    (Btn.GUIDE, 0, Btn.A, Btn.X, 0, 0, 0, 0),
)

def button_tables(layout):
    return tuple([sum(mask for bit, mask in enumerate(row) if value & (1 << bit))
                  for value in range(256)] for row in layout)

UNIFIED_MASK = button_tables(UNIFIED)
COMPACT_MASK = button_tables(COMPACT)

def axis(raw):
    offset = raw - 2048
    magnitude = max(0, abs(offset) - 224)
    value = min(32767, magnitude * 32767 // (1600 - 224))
    return -value if offset < 0 else value

def sticks(data, pos):
    a, b, c, d, e, f = data[pos:pos + 6]
    return (axis(a | ((b & 15) << 8)), axis((b >> 4) | (c << 4)),
            axis(d | ((e & 15) << 8)), axis((e >> 4) | (f << 4)))

def unified(data, pos):
    a, b, c, d = data[pos:pos + 4]
    tables = UNIFIED_MASK
    buttons = tables[0][a] | tables[1][b] | tables[2][c] | tables[3][d]
    return (buttons, bool(c & 128), bool(a & 128), *sticks(data, pos + 6))

def usb_state(data):
    if len(data) >= 17 and data[0] == 5:
        return unified(data, 5)
    if len(data) >= 12 and data[0] == 9:
        a, b, c = data[3:6]
        tables = COMPACT_MASK
        return (tables[0][a] | tables[1][b] | tables[2][c],
                bool(b & 32), bool(a & 32), *sticks(data, 6))

NEUTRAL = (0, False, False, 0, 0, 0, 0)

class Output:
    def __init__(self):
        self.pad = None
        self.previous = None
        self.last_input = 0
        self.neutral_refresh = None

    def send(self, state):
        if self.pad is None:
            self.pad = X360Pad()
            self.pad.enable_rumble()
            self.neutral_refresh = CLOCK() + 1
            log.info("XInput controller attached")
        # ViGEm on this PC initially returns off-centre axes until its first
        # changed report after enumeration. One stick LSB is below the deadzone.
        if self.neutral_refresh is not None and CLOCK() >= self.neutral_refresh:
            self.neutral_refresh = None
            if state == self.previous == NEUTRAL:
                self.pad.set_left_raw(1, 0)
                self.pad.update()
                self.previous = None
        if state != self.previous:
            buttons, lt, rt, lx, ly, rx, ry = state
            self.pad.set_buttons_raw(buttons)
            self.pad.set_trigger_left(lt)
            self.pad.set_trigger_right(rt)
            self.pad.set_left_raw(lx, ly)
            self.pad.set_right_raw(rx, ry)
            self.pad.update()
            self.previous = state

    def input(self, state):
        self.send(state)
        self.last_input = CLOCK()

    def idle(self):
        if self.pad:
            if CLOCK() - self.last_input > 15:
                self.close()
            else:
                self.send(NEUTRAL)

    def close(self):
        if self.pad:
            self.pad.close()
            self.pad = self.previous = None
            log.info("XInput controller removed")

def usb_session(device, output, stopped, tray):
    tray.set("idle", "正在连接 USB")
    handle = hid.open_for_read(device["path"], write=True)
    writable = bool(handle)
    if not handle:
        handle = hid.open_for_read(device["path"])
    if not handle:
        raise OSError("Cannot open Switch 2 Pro HID interface")
    count = seq = 0
    start = last = CLOCK()
    wake_tried = buzzing = False
    next_rumble = 0
    try:
        while not stopped():
            data = hid.read_report(handle, device["in_len"] or 64, 200)
            now = CLOCK()
            state = usb_state(data) if data else None
            if state is None:
                if not count and not wake_tried and now - start >= 0.15:
                    wake_tried = True
                    log.info("USB wake command accepted: %s", winusb.wake())
                if now - last > 0.9:
                    break
                if not data:
                    time.sleep(0.015)
                continue
            output.input(state)
            last = now
            count += 1
            if count == 1:
                first = now
                tray.set("usb", "USB 已连接 · Xbox 360")
                log.info("USB input live, report 0x%02x, %d bytes", data[0], len(data))
            if count == 501:
                log.info("USB measured %.1f reports/s", 500 / (now - first))
            if writable and now >= next_rumble:
                large, small = output.pad.rumble
                if large or small or buzzing:
                    frame = haptics.build_frame(seq, haptics.level_for(large), haptics.level_for(small))
                    hid.write_report(handle, frame)
                    seq = (seq + 1) & 15
                buzzing = bool(large or small)
                next_rumble = now + 0.012
    finally:
        if writable and buzzing:
            hid.write_report(handle, haptics.build_frame(seq, haptics.OFF))
        hid.close(handle)
        output.idle()
        if not count:
            tray.set("error", "USB 没有输入 · 检查数据线及其他手柄程序")
        else:
            tray.set("idle", "等待手柄")

async def bluetooth(output, stopped, binding, tray):
    import ble_connect as ble
    from bleak import BleakScanner, BleakClient
    host = await ble._host_mac()
    if not host:
        raise OSError("Bluetooth adapter address unavailable")
    match = asyncio.Event()
    candidate = None

    def advert(device, advertisement):
        nonlocal candidate
        data = advertisement.manufacturer_data.get(ble.NINTENDO_MFR, b"")
        if len(data) < 16 or data[3:7] != bytes.fromhex("7e056920"):
            return
        target = int.from_bytes(data[10:16], "little")
        if not match.is_set() and binding.accepts(device.address.upper(), target, host):
            candidate = (device, target == 0)
            match.set()

    async with BleakScanner(detection_callback=advert):
        while not match.is_set():
            if binding.pair_until > CLOCK() or not binding.address:
                tray.set("idle", "等待配对 · 请长按手柄 SYNC")
            else:
                tray.set("idle", "等待手柄 · 轻点 A 回连")
            if stopped() or winusb._find_path(winusb.WINUSB_IFACE_GUID):
                return
            output.idle()
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(match.wait(), 0.8)
    device, pairing = candidate
    if stopped():
        return
    log.info("Known Pro controller advertising, requested mode: %s", "pair" if pairing else "reconnect")
    tray.set("idle", "正在连接蓝牙")
    async with BleakClient(device, timeout=8, winrt={"use_cached_services": False}) as client:
        cmd = ble._Cmd(client)
        await client.start_notify(ble.COMMAND_RESP_UUID, cmd.on_response)
        last = CLOCK()
        live = False
        button_seen = False
        error = None
        def report(sender, data):
            nonlocal last, live, error, button_seen
            if len(data) < 16 or error:
                return
            try:
                state = unified(data, 4)
                output.input(state)
                if not button_seen and any(state[:3]):
                    button_seen = True
                    log.info("BLE physical button or trigger received")
                last = CLOCK()
                if not live:
                    live = True
                    log.info("BLE input live")
                    tray.set("ble", "蓝牙已连接 · Xbox 360")
            except Exception as exc:
                error = exc
        await client.start_notify(ble.INPUT_REPORT_UUID, report)
        pump = None
        confirmed = not pairing
        try:
            if pairing:
                try:
                    await ble._pair(cmd)
                    confirmed = True
                    log.info("BLE pairing handshake completed")
                except asyncio.TimeoutError:
                    log.info("Pairing response timeout at %s; waiting for controller input", cmd.expected)
                    if live:
                        tray.set("ble", "蓝牙输入已连接 · 配对回执未确认")
            # Player-one LED also provides visible feedback after a wireless wake.
            if client.is_connected:
                with contextlib.suppress(asyncio.TimeoutError):
                    await cmd.write(9, 7, bytes([1]) + bytes(7))
            last = CLOCK()
            while client.is_connected and not stopped() and CLOCK() - last < 4:
                if error:
                    raise error
                if winusb._find_path(winusb.WINUSB_IFACE_GUID):
                    break
                if live and pump is None:
                    pump = asyncio.create_task(ble._rumble_pump(client, output.pad))
                    if confirmed:
                        binding.remember(device.address.upper())
                await asyncio.sleep(0.5)
        finally:
            if pump:
                pump.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await pump
            output.idle()
            tray.set("idle", "等待手柄")

async def run(stopped, binding, tray):
    output = Output()
    bus_ok = False
    last_error = None
    try:
        while not stopped():
            try:
                if not bus_ok:
                    check_bus()
                    bus_ok = True
                device = hid.find_device()
                if device:
                    usb_session(device, output, stopped, tray)
                else:
                    await bluetooth(output, stopped, binding, tray)
                last_error = None
            except Exception as exc:
                if str(exc) != last_error:
                    log.exception("Connection attempt failed")
                    last_error = str(exc)
                if isinstance(exc, ViGEmError):
                    bus_ok = False
                    tray.set("error", "Xbox 输出不可用 · 请检查 ViGEmBus 和连接日志")
                else:
                    tray.set("error", "连接异常 · 检查蓝牙或插入 USB，点图标可查看日志")
                output.close()
            if not stopped():
                output.idle()
                await asyncio.sleep(0.8)
    finally:
        output.close()

def main():
    from ctypes import wintypes as W
    k = hid.kernel32
    k.OpenEventW.argtypes = (W.DWORD, W.BOOL, W.LPCWSTR)
    k.OpenEventW.restype = W.HANDLE
    k.SetEvent.argtypes = (W.HANDLE,)
    if "--stop" in sys.argv:
        handle = k.OpenEventW(2, False, STOP_NAME)
        if handle:
            k.SetEvent(handle)
            k.CloseHandle(handle)
        return
    handle = k.CreateEventW(None, True, False, STOP_NAME)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if ctypes.get_last_error() == 183:
            return
        DATA.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(DATA / "bridge.log", maxBytes=128*1024, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        binding = Binding(DATA / "controller.json")
        log.info("Bridge started")
        tray = Tray(DATA / "bridge.log", lambda: k.SetEvent(handle), binding.allow_new)
        def worker():
            asyncio.run(run(lambda: k.WaitForSingleObject(handle, 0) == 0, binding, tray))
        tray.run(worker)
    finally:
        k.CloseHandle(handle)

if __name__ == "__main__":
    main()
