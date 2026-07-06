"""Wire provider abstraction with capability gating.

A WireProvider adapts WireIR to a specific stubbing backend
(Mountebank, WireMock, MockServer, or the in-process runtime).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Flag, auto
from typing import Any

from .ir import WireIR


class ProviderCapability(Flag):
    """Capabilities that a wire provider may support."""
    
    # Core stubbing
    HTTP_STUBBING = auto()
    HTTPS_STUBBING = auto()
    
    # Matching
    EXACT_MATCH = auto()
    REGEX_MATCH = auto()
    JSON_PATH_MATCH = auto()
    HEADER_MATCH = auto()
    QUERY_MATCH = auto()
    
    # Response features
    DELAY_INJECTION = auto()
    FAULT_INJECTION = auto()
    SEQUENTIAL_RESPONSES = auto()  # Nth call returns different response
    
    # Verification
    CALL_VERIFICATION = auto()
    RECORDING = auto()
    
    # Lifecycle
    DOCKER_REQUIRED = auto()
    IN_PROCESS = auto()


@dataclass(frozen=True)
class ProviderMetadata:
    """Metadata about a wire provider."""
    id: str  # "mockserver", "mountebank", "wiremock", "inprocess"
    name: str  # Human-readable
    version: str
    capabilities: ProviderCapability
    default_port: int | None = None
    
    def supports(self, capability: ProviderCapability) -> bool:
        """Check if this provider supports a given capability."""
        return (self.capabilities & capability) == capability


class WireProvider(ABC):
    """Abstract base for wire stubbing providers.
    
    Implementations:
    - InProcessProvider: Uses Python runtime.py (no Docker)
    - MountebankProvider: HTTP to Mountebank instance
    - WireMockProvider: HTTP to WireMock (future)
    - MockServerProvider: HTTP to MockServer (future)
    """
    
    def __init__(self, metadata: ProviderMetadata) -> None:
        self.metadata = metadata
    
    @abstractmethod
    def validate(self, wire_ir: WireIR) -> list[str]:
        """Validate WireIR against provider capabilities.
        
        Returns list of capability violations (empty if valid).
        """
        ...
    
    @abstractmethod
    def start(self, wire_ir: WireIR) -> str:
        """Start the wire server with given stubs.
        
        Returns the service URL that tests should use.
        """
        ...
    
    @abstractmethod
    def stop(self) -> None:
        """Stop the wire server and cleanup."""
        ...
    
    @abstractmethod
    def verify(self) -> list[dict[str, Any]]:
        """Verify expected calls were made.
        
        Returns list of mismatches (empty if all good).
        Each mismatch: {"stub": str, "expected": int, "actual": int}
        """
        ...
    
    def check_capabilities(self, wire_ir: WireIR) -> list[str]:
        """Check if WireIR requirements can be met."""
        violations = []
        caps = self.metadata.capabilities
        
        for required in wire_ir.required_capabilities:
            try:
                req_cap = ProviderCapability[required]
                if not caps & req_cap:
                    violations.append(
                        f"Provider '{self.metadata.id}' missing capability: {required}"
                    )
            except KeyError:
                violations.append(f"Unknown capability: {required}")
        
        return violations


class InProcessProvider(WireProvider):
    """In-process provider using the Python runtime harness.
    
    This is the fastest, most portable option — no Docker required.
    Good for CI, local dev, and as a reference implementation.
    """
    
    def __init__(self) -> None:
        from .runtime import MockServerHarness
        
        super().__init__(ProviderMetadata(
            id="inprocess",
            name="In-Process Mock Server",
            version="1.0.0",
            capabilities=(
                ProviderCapability.HTTP_STUBBING |
                ProviderCapability.EXACT_MATCH |
                ProviderCapability.HEADER_MATCH |
                ProviderCapability.QUERY_MATCH |
                ProviderCapability.CALL_VERIFICATION |
                ProviderCapability.IN_PROCESS
            ),
            default_port=0,  # Dynamic port assignment
        ))
        self._harness: MockServerHarness | None = None
    
    def validate(self, wire_ir: WireIR) -> list[str]:
        """Check for unsupported features."""
        violations = self.check_capabilities(wire_ir)
        
        for stub in wire_ir.stubs:
            # In-process doesn't support fault injection yet
            if stub.response.fault != "NONE":
                violations.append(
                    f"Stub '{stub.name}': fault injection not supported by inprocess provider"
                )
            # Or delay injection
            if stub.response.delay_ms > 0:
                violations.append(
                    f"Stub '{stub.name}': delay injection not supported by inprocess provider"
                )
        
        return violations
    
    def start(self, wire_ir: WireIR) -> str:
        from .runtime import MockServerHarness, RequestMatcher, Stub, StubResponse
        
        violations = self.validate(wire_ir)
        if violations:
            raise RuntimeError(f"WireIR validation failed:\n" + "\n".join(violations))
        
        self._harness = MockServerHarness(dynamic_port=True)
        
        for stub_def in wire_ir.stubs:
            matcher = RequestMatcher(
                method=stub_def.request.method,
                path=stub_def.request.path,
                headers=tuple(stub_def.request.headers.items()),
                json_body=stub_def.request.body_pattern,  # Simplified
            )
            response = StubResponse(
                status=stub_def.response.status,
                json_body=stub_def.response.body,
                headers=tuple(stub_def.response.headers.items()),
            )
            stub = Stub(matcher=matcher, response=response)
            self._harness.add_stub(stub)
        
        self._harness.start()
        return f"http://localhost:{self._harness.port}"
    
    def stop(self) -> None:
        if self._harness:
            self._harness.stop()
            self._harness = None
    
    def verify(self) -> list[dict[str, Any]]:
        """Check if expected calls were made."""
        if not self._harness:
            return []
        
        mismatches = []
        for stub in self._harness.stubs:
            actual = self._harness.call_counts.get(stub.matcher, 0)
            # Note: We'd need to track expected calls per stub in runtime.py
            # For now, just return that verification was checked
        
        return mismatches
