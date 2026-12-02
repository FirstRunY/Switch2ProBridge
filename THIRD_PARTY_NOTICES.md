# Credits

The HID, WinUSB, rumble and ViGEm code is adapted from [Altureus/Windows-Switch2-Pro-Controller, commit 2292326](https://github.com/Altureus/Windows-Switch2-Pro-Controller/tree/2292326d46fdb53ccf69e576c058d017e384e2a6). Its MIT grant is in LICENSE. The Bluetooth protocol routines derive from [CareyScott/switch2controllerpc](https://github.com/CareyScott/switch2controllerpc). See licenses/CareyScott.txt.

The USB report layouts were checked against [SDL's Switch 2 driver](https://github.com/libsdl-org/SDL/blob/main/src/joystick/hidapi/SDL_hidapi_switch2.c). See licenses/SDL.txt. The local decoding, single-controller selection, transport switching and tray application are adapted for this project.

The x64 ViGEmClient DLL comes from the vendor directory of the pinned Altureus revision above. See [ViGEmClient](https://github.com/nefarius/ViGEmClient) and licenses/ViGEmClient.txt.

The Windows bundle includes the unmodified, signed ViGEmBus 1.22.0 installer in `drivers/`, alongside its BSD 3-Clause license. The installer SHA-256 is `89220a7865076b342892f98865f3499fb7c4cfd673159e89d352c360fd014c6a`. [Upstream release](https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0) · [License](licenses/ViGEmBus.txt)

The Windows bundle uses CPython, Bleak, PyWinRT, typing-extensions, async-timeout and the PyInstaller bootloader. Licenses for the bundled components are under _internal/licenses in the executable distribution. The tray uses the Windows Shell notification API.
