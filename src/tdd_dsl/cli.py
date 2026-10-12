from __future__ import annotations

import argparse
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from .emitters.gotest import emit_gotest
from .emitters.junit import emit_junit
from .emitters.kotlin import emit_kotlin
from .emitters.lua import emit_lua
from .emitters.odin import emit_odin
from .emitters.pytest import emit_pytest
from .emitters.ruby import emit_rspec
from .emitters.rust import emit_rust
from .emitters.swift import emit_swift
from .emitters.vibrissa import emit_vibrissa, emit_vibrissa_files
from .emitters.vitest import emit_vitest
from .emitters.xunit import emit_xunit
from .emitters.zig import emit_zig
from .lsp import main as lsp_main
from .parser import parse_text
from .runner import run_file

_EMIT_TARGETS = [
    "python",
    "typescript",
    "java",
    "kotlin",
    "go",
    "rust",
    "odin",
    "csharp",
    "swift",
    "lua",
    "ruby",
    "zig",
    "vibrissa",
]
# Targets run_file() can actually execute; the remaining emit targets are emit-only.
_RUN_TARGETS = [
    "python",
    "typescript",
    "go",
    "rust",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tdd-dsl")
    subcommands = parser.add_subparsers(dest="command", required=True)

    validate = subcommands.add_parser("validate", help="validate a .tdd file")
    validate.add_argument("file", type=Path)
    validate.add_argument("--json", action="store_true", help="print parsed AST as JSON")
    validate.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="print validation diagnostics as text or LSP-compatible JSON",
    )

    emit = subcommands.add_parser("emit", help="emit tests from a .tdd file")
    emit.add_argument("file", type=Path)
    emit.add_argument("--target", choices=_EMIT_TARGETS, required=True)
    emit.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="write one Vibrissa case JSON file per case (vibrissa target only)",
    )

    run = subcommands.add_parser("run", help="generate and run tests from a .tdd file")
    run.add_argument("file", type=Path)
    run.add_argument("--target", choices=_RUN_TARGETS, required=True)
    run.add_argument("--cwd", type=Path, default=None, help="working directory for the generated test process")

    discover = subcommands.add_parser("discover", help="discover and validate .tdd files matching a pattern")
    discover.add_argument("pattern", help="glob pattern to match .tdd files (e.g., 'tests/**/*.tdd')")
    discover.add_argument("--format", choices=["text", "json"], default="text", help="output format")

    wire = subcommands.add_parser("wire", help="mock server (wire) tooling")
    wire_subcommands = wire.add_subparsers(dest="wire_command", required=True)
    wire_emit = wire_subcommands.add_parser("emit", help="emit WireIR JSON from mock server blocks")
    wire_emit.add_argument("file", type=Path)
    wire_emit.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="write one <alias>.wire.json per mock server instead of printing to stdout",
    )

    subcommands.add_parser("lsp", help="run the experimental Language Server Protocol server over stdio")

    args = parser.parse_args(argv)
    if args.command == "validate":
        if args.json and args.format == "json":
            parser.error("validate --json cannot be combined with --format json")
        return _validate(args.file, args.json, args.format)
    if args.command == "emit":
        if args.out_dir is not None and args.target != "vibrissa":
            parser.error("--out-dir is only valid with --target vibrissa")
        return _emit(args.file, args.target, out_dir=args.out_dir)
    if args.command == "run":
        return _run(args.file, args.target, args.cwd)
    if args.command == "discover":
        return _discover(args.pattern, args.format)
    if args.command == "wire":
        return _wire_emit(args.file, args.out_dir)
    if args.command == "lsp":
        return lsp_main()

    parser.error(f"unknown command: {args.command}")
    return 2


def _validate(path: Path, print_json: bool, output_format: str) -> int:
    result = parse_text(path.read_text(encoding="utf-8"))
    if result.diagnostics:
        if output_format == "json":
            print(json.dumps(_lsp_diagnostics_payload(path, result.diagnostics), indent=2, sort_keys=True))
            return 1
        for diagnostic in result.diagnostics:
            print(f"{path}:{diagnostic.line}:{diagnostic.column}: {diagnostic.message}")
        return 1

    if output_format == "json":
        print(json.dumps(_lsp_diagnostics_payload(path, ()), indent=2, sort_keys=True))
        return 0

    if print_json and result.document is not None:
        print(json.dumps(_to_jsonable(result.document), indent=2, sort_keys=True))
    else:
        print(f"{path}: ok")
    return 0


