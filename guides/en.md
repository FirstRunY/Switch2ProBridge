# Switch 2 Pro Bridge · English User Guide

Connect a Nintendo Switch 2 Pro Controller to Windows over Bluetooth or USB. The bridge converts buttons, sticks, and triggers into the Xbox 360 inputs that Windows games read through XInput. Start the bridge when you want to play. Its tray icon shows the connection status.

## First-time use on this PC

1. Fully extract the Windows x64 English bundle. Keep `Switch2ProBridge.exe` and the adjacent `_internal` folder together.
2. Open `drivers` and run `ViGEmBus_1.22.0_x64_x86_arm64.exe`, allow the administrator prompt, and follow the wizard to finish installation. If the wizard asks you to restart, restart and then continue. PCs where it is already installed and working can skip this step. The bundle includes the officially signed driver and Python runtime and can be installed offline.
3. Double-click `Switch2ProBridge.exe`. Start the bridge with normal user privileges. The tray icon may be under **∧** in the taskbar.

## Bluetooth pairing and reconnection

Turn on the PC's Bluetooth and unplug the controller's USB cable. Press and hold **SYNC** next to the USB-C port on top of the controller, and release when the player LEDs flash back and forth. The bridge will discover and remember the controller. Once the icon turns green, you can play. You can skip "Add device" in Windows Settings.

Next time, start the bridge first, then briefly press the front **A** button to reconnect. If the controller is later paired with another PC or a Switch console, you may need to hold SYNC once more when returning to this PC. To switch to another controller, disconnect the original controller first, then click "Pair another controller (60 seconds)" in the tray menu and hold SYNC on the new controller.

## USB and Steam

Plug in a USB-C cable that supports data transfer. The bridge will prioritize wired input and the icon turns blue. After unplugging, it waits for wireless reconnection. Wake the controller with a brief press of A if necessary.

In our Bluetooth test, Steam detected one Xbox 360 controller. When using USB, Steam can also see the physical Nintendo controller directly. To use Steam Input's Nintendo layout, exit the bridge from the tray and then play over USB. If both are enabled at the same time, some games may respond to inputs twice.

## Verify input and check status

Exit Steam and other controller tools first. Press `Win + R`, type `joy.cpl`, select the Xbox 360 controller, and open "Properties → Test." Press the face buttons and move the sticks. The buttons and axes on screen should change accordingly. Face buttons map by physical position to the Xbox layout. For example, Nintendo's top X corresponds to Xbox Y. GL maps to Xbox X, and GR maps to Xbox A. XInput output covers standard buttons, both sticks, triggers, and game rumble. Raw gyro data, the separate C button, and headset audio are not part of this interface.

| Tray icon | Meaning |
| --- | --- |
| Gray | Waiting for controller or connecting |
| Green | Bluetooth input connected |
| Blue | USB input connected |
| Orange | Connection or virtual driver error. Click the icon to view the connection log |

Click the tray icon to exit and release the virtual controller. The two language editions share pairing records. Run only one at a time. When switching editions, exit the current one first, then start the EXE in the other bundle. The current user's configuration and logs are stored in `%LOCALAPPDATA%\Switch2ProBridge`.

## Compatibility

The target platform is Windows x64. Wireless requires an adapter that supports Bluetooth LE. Initial pairing, reconnection, and starting input from a newly plugged-in USB controller have been verified on Windows 10 22H2, an RZ616 Bluetooth adapter, and an original second-generation Pro Controller. Wired mode was measured at about 250 input reports per second. This is the sampling rate. Other Bluetooth chips and Windows 11 still need on-device verification.
