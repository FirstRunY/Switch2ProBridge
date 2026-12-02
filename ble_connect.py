#!/usr/bin/env python3
r"""
ble_connect.py -- connect to the Switch 2 Pro Controller over Bluetooth LE and
dump its input. PROOF OF CONCEPT for the wireless path.

The BLE protocol (GATT characteristic UUIDs, the command framing, the pairing
handshake, and the input-report layout) is adapted from:
    CareyScott/switch2controllerpc  (MIT License)
    https://github.com/CareyScott/switch2controllerpc
See THIRD_PARTY_NOTICES.md. Used and redistributed under the MIT License.

Run:  python ble_connect.py   (needs: pip install bleak)
Put the controller in PAIRING MODE first (hold the small recessed sync button
until the player LEDs run), then press buttons / move sticks while it streams.
"""
import asyncio

from bleak import BleakClient, BleakScanner

NINTENDO_MFR = 0x0553
NINTENDO_VID = 0x057E
PRO_CONTROLLER2_PID = 0x2069

# GATT characteristic UUIDs (from CareyScott/switch2controllerpc, MIT)
INPUT_REPORT_UUID = "ab7de9be-89fe-49ad-828f-118f09df7fd2"
COMMAND_WRITE_UUID = "649d4ac9-8eb7-4e6c-af44-1ea54fe5f005"
COMMAND_RESP_UUID = "c765a961-d9d8-4d36-a20a-5315b111836a"

COMMAND_PAIR = 0x15
SUB_SET_MAC, SUB_LTK1, SUB_LTK2, SUB_FINISH = 0x01, 0x04, 0x02, 0x03
COMMAND_FEATURE = 0x0C
SUB_FEATURE_INIT, SUB_FEATURE_ENABLE = 0x02, 0x04
FEATURE_MOTION = 0x04

# 32-bit button bitfield in the BLE input report (data[4:8]) -- CareyScott/MIT
SWITCH_BUTTONS = {
    "Y": 0x01, "X": 0x02, "B": 0x04, "A": 0x08, "R": 0x40, "ZR": 0x80,
    "MINUS": 0x100, "PLUS": 0x200, "R3": 0x400, "L3": 0x800,
    "HOME": 0x1000, "CAPTURE": 0x2000, "C": 0x4000,
    "DOWN": 0x10000, "UP": 0x20000, "RIGHT": 0x40000, "LEFT": 0x80000,
    "L": 0x400000, "ZL": 0x800000, "GR": 0x1000000, "GL": 0x2000000,
}


def _u(b):
    return int.from_bytes(b, "little")


def _stick(b):
    v = _u(b)
    return v & 0xFFF, v >> 12


async def _host_mac():
    from winrt.windows.devices.bluetooth import BluetoothAdapter
    a = await BluetoothAdapter.get_default_async()
    return a.bluetooth_address if a else None


class _Cmd:
    """Send a vendor command and await its response (CareyScott framing, MIT)."""
    def __init__(self, client):
        self.client = client
        self.fut = None
        self.expected = None

    def on_response(self, _sender, data):
        if (len(data) >= 8 and (data[0], data[3]) == self.expected
                and self.fut and not self.fut.done()):
            self.fut.set_result(bytes(data))

    async def write(self, cmd, sub, data=b""):
        buf = bytes([cmd, 0x91, 0x01, sub, 0x00, len(data), 0x00, 0x00]) + data
        self.expected = cmd, sub
        self.fut = asyncio.get_running_loop().create_future()
        await self.client.write_gatt_char(COMMAND_WRITE_UUID, buf, response=False)
        resp = await asyncio.wait_for(self.fut, timeout=3.0)
        return resp[8:]


VIBRATION_UUID = "cc483f51-9258-427d-a939-630c31f72b05"


def _vd(lf_freq, lf_amp, hf_freq, hf_amp):
    v = (lf_freq & 0x1FF)
    v |= (lf_amp & 0x3FF) << 10
    v |= (hf_freq & 0x1FF) << 20
    v |= (hf_amp & 0x3FF) << 30
    return v.to_bytes(5, "little")


_VD_REST = _vd(0x0E1, 0, 0x1E1, 0)   # neutral/stop field (zero amplitude)


def _vib_packet(large, small, pid):
    """Dolphin motors (0..255) -> one Pro Controller vibration packet.
    large_motor -> low-frequency (strong) amp; small_motor -> high-frequency.
    Amplitude capped at ~0x300 (clearly felt, within the safe observed range)."""
    lf_amp = int(large / 255.0 * 0x300) if large else 0
    hf_amp = int(small / 255.0 * 0x300) if small else 0
    vib1 = _vd(0x060, lf_amp, 0x0C0, hf_amp)
    motor = bytes([0x50 | (pid & 0x0F)]) + vib1 + _VD_REST + _VD_REST
    return b"\x00" + motor + motor


async def _rumble_pump(client, pad):
    """Stream the latest rumble Dolphin sends the pad to the controller over BLE
    while active; send one 'stop' when it ends, then go quiet. ~25 Hz."""
    pid = 0
    was_active = False
    try:
        while True:
            large, small = pad.rumble
            active = bool(large or small)
            if active or was_active:
                try:
                    await client.write_gatt_char(
                        VIBRATION_UUID, _vib_packet(large, small, pid), response=False)
                except Exception:
                    pass
                pid = (pid + 1) & 0x0F
            was_active = active
            await asyncio.sleep(0.04)
    except asyncio.CancelledError:
        try:
            await client.write_gatt_char(
                VIBRATION_UUID, _vib_packet(0, 0, pid), response=False)
        except Exception:
            pass
        raise


async def _pair(cmd):
    """Bond the controller to this PC (fixed sequence, CareyScott/MIT). Best-effort."""
    mac = await _host_mac()
    await cmd.write(COMMAND_PAIR, SUB_SET_MAC,
                    b"\x00\x02" + mac.to_bytes(6, "little") + mac.to_bytes(6, "little"))
    await cmd.write(COMMAND_PAIR, SUB_LTK1, bytes(
        [0x00, 0xea, 0xbd, 0x47, 0x13, 0x89, 0x35, 0x42, 0xc6, 0x79,
         0xee, 0x07, 0xf2, 0x53, 0x2c, 0x6c, 0x31]))
    await cmd.write(COMMAND_PAIR, SUB_LTK2, bytes(
        [0x00, 0x40, 0xb0, 0x8a, 0x5f, 0xcd, 0x1f, 0x9b, 0x41, 0x12,
         0x5c, 0xac, 0xc6, 0x3f, 0x38, 0xa0, 0x73]))
    await cmd.write(COMMAND_PAIR, SUB_FINISH, b"\0")


