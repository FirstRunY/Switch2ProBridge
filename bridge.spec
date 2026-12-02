from importlib import metadata
from pathlib import Path
import argparse
import shutil
import sys
from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH)
args = argparse.ArgumentParser()
args.add_argument("--edition", required=True, choices=["en", "zh-CN"])
edition = args.parse_args().edition
source = root / "build" / edition / "sources"
source.mkdir(parents=True, exist_ok=True)
for module in root.glob("*.py"):
    shutil.copyfile(module, source / module.name)
if edition == "en":
    shutil.copyfile(root / "editions/en/ui_strings.py", source / "ui_strings.py")
data = [(str(root / "icons"), "icons"), (str(root / "licenses"), "licenses"),
        (str(root / "LICENSE"), "licenses/project"),
        (str(Path(sys.base_prefix) / "LICENSE.txt"), "licenses/CPython")]
for name in ("bleak", "async-timeout", "typing-extensions"):
    dist = metadata.distribution(name)
    for file in dist.files or ():
        if file.name.upper().startswith(("LICENSE", "COPYING")):
            data.append((str(dist.locate_file(file)), "licenses/" + name))

a = Analysis([str(source / "probridge.py")], pathex=[str(source)],
             binaries=[(str(root / "vendor" / "ViGEmClient.dll"), "vendor")],
             datas=data, hiddenimports=collect_submodules("winrt") + collect_submodules("bleak.backends.winrt"),
             excludes=["tkinter", "PIL", "setuptools", "pytest", "objc", "dbus_fast"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Switch2ProBridge",
          console=False, upx=False, icon=str(root / "icons" / "ble.ico"))
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="Switch2ProBridge")
