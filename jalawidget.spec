# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['jalawidget.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('iran-calendar-events.json', '.'),
        ('assets/khayyam-icon.png', 'assets'),
        ('assets/fonts/Vazirmatn-FD-Medium.ttf', 'assets/fonts'),
        ('assets/fonts/OFL.txt', 'assets/fonts'),
    ],
    hiddenimports=['pystray._win32'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='jalawidget',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    icon='assets/khayyam-icon.ico',
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
