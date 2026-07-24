"""Lower parsed mock server blocks to WireIR.

Each `mock server` block in a .tdd document becomes one WireIR document:
one scenario per server, with a per-server service URL environment
variable (TDD_WIRE_<ALIAS>_URL) that tests read to reach the stub server.
"""

from __future__ import annotations

import json

from ..ast import Document, MockServer
from .ir import RequestPattern, ResponseDefinition, StubDefinition, WireIR


def document_to_wire_irs(document: Document, source_path: str | None = None) -> dict[str, WireIR]:
    """Lower every mock server in a document to WireIR, keyed by alias."""
    return {
        mock.alias: mock_server_to_wire_ir(document, mock, source_path=source_path)
        for mock in document.mocks
    }


def mock_server_to_wire_ir(document: Document, mock: MockServer, source_path: str | None = None) -> WireIR:
    stubs = []
    needs_header_match = False
    for stub in mock.stubs:
        request = stub.request if isinstance(stub.request, dict) else {}
        response = stub.response if isinstance(stub.response, dict) else {}
        headers = request.get("headers") or {}
        if headers:
            needs_header_match = True
        body = request.get("body")
        stubs.append(StubDefinition(
            name=stub.name,
            request=RequestPattern(
                method=str(request.get("method", "GET")).upper(),
                path=str(request.get("path", "/")),
                headers=dict(headers),
                body_pattern=json.dumps(body, sort_keys=True) if body is not None else None,
            ),
            response=ResponseDefinition(
                status=response.get("status", 200),
                headers=dict(response.get("headers") or {}),
                body=response.get("body"),
            ),
            source_file=source_path,
            source_line=stub.line,
        ))

    capabilities = ["EXACT_MATCH", "HTTP_STUBBING"]
    if needs_header_match:
        capabilities.append("HEADER_MATCH")

    return WireIR(
        scenario_name=f"{document.suite}: {mock.name}",
        stubs=stubs,
        required_capabilities=sorted(capabilities),
        service_url_env_var=f"TDD_WIRE_{mock.alias.upper()}_URL",
    )
