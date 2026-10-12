from __future__ import annotations

import keyword

from .ast import Case, Diagnostic, Document, MockServer


SUPPORTED_TARGETS = frozenset({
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
})


def validate_document(document: Document) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    diagnostics.extend(_duplicate_case_diagnostics(document.cases))
    diagnostics.extend(_unsupported_target_diagnostics(document))
    diagnostics.extend(_given_args_shape_diagnostics(document.cases))
    diagnostics.extend(_backend_input_shape_diagnostics(document))
    diagnostics.extend(_error_expectation_diagnostics(document))
    diagnostics.extend(_mock_server_diagnostics(document.mocks))
    return tuple(diagnostics)


def _error_expectation_diagnostics(document: Document) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    for case in document.cases:
        step = case.step("then_error")
        if step is None:
            continue
        if {target.language for target in document.targets} != {"vibrissa"}:
            diagnostics.append(Diagnostic(step.line, step.column, "then error currently requires a vibrissa-only contract"))
        value = step.value
        if not isinstance(value, dict) or not value or set(value) - {"code", "message"}:
            diagnostics.append(Diagnostic(step.line, step.column, "then error requires a JSON object with code and/or message only"))
            continue
        if any(not isinstance(item, str) or not item.strip() for item in value.values()):
            diagnostics.append(Diagnostic(step.line, step.column, "then error code and message must be nonempty strings"))
    return tuple(diagnostics)


def _duplicate_case_diagnostics(cases: tuple[Case, ...]) -> tuple[Diagnostic, ...]:
    seen: dict[str, Case] = {}
    diagnostics: list[Diagnostic] = []
    for case in cases:
        first = seen.get(case.name)
        if first is None:
            seen[case.name] = case
            continue
        diagnostics.append(
            Diagnostic(
                case.line,
                case.column,
                f"duplicate case name {case.name!r}; first declared at line {first.line}",
            )
        )
    return tuple(diagnostics)


def _unsupported_target_diagnostics(document: Document) -> tuple[Diagnostic, ...]:
    return tuple(
        Diagnostic(target.line, target.column, f"unsupported target {target.language!r}")
        for target in document.targets
        if target.language not in SUPPORTED_TARGETS
    )


def _given_args_shape_diagnostics(cases: tuple[Case, ...]) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    for case in cases:
        step = case.step("given_args")
        if step is None:
            continue
        if not isinstance(step.value, list):
            diagnostics.append(
                Diagnostic(
                    step.line,
                    step.column,
                    f"given args must be a JSON array in case {case.name!r}",
                )
            )
    return tuple(diagnostics)


def _backend_input_shape_diagnostics(document: Document) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    target_languages = {target.language for target in document.targets}
    if "python" in target_languages:
        diagnostics.extend(_python_input_shape_diagnostics(document.cases))
    if "vibrissa" in target_languages:
        diagnostics.extend(_vibrissa_input_shape_diagnostics(document.cases))
    return tuple(diagnostics)


def _python_input_shape_diagnostics(cases: tuple[Case, ...]) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    for case in cases:
        step = case.step("given_input")
        if step is None or not isinstance(step.value, dict):
            continue
        invalid_keys = [
            key
            for key in step.value
            if not isinstance(key, str) or not key.isidentifier() or keyword.iskeyword(key)
        ]
        if invalid_keys:
            diagnostics.append(
                Diagnostic(
                    step.line,
                    step.column,
                    f"python target requires object input keys to be valid parameter names in case {case.name!r}",
                )
            )
    return tuple(diagnostics)


_HTTP_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"})


def _mock_server_diagnostics(mocks: tuple[MockServer, ...]) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    seen_names: dict[str, MockServer] = {}
    seen_aliases: dict[str, MockServer] = {}
    for mock in mocks:
        first = seen_names.get(mock.name)
        if first is None:
            seen_names[mock.name] = mock
        else:
            diagnostics.append(
                Diagnostic(
                    mock.line,
                    mock.column,
                    f"duplicate mock server name {mock.name!r}; first declared at line {first.line}",
                )
            )
        first_alias = seen_aliases.get(mock.alias)
        if first_alias is None:
            seen_aliases[mock.alias] = mock
        else:
            diagnostics.append(
                Diagnostic(
                    mock.line,
                    mock.column,
                    f"duplicate mock server alias {mock.alias!r}; first declared at line {first_alias.line}",
                )
            )
        diagnostics.extend(_mock_stub_diagnostics(mock))
    return tuple(diagnostics)