def _emit(path: Path, target: str, out_dir: Path | None = None) -> int:
    result = parse_text(path.read_text(encoding="utf-8"))
    if result.diagnostics:
        for diagnostic in result.diagnostics:
            print(f"{path}:{diagnostic.line}:{diagnostic.column}: {diagnostic.message}")
        return 1

    assert result.document is not None
    if target == "vibrissa":
        return _emit_vibrissa(result.document, out_dir)
    if target == "python":
        print(emit_pytest(result.document), end="")
        return 0
    if target == "typescript":
        print(emit_vitest(result.document), end="")
        return 0
    if target == "java":
        print(emit_junit(result.document, target_name="java", source_path=str(path) if path else None), end="")
        return 0
    if target == "go":
        print(emit_gotest(result.document, target_name="go", source_path=str(path) if path else None), end="")
        return 0
    if target == "rust":
        print(emit_rust(result.document, target_name="rust", source_path=str(path) if path else None), end="")
        return 0
    if target == "odin":
        print(emit_odin(result.document, target_name="odin", source_path=str(path) if path else None), end="")
        return 0
    if target == "csharp":
        print(emit_xunit(result.document, target_name="csharp", source_path=str(path) if path else None), end="")
        return 0
    if target == "swift":
        print(emit_swift(result.document, target_name="swift", source_path=str(path) if path else None), end="")
        return 0
    if target == "kotlin":
        print(emit_kotlin(result.document, target_name="kotlin", source_path=str(path) if path else None), end="")
        return 0
    if target == "lua":
        print(emit_lua(result.document, target_name="lua", source_path=str(path) if path else None), end="")
        return 0
    if target == "ruby":
        print(emit_rspec(result.document, target_name="ruby", source_path=str(path) if path else None), end="")
        return 0
    if target == "zig":
        print(emit_zig(result.document, target_name="zig", source_path=str(path) if path else None), end="")
        return 0

    print(f"unsupported target: {target}")
    return 2


def _emit_vibrissa(document: Any, out_dir: Path | None) -> int:
    if out_dir is None:
        print(emit_vibrissa(document), end="")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for filename, text in emit_vibrissa_files(document):
        destination = out_dir / filename
        destination.write_text(text, encoding="utf-8", newline="\n")
        try:
            printed = destination.resolve().relative_to(Path.cwd().resolve())
        except ValueError:
            printed = destination
        print(printed)
    return 0


def _wire_emit(path: Path, out_dir: Path | None) -> int:
    from .wire import document_to_wire_irs

    result = parse_text(path.read_text(encoding="utf-8"))
    if result.diagnostics:
        for diagnostic in result.diagnostics:
            print(f"{path}:{diagnostic.line}:{diagnostic.column}: {diagnostic.message}")
        return 1

    assert result.document is not None
    wire_irs = document_to_wire_irs(result.document, source_path=path.as_posix())
    if not wire_irs:
        print(f"{path}: no mock server blocks to emit")
        return 1

    if out_dir is None:
        payload = {alias: ir.to_dict() for alias, ir in wire_irs.items()}
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    for alias in sorted(wire_irs):
        destination = out_dir / f"{alias}.wire.json"
        destination.write_text(wire_irs[alias].to_json() + "\n", encoding="utf-8")
        try:
            printed = destination.resolve().relative_to(Path.cwd().resolve())
        except ValueError:
            printed = destination
        print(printed)
    return 0


def _run(path: Path, target: str, cwd: Path | None) -> int:
    result = run_file(path, target, cwd=cwd)
    print(result.output, end="")
    return result.exit_code


def _lsp_diagnostics_payload(path: Path, diagnostics: tuple[Any, ...]) -> dict[str, Any]:
    return {
        "diagnostics": [_to_lsp_diagnostic(path, diagnostic) for diagnostic in diagnostics],
    }


