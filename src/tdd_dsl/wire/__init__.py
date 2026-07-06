"""Wire test doubles support for tdd-dsl.

Provides HTTP stubbing/mocking infrastructure for integration testing.
This is the canonical implementation — other languages consume via WireIR JSON.
"""

from .ir import WireIR, StubDefinition, RequestPattern, ResponseDefinition
from .manifest import WireManifest
from .provider import WireProvider, ProviderCapability
from .runtime import MockServerHarness, RequestMatcher, Stub, StubResponse

__all__ = [
    # IR types (serializable)
    "WireIR",
    "StubDefinition", 
    "RequestPattern",
    "ResponseDefinition",
    "WireManifest",
    # Provider abstraction
    "WireProvider",
    "ProviderCapability",
    # Runtime (in-process)
    "MockServerHarness",
    "RequestMatcher",
    "Stub",
    "StubResponse",
]
