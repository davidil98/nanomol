# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Nanomol Keithley Driver.

Builds a single-file, windowed ``nanomol.exe``.

The ``.ui`` files are loaded at runtime with ``uic.loadUi()``, so they are
collected as package data. The instrument config (``nanomol_config.txt``) is
read from next to the executable, not bundled: see ``LabSession.from_file``.
"""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# the .ui files live next to the .py modules and are loaded at runtime
datas = collect_data_files('nanomol', includes=['**/*.ui'])

hiddenimports = []
# pyvisa-py (USB without NI-VISA) is optional: collect it when it is installed
try:
    hiddenimports += collect_submodules('pyvisa_py')
except Exception:
    pass

a = Analysis(
    ['packaging/launcher.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='nanomol',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,               # --windowed: no console on Windows
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
