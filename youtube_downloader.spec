# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for YouTube Downloader GUI

from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

# CustomTkinter ships its themes and fonts as data files; without these the
# packaged exe starts and then dies looking for its theme json.
ctk_datas = collect_data_files('customtkinter')

a = Analysis(
    ['run_gui.py'],
    pathex=[],
    binaries=[],
    datas=ctk_datas,
    hiddenimports=[
        'yt_dlp',
        'ffmpeg',
        'tkinter',
        'customtkinter',
        'PIL',
        'threading',
        'pathlib',
    ],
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
    name='YouTube_Downloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon path here if you have one: icon='icon.ico'
)
