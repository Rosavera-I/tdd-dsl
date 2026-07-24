"""Wire test doubles support for tdd-dsl.

Provides HTTP stubbing/mocking infrastructure for integration testing.
This is the canonical implementation — other languages consume via WireIR JSON.
"""

from .ir import WireIR, StubDefinition, RequestPattern, ResponseDefinition, MatcherType
from .lower import document_to_wire_irs, mock_server_to_wire_ir
from .manifest import WireManifest, emit_manifest
from .provider import WireProvider, ProviderCapability, InProcessProvider
from .runtime import MockServerHarness, RequestMatcher, Stub, StubResponse

__all__ = [
    # IR types (serializable)
    "WireIR",
    "StubDefinition",
    "RequestPattern",
    "ResponseDefinition",
    "MatcherType",
    "WireManifest",
    "emit_manifest",
    # Lowering (.tdd mock server blocks -> WireIR)
    "document_to_wire_irs",
    "mock_server_to_wire_ir",
    # Provider abstraction
    "WireProvider",
    "ProviderCapability",
    "InProcessProvider",
    # Runtime (in-process)
    "MockServerHarness",
    "RequestMatcher",
    "Stub",
    "StubResponse",
]