def _to_lsp_diagnostic(path: Path, diagnostic: Any) -> dict[str, Any]:
    return {
        "file": str(path),
        "line": diagnostic.line,
        "column": diagnostic.column,
        "severity": "error",
        "message": diagnostic.message,
        "suggestedFix": _suggested_fix(diagnostic.message),
    }


def _suggested_fix(message: str) -> str:
    if "requires then equals" in message:
        return "Add a 'then equals:' step with the expected JSON payload."
    if "requires given input or given args" in message:
        return "Add a 'given input:' or 'given args:' step with a JSON payload."
    if "cannot declare both given input and given args" in message:
        return "Keep either 'given input:' (one value) or 'given args:' (positional array), not both."
    if "given args must be a JSON array" in message:
        return "Change 'given args:' to a JSON array of positional arguments."
    if "does not support given args" in message:
        return "Use 'given input:' with a JSON object for vibrissa targets."
    if "requires when call" in message:
        return 'Add a \'when call "functionName"\' step.'
    if "invalid JSON" in message:
        return "Fix the JSON payload so it parses cleanly."
    if "duplicate" in message:
        return "Keep one declaration and remove or rename the duplicate."
    if "unsupported target" in message:
        return "Use one of the supported targets from the emit command."
    return "Review the DSL syntax near this location."


def _discover(pattern: str, output_format: str) -> int:
    import fnmatch
    import os

    # Find all matching .tdd files
    matched_files: list[Path] = []
    if "**" in pattern:
        # Recursive glob
        base_dir = Path(pattern.split("/**")[0]) if pattern.startswith("/") else Path(".")
        rest_pattern = pattern.split("/**", 1)[1] if "/**" in pattern else ""
        for root, _dirs, files in os.walk(base_dir):
            for filename in files:
                if fnmatch.fnmatch(filename, "*.tdd"):
                    full_path = Path(root) / filename
                    # Check if it matches the full pattern
                    try:
                        rel_path = full_path.relative_to(Path.cwd())
                        if fnmatch.fnmatch(str(rel_path), pattern) or fnmatch.fnmatch(str(full_path), pattern):
                            matched_files.append(full_path)
                    except ValueError:
                        # Path not relative to cwd, use absolute check only
                        if fnmatch.fnmatch(str(full_path), pattern):
                            matched_files.append(full_path)
    else:
        # Simple glob
        base_dir = Path(pattern).parent if not pattern.endswith("/") else Path(pattern)
        if not base_dir.exists():
            base_dir = Path(".")
        glob_pattern = Path(pattern).name if not pattern.endswith("/") else "*.tdd"
        matched_files = list(Path(base_dir).glob(glob_pattern))

    # Validate each file
    results: list[dict[str, Any]] = []
    any_failed = False

    for file_path in sorted(matched_files):
        result = parse_text(file_path.read_text(encoding="utf-8"))
        if result.diagnostics:
            any_failed = True
            results.append({
                "file": str(file_path),
                "status": "error",
                "diagnostics": [
                    {
                        "line": d.line,
                        "column": d.column,
                        "message": d.message,
                    }
                    for d in result.diagnostics
                ],
            })
        else:
            results.append({
                "file": str(file_path),
                "status": "ok",
                "case_count": len(result.document.cases) if result.document else 0,
            })

    # Output results
    if output_format == "json":
        print(json.dumps({"files": results, "total": len(results), "failed": sum(1 for r in results if r["status"] == "error")}, indent=2, sort_keys=True))
    else:
        for r in results:
            if r["status"] == "error":
                print(f"{r['file']}: FAILED ({len(r['diagnostics'])} diagnostic(s))")
                for d in r["diagnostics"]:
                    print(f"  {d['line']}:{d['column']}: {d['message']}")
            else:
                print(f"{r['file']}: OK ({r['case_count']} case(s))")
        print(f"\nTotal: {len(results)} file(s), {sum(1 for r in results if r['status'] == 'error')} failed")

    return 1 if any_failed else 0


def _to_jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return _to_jsonable(asdict(value))
    if isinstance(value, tuple):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    return value
