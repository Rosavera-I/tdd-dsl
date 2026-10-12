from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass

from .ast import Case, Diagnostic, Document, MockServer, MockStub, Step, Target
from .validator import validate_document


_TARGET_RE = re.compile(r"^target\s+([A-Za-z_][A-Za-z0-9_-]*)\s+(.+)$")
_CASE_RE = re.compile(r"^case\s+(.+):$")
_WHEN_RE = re.compile(r"^when\s+call\s+(.+)$")
_MOCK_SERVER_RE = re.compile(r'^mock\s+server\s+("(?:[^"\\]|\\.)*")\s+as\s+([A-Za-z_][A-Za-z0-9_]*):$')
_STUB_RE = re.compile(r"^stub\s+(.+):$")


@dataclass(frozen=True)
class ParseResult:
    document: Document | None
    diagnostics: tuple[Diagnostic, ...]

    @property
    def ok(self) -> bool:
        return self.document is not None and not self.diagnostics


@dataclass(frozen=True)
class _Line:
    number: int
    indent: int
    text: str


def parse_text(text: str) -> ParseResult:
    parser = _Parser(_logical_lines(text))
    return parser.parse()


def _logical_lines(text: str) -> list[_Line]:
    lines: list[_Line] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        lines.append(_Line(number=number, indent=indent, text=raw.strip()))
    return lines


def _parse_json_string(raw: str, line: int, column: int) -> tuple[str | None, Diagnostic | None]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, Diagnostic(line, column + exc.pos, f"expected quoted string: {exc.msg}")
    if not isinstance(value, str):
        return None, Diagnostic(line, column, "expected quoted string")
    return value, None


def _reject_json_constant(token: str) -> object:
    raise ValueError(f"non-finite JSON number {token!r}")


def _finite_json_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"non-finite JSON number {token!r}")
    # Inspect only the significand: nonzero exponent digits do not make 0e-999
    # a nonzero value. Preserve actual signed zero and representable subnormals.
    if value == 0.0 and any(char in "123456789" for char in token.lower().partition("e")[0]):
        raise ValueError(f"JSON number {token!r} underflows to zero")
    return value


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key {key!r}")
        result[key] = value
    return result


