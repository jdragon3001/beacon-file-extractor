# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:\\py projects local\\beacon file extractor\\src\\beacon_gui.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\py projects local\\beacon file extractor\\src', 'src')],
    hiddenimports=['undetected_chromedriver', 'selenium', 'requests'],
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
    name='BeaconExtractor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='NONE',
)
