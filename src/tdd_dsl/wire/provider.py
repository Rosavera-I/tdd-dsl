"""Wire provider abstraction with capability gating.

A WireProvider adapts WireIR to a specific stubbing backend
(Mountebank, WireMock, MockServer, or the in-process runtime).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Flag, auto
from typing import Any

from .ir import MatcherType, WireIR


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
            if stub.response.fault != "NONE":
                violations.append(
                    f"Stub '{stub.name}': fault injection not supported by inprocess provider"
                )
            if stub.response.delay_ms > 0:
                violations.append(
                    f"Stub '{stub.name}': delay injection not supported by inprocess provider"
                )
            if stub.request.matcher is not MatcherType.EXACT:
                violations.append(
                    f"Stub '{stub.name}': matcher '{stub.request.matcher.value}' not supported by inprocess provider"
                )
            if stub.request.query_params:
                violations.append(
                    f"Stub '{stub.name}': query param matching not supported by inprocess provider"
                )
            if stub.request.method.upper() == "ANY":
                violations.append(
                    f"Stub '{stub.name}': method 'ANY' not supported by inprocess provider"
                )
            if stub.request.body_pattern is not None and _parse_body_pattern(stub.request.body_pattern) is _INVALID_BODY:
                violations.append(
                    f"Stub '{stub.name}': body pattern must be valid JSON for exact matching"
                )

        return violations

    def start(self, wire_ir: WireIR) -> str:
        from .runtime import MockServerHarness, RequestMatcher, Stub, StubResponse

        violations = self.validate(wire_ir)
        if violations:
            raise RuntimeError("WireIR validation failed:\n" + "\n".join(violations))

        stubs = []
        # Higher priority stubs are matched first; the harness matches in tuple order.
        for stub_def in sorted(wire_ir.stubs, key=lambda s: -s.priority):
            matcher_kwargs: dict[str, Any] = {
                "method": stub_def.request.method,
                "path": stub_def.request.path,
                "headers": tuple(stub_def.request.headers.items()),
            }
            if stub_def.request.body_pattern is not None:
                matcher_kwargs["json_body"] = _parse_body_pattern(stub_def.request.body_pattern)
            response = StubResponse(
                status=stub_def.response.status,
                json_body=stub_def.response.body,
                headers=tuple(stub_def.response.headers.items()),
            )
            stubs.append(Stub(
                name=stub_def.name,
                matcher=RequestMatcher(**matcher_kwargs),
                response=response,
                expected_calls=stub_def.expected_calls,
            ))

        self._harness = MockServerHarness(stubs=tuple(stubs))
        self._harness.start()
        return self._harness.url

    def stop(self) -> None:
        if self._harness:
            self._harness.stop()
            self._harness = None

    def verify(self) -> list[dict[str, Any]]:
        """Check if expected calls were made."""
        if not self._harness:
            return []

        requests = self._harness.requests
        mismatches: list[dict[str, Any]] = []
        for stub in self._harness.stubs:
            if stub.expected_calls is None:
                continue
            actual = sum(1 for request in requests if request.stub_name == stub.name)
            if actual != stub.expected_calls:
                mismatches.append({
                    "stub": stub.name,
                    "expected": stub.expected_calls,
                    "actual": actual,
                })
        for request in requests:
            if request.stub_name is None:
                mismatches.append({
                    "stub": None,
                    "expected": 0,
                    "actual": 1,
                    "detail": f"unexpected {request.method} request for {request.path}",
                })
        return mismatches


_INVALID_BODY = object()


def _parse_body_pattern(pattern: str) -> Any:
    import json

    try:
        return json.loads(pattern)
    except (TypeError, ValueError):
        return _INVALID_BODY
