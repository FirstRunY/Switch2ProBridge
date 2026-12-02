# Switch 2 Pro Bridge

把一只 Nintendo Switch 2 Pro Controller 接入 Windows 游戏和 Xpadder。程序手动启动，支持蓝牙 LE 和 USB-C 数据线，并向应用提供一个 Xbox 360（XInput）手柄。

**[下载 Windows x64 整合包](https://github.com/FirstRunY/Switch2ProBridge/releases/latest/download/Switch2ProBridge-win-x64-bundle.zip)**（含 ViGEmBus 1.22.0 官方安装器）。把 ZIP 复制到新电脑即可离线安装。发布页还提供 SHA-256 校验文件。

## 新电脑首次使用

1. 在 Windows x64 电脑上完整解压 ZIP，打开其中的 `Switch2ProBridge` 文件夹。保留 `_internal` 和主程序的相对位置。无线需要支持蓝牙 LE 的适配器并开启系统蓝牙，有线需要 USB 数据线。
2. 第一次使用这台电脑，先打开 `drivers`，双击 **ViGEmBus_1.22.0_x64_x86_arm64.exe**，允许管理员提示并按向导完成安装。如果向导要求重启，重启后继续。驱动已安装且工作正常的电脑可以跳过此步。安装器为 Nefarius Software Solutions e.U. 签名的上游原件。[官方驱动发布页](https://github.com/nefarius/ViGEmBus/releases/tag/v1.22.0)
3. 回到上一级，双击 **Switch2ProBridge.exe**。程序使用普通账户权限，Python 运行时已随包提供。若使用 USB，直接接上手柄，等托盘图标变蓝即可。
4. 首次无线配对时拔下 USB，按住手柄顶部 USB-C 口旁的 **SYNC**，灯开始来回闪时松手。桥接通过 Windows 的蓝牙 LE 接口发现此型号，和手柄完成任天堂的配对握手，并把手柄地址保存到当前 Windows 用户的配置中。只让要绑定的那只手柄进入配对模式。全部操作都在手柄和桥接之间完成，可以直接跳过 Windows 设置中的“添加设备”。
5. 以后先启动桥接，再轻点手柄正面的 **A**。托盘显示“蓝牙已连接”即可开玩。如果把手柄重新配给了主机或另一台电脑，回来时可能要再做一次第 4 步。

**在新电脑上验证输入**：先退出 Steam 和其他手柄桥接工具。按 `Win + R`，输入 `joy.cpl` 并回车，选中 Xbox 360 手柄，打开“属性 → 测试”。按面键或移动摇杆，观察按钮和轴是否随动。无线回连可以单独再测一次：从托盘退出桥接，重新启动，轻点 A，看图标能否变绿、测试页能否再次收到输入。

托盘的灰色手柄表示等待，绿色表示收到了蓝牙输入并成功发布为 Xbox 手柄，蓝色表示有线输入，橙色表示连接或驱动异常。悬停看状态，点击图标可打开连接日志或退出；Windows 也可能把图标放在任务栏的 **∧** 里。退出后虚拟手柄随之释放。要在同一电脑更换另一只手柄，先断开原手柄、拔下 USB，再从托盘选择“配对其他手柄（60 秒）”，在新手柄上长按 SYNC。

## USB、Steam 和 Xpadder

| 用法 | 应用看到的设备 |
| --- | --- |
| 蓝牙 + 桥接 | 桥接持有任天堂的 BLE 连接，游戏通过 XInput 使用虚拟 Xbox 360。实测 Steam 在这种情况下只枚举出了 Xbox 360。 |
| USB + 桥接 | 桥接优先读取 USB，必要时经 WinUSB 唤醒手柄，游戏可使用虚拟 Xbox 360。实体 Nintendo USB 接口也保留可见。 |
| USB + Steam Input | 想用任天堂设备名称和 Steam 的任天堂布局时，可从托盘退出桥接，让 Steam Input 直接使用实体手柄。两者同时开时，实测 Steam 枚举到了两个设备；具体游戏可能出现双重输入或两位玩家。 |
| Xpadder | 选 Xbox 360 设备和相应游戏的按键配置。桥接本身提供手柄输入，键盘映射由 Xpadder 负责。 |

无线和有线共用一套按键映射。插入 USB 后优先使用有线；拔线后程序继续等无线回连，必要时轻点 A 唤醒。切换时会发送中立状态，短暂中断时尽量保留虚拟手柄，持续无输入时释放槽位。系统可在下一次连接时分配另一个空闲槽位。

四个面键按物理位置对应 Xbox 布局，例如任天堂上方的 X 对应 Xbox Y。GL 对应 Xbox X，GR 对应 Xbox A。支持双摇杆、方向键、数字扳机和游戏震动转发。XInput 不提供该手柄的原始陀螺仪、独立 C 键或耳机音频。

## 实现

USB 使用 Windows 自带的 HidUsb 读取 0x05 或 0x09 报告，必要时通过同一复合 USB 设备上的 WinUSB 接口启动报告流。BLE 使用 Bleak 和 Windows Runtime 订阅任天堂的 GATT 输入通知，检查广播中的厂商、产品、设备地址和目标主机。只有第一份有效输入到达才创建虚拟手柄。程序把按键和摇杆转换成 Xbox 报告，只在状态变化时提交，启动时额外校正一次空闲轴。托盘图标调用 Windows Shell API，输入循环与托盘菜单独立运行。

本地设置和滚动连接日志位于 `%LOCALAPPDATA%\Switch2ProBridge`，与程序文件分开。同一登录会话重复启动只保留一个实例。命令行 `Switch2ProBridge.exe --stop` 等同于从托盘退出。

## 构建和验证

在 Windows 安装 python.org 的 64 位 CPython 3.10 和 Python Launcher。在项目目录用 PowerShell 执行 `.\build.ps1`，得到 `dist\Switch2ProBridge-win-x64-bundle.zip` 及其 SHA-256 文件。构建脚本创建独立 Python 环境，从上游下载指定版本的驱动安装器，核对哈希与 Authenticode 签名后打包。构建时需要联网，目标电脑安装整合包时无需再下载 Python 或驱动。源码方式可使用相同环境运行 `.\.venv\Scripts\python.exe probridge.py`。

在 Windows 10 专业版 22H2（19045）、RZ616 蓝牙适配器和原装二代 Pro 上验证了无 Steam 的 USB 冷插唤醒、有线约 250 份报告/秒、空配置首次配对、托盘版重启后的短按 A 回连，以及蓝牙和有线两种模式下 Steam 的设备枚举。报告频率衡量输入采样，不代表端到端延迟。尚未在第二台实体电脑、Windows 11 或其他蓝牙芯片上实测。公开发布版以 Windows x64 为目标。

代码许可与第三方库来源见 [LICENSE](LICENSE) 和 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
