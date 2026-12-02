# Switch 2 Pro Bridge

在 Windows 上用 Nintendo Switch 2 Pro 手柄玩游戏。通过蓝牙或 USB 连接，游戏就能把它当作 Xbox 360 手柄使用。

Play Windows games with your Nintendo Switch 2 Pro Controller over Bluetooth or USB. The bridge presents it as an Xbox 360 controller to games that support XInput.

| 版本 · Edition | 下载 · Download | 使用说明 · Guide |
| --- | --- | --- |
| 简体中文 | [下载 Windows x64 中文版](https://github.com/FirstRunY/Switch2ProBridge/releases/latest/download/Switch2ProBridge-win-x64-zh-CN.zip) | [配对、回连和有线连接](guides/zh-CN.md) |
| English | [Download for Windows x64](https://github.com/FirstRunY/Switch2ProBridge/releases/latest/download/Switch2ProBridge-win-x64-en.zip) | [Pairing, reconnecting, and USB](guides/en.md) |

两个整合包各自使用固定语言的托盘、状态提示和使用说明，均包含官方签名的 ViGEmBus 1.22.0 安装器和运行时，可在新电脑上离线安装。

Each ZIP contains a fixed-language app and matching guide, plus the signed ViGEmBus 1.22.0 installer and runtime for offline setup.

## 快速开始 · Quick start

1. **安装 · Install** — 完整解压所选整合包。首次使用时，运行 `drivers` 文件夹内的安装器，再启动 `Switch2ProBridge.exe`。<br>
   Extract the entire ZIP. On first use, run the installer in `drivers`, then start `Switch2ProBridge.exe`.
2. **蓝牙 · Bluetooth** — 拔下 USB，开启电脑蓝牙。长按手柄顶部 **SYNC**，灯开始来回闪就松手。托盘变绿后即可开玩。下次启动桥接后轻点 **A** 回连。<br>
   Unplug USB and enable Bluetooth on the PC. Hold **SYNC** on top of the controller until the player LEDs flash, then release. A green tray icon means you can play. Next time, start the bridge and press **A** to reconnect.
3. **有线 · USB** — 插入 USB-C 数据线，托盘变蓝后即可使用。<br>
   Connect a USB-C data cable. A blue tray icon means wired input is ready.

**Steam** — 蓝牙桥接向 Steam 提供 Xbox 360 手柄。插 USB 时，Steam 也可能同时识别任天堂实体手柄。如需 Steam 的任天堂布局，可退出托盘桥接，直接使用 Steam Input。<br>
Over Bluetooth, the bridge exposes an Xbox 360 controller to Steam. Over USB, Steam may also detect the physical Nintendo controller. For Steam’s Nintendo layout, exit the bridge and use Steam Input directly.

## 构建 · Build

在 Windows 上安装 64 位 CPython 3.10 和 Python Launcher，然后在项目目录运行下方命令。脚本核对官方驱动的签名和 SHA-256，将两个独立整合包及校验文件写入 `dist`。

Install 64-bit CPython 3.10 and the Python Launcher on Windows, then run the command below from the project directory. The build verifies the driver signature and SHA-256 and writes both editions and their checksums to `dist`.

```powershell
.\build.ps1
```

[项目许可 · License](LICENSE) · [第三方组件 · Third-party notices](THIRD_PARTY_NOTICES.md)
