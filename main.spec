# -*- mode: python ; coding: utf-8 -*-
import sys
from PyInstaller.utils.hooks import collect_all

datas = [('avatars', 'avatars'), ('display_config.json', '.'), ('model', 'model')]
binaries = []
hiddenimports = []
tmp_ret = collect_all('funasr')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('modelscope')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    [],
    exclude_binaries=True,
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='main',
)

if sys.platform == 'darwin':
    from PyInstaller.building.osx import BUNDLE

    app = BUNDLE(
        coll,
        name='main.app',
        icon=None,
        bundle_identifier=None,
        info_plist={
            "NSMicrophoneUsageDescription": "语音输入功能需要使用麦克风来识别你的说话内容。",
            "NSCameraUsageDescription": "视频通话功能需要使用摄像头来采集画面。",
        },
    )
