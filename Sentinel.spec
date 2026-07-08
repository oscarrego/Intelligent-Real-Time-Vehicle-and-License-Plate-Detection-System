# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

sys.setrecursionlimit(5000)

block_cipher = None

# Collect all resources from ultralytics (includes default.yaml config, models, etc.)
datas, binaries, hiddenimports = collect_all('ultralytics')

# Collect submodules for torch and torchvision
hiddenimports.extend(collect_submodules('torch'))
hiddenimports.extend(collect_submodules('torchvision'))

# Add static assets and default models in the bundle
datas.extend([
    ('assets', 'assets'),
    ('models', 'models'),
])

# Ensure all dependencies are included
hiddenimports.extend([
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'PyQt6.QtSvg',
    'sqlite3',
    'cv2',
    'psutil',
])

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='Sentinel',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Set to True for debugging console output
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icons/app_icon.ico',  # Executable icon file
)
