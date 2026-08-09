# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

block_cipher = None
root = Path(SPECPATH).resolve()
entry = root / "scripts" / "pyinstaller_entry.py"

a = Analysis(
    [str(entry)],
    pathex=[str(root / "src")],
    binaries=[],
    datas=[],
    hiddenimports=[
        "tdd_dsl",
        "tdd_dsl.cli",
        "tdd_dsl.parser",
        "tdd_dsl.validator",
        "tdd_dsl.runner",
        "tdd_dsl.runtime",
        "tdd_dsl.lsp",
        "tdd_dsl.ast",
        "tdd_dsl.emitters",
        "tdd_dsl.emitters.pytest",
        "tdd_dsl.emitters.vitest",
        "tdd_dsl.emitters.junit",
        "tdd_dsl.emitters.kotlin",
        "tdd_dsl.emitters.gotest",
        "tdd_dsl.emitters.rust",
        "tdd_dsl.emitters.odin",
        "tdd_dsl.emitters.xunit",
        "tdd_dsl.emitters.swift",
        "tdd_dsl.emitters.lua",
        "tdd_dsl.emitters.ruby",
        "tdd_dsl.emitters.vibrissa",
        "tdd_dsl.wire",
        "tdd_dsl.wire.ir",
        "tdd_dsl.wire.manifest",
        "tdd_dsl.wire.provider",
        "tdd_dsl.wire.runtime",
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
    name="tdd-dsl",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