def _mock_stub_diagnostics(mock: MockServer) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    seen: dict[str, int] = {}
    for stub in mock.stubs:
        first_line = seen.get(stub.name)
        if first_line is None:
            seen[stub.name] = stub.line
        else:
            diagnostics.append(
                Diagnostic(
                    stub.line,
                    stub.column,
                    f"duplicate stub name {stub.name!r} in mock server {mock.name!r}; first declared at line {first_line}",
                )
            )

        if stub.request is not None:
            diagnostics.extend(_stub_request_diagnostics(mock, stub))
        if stub.response is not None:
            diagnostics.extend(_stub_response_diagnostics(mock, stub))
    return tuple(diagnostics)


def _stub_request_diagnostics(mock: MockServer, stub) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    location = f"stub {stub.name!r} in mock server {mock.name!r}"
    if not isinstance(stub.request, dict):
        return (Diagnostic(stub.line, stub.column, f"when request must be a JSON object in {location}"),)

    method = stub.request.get("method")
    if not isinstance(method, str) or method.upper() not in _HTTP_METHODS:
        diagnostics.append(
            Diagnostic(stub.line, stub.column, f"when request requires a valid HTTP method in {location}")
        )
    path = stub.request.get("path")
    if not isinstance(path, str) or not path.startswith("/"):
        diagnostics.append(
            Diagnostic(stub.line, stub.column, f"when request requires a path starting with '/' in {location}")
        )
    headers = stub.request.get("headers")
    if headers is not None and not (
        isinstance(headers, dict) and all(isinstance(value, str) for value in headers.values())
    ):
        diagnostics.append(
            Diagnostic(stub.line, stub.column, f"when request headers must be an object of strings in {location}")
        )
    return tuple(diagnostics)


def _stub_response_diagnostics(mock: MockServer, stub) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    location = f"stub {stub.name!r} in mock server {mock.name!r}"
    if not isinstance(stub.response, dict):
        return (Diagnostic(stub.line, stub.column, f"then return must be a JSON object in {location}"),)

    status = stub.response.get("status")
    if status is not None and (not isinstance(status, int) or isinstance(status, bool) or not 100 <= status <= 599):
        diagnostics.append(
            Diagnostic(stub.line, stub.column, f"then return status must be an HTTP status code in {location}")
        )
    headers = stub.response.get("headers")
    if headers is not None and not (
        isinstance(headers, dict) and all(isinstance(value, str) for value in headers.values())
    ):
        diagnostics.append(
            Diagnostic(stub.line, stub.column, f"then return headers must be an object of strings in {location}")
        )
    return tuple(diagnostics)


def _vibrissa_input_shape_diagnostics(cases: tuple[Case, ...]) -> tuple[Diagnostic, ...]:
    diagnostics: list[Diagnostic] = []
    for case in cases:
        args = case.step("given_args")
        if args is not None:
            diagnostics.append(
                Diagnostic(
                    args.line,
                    args.column,
                    f"vibrissa target does not support given args; use given input with a JSON object in case {case.name!r}",
                )
            )
        given = case.step("given_input")
        if given is not None and not isinstance(given.value, dict):
            diagnostics.append(
                Diagnostic(
                    given.line,
                    given.column,
                    f"vibrissa target requires given input to be a JSON object in case {case.name!r}",
                )
            )
        when = case.step("when_call")
        if when is not None and not str(when.value):
            diagnostics.append(
                Diagnostic(
                    when.line,
                    when.column,
                    f"vibrissa target requires a non-empty when call in case {case.name!r}",
                )
            )
    return tuple(diagnostics)