class _Parser:
    def __init__(self, lines: list[_Line]) -> None:
        self.lines = lines
        self.index = 0
        self.diagnostics: list[Diagnostic] = []

    def parse(self) -> ParseResult:
        suite = ""
        targets: list[Target] = []
        cases: list[Case] = []
        mocks: list[MockServer] = []

        while self.index < len(self.lines):
            line = self._peek()
            if line.indent != 0:
                self._error(line, "expected top-level 'suite', 'target', 'mock server', or 'case'")
                self.index += 1
                continue

            if line.text.startswith("suite "):
                if suite:
                    self._error(line, "only one suite is allowed")
                    self.index += 1
                    continue
                parsed, diagnostic = _parse_json_string(line.text.removeprefix("suite ").strip(), line.number, line.indent + 7)
                if diagnostic:
                    self.diagnostics.append(diagnostic)
                else:
                    suite = parsed or ""
                self.index += 1
                continue

            target_match = _TARGET_RE.match(line.text)
            if target_match:
                language, raw_module = target_match.groups()
                module, diagnostic = _parse_json_string(raw_module.strip(), line.number, line.indent + line.text.index(raw_module) + 1)
                if diagnostic:
                    self.diagnostics.append(diagnostic)
                else:
                    targets.append(Target(language=language, module=module or "", line=line.number, column=1))
                self.index += 1
                continue

            mock_match = _MOCK_SERVER_RE.match(line.text)
            if mock_match:
                mock = self._parse_mock_server(line, mock_match.group(1), mock_match.group(2))
                if mock:
                    mocks.append(mock)
                continue

            case_match = _CASE_RE.match(line.text)
            if case_match:
                if not suite:
                    self._error(line, "case requires a preceding suite")
                if not targets:
                    self._error(line, "case requires at least one preceding target")
                case = self._parse_case(line, case_match.group(1))
                if case:
                    cases.append(case)
                continue

            self._error(line, "expected top-level 'suite', 'target', 'mock server', or 'case'")
            self.index += 1

        if not suite:
            self.diagnostics.append(Diagnostic(1, 1, "document requires a suite"))
        if not targets:
            self.diagnostics.append(Diagnostic(1, 1, "document requires at least one target"))
        if not cases:
            self.diagnostics.append(Diagnostic(1, 1, "document requires at least one case"))

        document = None if self.diagnostics else Document(suite=suite, targets=tuple(targets), cases=tuple(cases), mocks=tuple(mocks))
        if document is not None:
            self.diagnostics.extend(validate_document(document))
            if self.diagnostics:
                document = None
        return ParseResult(document=document, diagnostics=tuple(self.diagnostics))

    def _parse_case(self, header: _Line, raw_name: str) -> Case | None:
        name, diagnostic = _parse_json_string(raw_name.strip(), header.number, header.indent + 6)
        if diagnostic:
            self.diagnostics.append(diagnostic)
            name = ""

        self.index += 1
        steps: list[Step] = []
        while self.index < len(self.lines):
            line = self._peek()
            if line.indent == 0:
                break
            if line.indent != 2:
                self._error(line, "case steps must be indented by two spaces")
                self.index += 1
                continue

            if line.text == "given input:":
                value = self._parse_json_block(line, "given input")
                if value is not _Missing:
                    steps.append(Step("given_input", value, line.number, line.indent + 1))
                continue

            if line.text == "given args:":
                value = self._parse_json_block(line, "given args")
                if value is not _Missing:
                    steps.append(Step("given_args", value, line.number, line.indent + 1))
                continue

            when_match = _WHEN_RE.match(line.text)
            if when_match:
                call, when_diag = _parse_json_string(when_match.group(1).strip(), line.number, line.indent + line.text.index(when_match.group(1)) + 1)
                if when_diag:
                    self.diagnostics.append(when_diag)
                else:
                    steps.append(Step("when_call", call or "", line.number, line.indent + 1))
                self.index += 1
                continue

            if line.text == "then equals:":
                value = self._parse_json_block(line, "then equals")
                if value is not _Missing:
                    steps.append(Step("then_equals", value, line.number, line.indent + 1))
                continue

            if line.text == "then error:":
                value = self._parse_json_block(line, "then error")
                if value is not _Missing:
                    steps.append(Step("then_error", value, line.number, line.indent + 1))
                continue

            self._error(line, "expected 'given input:', 'given args:', 'when call \"name\"', 'then equals:', or 'then error:'")
            self.index += 1

        first_by_kind: dict[str, Step] = {}
        labels_by_kind = {
            "given_input": "given input",
            "given_args": "given args",
            "when_call": "when call",
            "then_equals": "then equals",
            "then_error": "then error",
        }
        for step in steps:
            first = first_by_kind.get(step.kind)
            if first is None:
                first_by_kind[step.kind] = step
                continue
            self.diagnostics.append(
                Diagnostic(
                    step.line,
                    step.column,
                    f"case '{name}' has duplicate {labels_by_kind[step.kind]}; first declared at line {first.line}",
                )
            )

        found = set(first_by_kind)
        has_input = "given_input" in found
        has_args = "given_args" in found
        if has_input and has_args:
            second = first_by_kind["given_args"] if first_by_kind["given_input"].line < first_by_kind["given_args"].line else first_by_kind["given_input"]
            self.diagnostics.append(
                Diagnostic(
                    second.line,
                    second.column,
                    f"case '{name}' cannot declare both given input and given args",
                )
            )
        elif not has_input and not has_args:
            self.diagnostics.append(
                Diagnostic(header.number, header.indent + 1, f"case '{name}' requires given input or given args")
            )

        for kind, label in (
            ("when_call", "when call"),
        ):
            if kind not in found:
                self.diagnostics.append(Diagnostic(header.number, header.indent + 1, f"case '{name}' requires {label}"))

        if "then_equals" in found and "then_error" in found:
            second = max(first_by_kind["then_equals"], first_by_kind["then_error"], key=lambda step: step.line)
            self.diagnostics.append(Diagnostic(second.line, second.column, f"case '{name}' cannot declare both then equals and then error"))
        elif not ({"then_equals", "then_error"} & found):
            self.diagnostics.append(Diagnostic(header.number, header.indent + 1, f"case '{name}' requires then equals or then error"))

        return Case(name=name or "<invalid>", steps=tuple(steps), line=header.number, column=header.indent + 1)

    def _parse_mock_server(self, header: _Line, raw_name: str, alias: str) -> MockServer | None:
        name, diagnostic = _parse_json_string(raw_name, header.number, header.indent + 13)
        if diagnostic:
            self.diagnostics.append(diagnostic)
            name = ""

        self.index += 1
        stubs: list[MockStub] = []
        while self.index < len(self.lines):
            line = self._peek()
            if line.indent == 0:
                break
            if line.indent != 2:
                self._error(line, "mock server entries must be indented by two spaces")
                self.index += 1
                continue

            stub_match = _STUB_RE.match(line.text)
            if stub_match:
                stub = self._parse_stub(line, stub_match.group(1))
                if stub:
                    stubs.append(stub)
                continue

            self._error(line, "expected 'stub \"name\":' inside mock server")
            self.index += 1

        if not stubs:
            self._error(header, f"mock server '{name}' requires at least one stub")

        return MockServer(
            name=name or "<invalid>",
            alias=alias,
            stubs=tuple(stubs),
            line=header.number,
            column=header.indent + 1,
        )

    def _parse_stub(self, header: _Line, raw_name: str) -> MockStub | None:
        name, diagnostic = _parse_json_string(raw_name.strip(), header.number, header.indent + 6)
        if diagnostic:
            self.diagnostics.append(diagnostic)
            name = ""

        self.index += 1
        request: object = _Missing
        response: object = _Missing
        while self.index < len(self.lines):
            line = self._peek()
            if line.indent <= header.indent:
                break
            if line.indent != 4:
                self._error(line, "stub steps must be indented by four spaces")
                self.index += 1
                continue

            if line.text == "when request:":
                value = self._parse_json_block(line, "when request")
                if value is not _Missing:
                    if request is not _Missing:
                        self._error(line, f"stub '{name}' has duplicate when request")
                    else:
                        request = value
                continue

            if line.text == "then return:":
                value = self._parse_json_block(line, "then return")
                if value is not _Missing:
                    if response is not _Missing:
                        self._error(line, f"stub '{name}' has duplicate then return")
                    else:
                        response = value
                continue

            self._error(line, "expected 'when request:' or 'then return:' inside stub")
            self.index += 1

        if request is _Missing:
            self._error(header, f"stub '{name}' requires when request")
        if response is _Missing:
            self._error(header, f"stub '{name}' requires then return")

        return MockStub(
            name=name or "<invalid>",
            request=None if request is _Missing else request,
            response=None if response is _Missing else response,
            line=header.number,
            column=header.indent + 1,
        )

    def _parse_json_block(self, header: _Line, label: str) -> object:
        self.index += 1
        payload: list[str] = []
        while self.index < len(self.lines):
            line = self._peek()
            if line.indent <= header.indent:
                break
            if line.indent < header.indent + 2:
                self._error(line, f"{label} JSON must be indented below the step")
                self.index += 1
                continue
            payload.append(" " * (line.indent - header.indent - 2) + line.text)
            self.index += 1

        if not payload:
            self._error(header, f"{label} requires an indented JSON payload")
            return _Missing

        raw = "\n".join(payload)
        try:
            return json.loads(
                raw,
                parse_constant=_reject_json_constant,
                parse_float=_finite_json_float,
                object_pairs_hook=_unique_json_object,
            )
        except json.JSONDecodeError as exc:
            self.diagnostics.append(Diagnostic(header.number + 1, exc.pos + 1, f"invalid JSON for {label}: {exc.msg}"))
            return _Missing
        except ValueError as exc:
            self._error(header, f"invalid JSON for {label}: {exc}")
            return _Missing

    def _peek(self) -> _Line:
        return self.lines[self.index]

    def _error(self, line: _Line, message: str) -> None:
        self.diagnostics.append(Diagnostic(line.number, line.indent + 1, message))


class _MissingValue:
    pass


_Missing = _MissingValue()
