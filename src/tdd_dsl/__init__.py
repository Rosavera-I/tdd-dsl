"""LLM-friendly TDD DSL parser and emitters."""

from __future__ import annotations

from pathlib import Path

from .ast import Case, Diagnostic, Document, MockServer, MockStub, Step, Target
from .parser import ParseResult, parse_text
from .runtime import MockServerHarness, RequestMatcher, Stub, StubResponse, VerificationResult
from .validator import validate_document

__all__ = [
    "Case",
    "Diagnostic",
    "Document",
    "MockServer",
    "MockServerHarness",
    "MockStub",
    "ParseResult",
    "RequestMatcher",
    "Step",
    "Stub",
    "StubResponse",
    "Target",
    "VerificationResult",
    "emit",
    "parse",
    "parse_text",
    "validate",
]


def parse(source: str | Path) -> Document:
    """Parse a .tdd contract into a Document.

    Accepts a path to a .tdd file, or DSL source text. Raises ValueError
    with the collected diagnostics if the contract does not parse cleanly.
    """
    text = str(source)
    if isinstance(source, Path) or ("\n" not in text and text.endswith(".tdd")):
        path = Path(source)
        if path.is_file():
            text = path.read_text(encoding="utf-8")

    result = parse_text(text)
    if result.document is None:
        rendered = "\n".join(
            f"{diagnostic.line}:{diagnostic.column}: {diagnostic.message}" for diagnostic in result.diagnostics
        )
        raise ValueError(f"contract failed to parse:\n{rendered}")
    return result.document


def validate(document: Document) -> tuple[Diagnostic, ...]:
    """Return semantic diagnostics for a parsed Document (empty when valid)."""
    return validate_document(document)


def emit(document: Document, target: str, source_path: str | None = None) -> str:
    """Emit test source for a target language from a parsed Document."""
    from .emitters.gotest import emit_gotest
    from .emitters.junit import emit_junit
    from .emitters.kotlin import emit_kotlin
    from .emitters.lua import emit_lua
    from .emitters.odin import emit_odin
    from .emitters.pytest import emit_pytest
    from .emitters.ruby import emit_rspec
    from .emitters.rust import emit_rust
    from .emitters.swift import emit_swift
    from .emitters.vibrissa import emit_vibrissa
    from .emitters.vitest import emit_vitest
    from .emitters.xunit import emit_xunit
    from .emitters.zig import emit_zig

    if target == "python":
        return emit_pytest(document, source_path=source_path)
    if target == "typescript":
        return emit_vitest(document)
    if target == "vibrissa":
        return emit_vibrissa(document)

    emitters = {
        "java": emit_junit,
        "kotlin": emit_kotlin,
        "go": emit_gotest,
        "rust": emit_rust,
        "odin": emit_odin,
        "csharp": emit_xunit,
        "swift": emit_swift,
        "lua": emit_lua,
        "ruby": emit_rspec,
        "zig": emit_zig,
    }
    emitter = emitters.get(target)
    if emitter is None:
        raise ValueError(f"unsupported emit target: {target}")
    return emitter(document, target_name=target, source_path=source_path)
