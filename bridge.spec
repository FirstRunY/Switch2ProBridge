from importlib import metadata
from pathlib import Path
import sys
from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH)
data = [(str(root / "icons"), "icons"), (str(root / "licenses"), "licenses"),
        (str(root / "LICENSE"), "licenses/project"),
        (str(Path(sys.base_prefix) / "LICENSE.txt"), "licenses/CPython")]
for name in ("bleak", "async-timeout", "typing-extensions"):
    dist = metadata.distribution(name)
    for file in dist.files or ():
        if file.name.upper().startswith(("LICENSE", "COPYING")):
            data.append((str(dist.locate_file(file)), "licenses/" + name))

a = Analysis([str(root / "probridge.py")], pathex=[str(root)],
             binaries=[(str(root / "vendor" / "ViGEmClient.dll"), "vendor")],
             datas=data, hiddenimports=collect_submodules("winrt") + collect_submodules("bleak.backends.winrt"),
             excludes=["tkinter", "PIL", "setuptools", "pytest", "objc", "dbus_fast"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Switch2ProBridge",
          console=False, upx=False, icon=str(root / "icons" / "ble.ico"))
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="Switch2ProBridge")
