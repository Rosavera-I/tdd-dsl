"""Wire Intermediate Representation (WireIR).

Canonical wire stub format that can be emitted to JSON and consumed by
any language implementation. This is the convergence point between
tdd-dsl implementations.

Version: 1.0.0
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum, auto
from typing import Any, Literal


class MatcherType(Enum):
    """Request matching strategy."""
    EXACT = "exact"           # Exact match
    REGEX = "regex"           # Regex pattern match
    JSON_PATH = "jsonPath"    # JSONPath expression
    CONTAINS = "contains"     # Substring match


@dataclass(frozen=True)
class RequestPattern:
    """Pattern to match incoming requests."""
    method: str  # GET, POST, etc. or "ANY"
    path: str
    matcher: MatcherType = MatcherType.EXACT
    headers: dict[str, str] = field(default_factory=dict)
    query_params: dict[str, str] = field(default_factory=dict)
    body_pattern: str | None = None  # For JSON_PATH, REGEX matching
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "path": self.path,
            "matcher": self.matcher.value,
            "headers": self.headers,
            "queryParams": self.query_params,
            "bodyPattern": self.body_pattern,
        }


@dataclass(frozen=True)
class ResponseDefinition:
    """Response to return for a matched request."""
    status: int = 200
    headers: dict[str, str] = field(default_factory=dict)
    body: Any = None  # JSON-serializable or None
    delay_ms: int = 0  # Simulated latency
    fault: Literal["NONE", "CONNECTION_RESET", "EMPTY_RESPONSE", "RANDOM_DATA"] = "NONE"
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "headers": self.headers,
            "body": self.body,
            "delayMs": self.delay_ms,
            "fault": self.fault,
        }


@dataclass(frozen=True)
class StubDefinition:
    """A single wire stub: pattern → response."""
    name: str  # Human-readable identifier
    request: RequestPattern
    response: ResponseDefinition
    # Verification expectations
    expected_calls: int | None = None  # None = no verification
    priority: int = 5  # Higher = matched first (1-10)
    # Provenance for debugging
    source_file: str | None = None
    source_line: int | None = None
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "request": self.request.to_dict(),
            "response": self.response.to_dict(),
            "expectedCalls": self.expected_calls,
            "priority": self.priority,
            "provenance": {
                "file": self.source_file,
                "line": self.source_line,
            } if self.source_file else None,
        }


@dataclass(frozen=True)
class WireIR:
    """Complete wire specification for a test scenario.
    
    This is the canonical format that can be:
    - Emitted to JSON for any provider (Mountebank, WireMock, MockServer)
    - Consumed by the in-process Python runtime
    - Used as golden fixtures for cross-implementation testing
    """
    version: str = "1.0.0"
    scenario_name: str = ""
    stubs: list[StubDefinition] = field(default_factory=list)
    # Provider hints (capabilities requested)
    required_capabilities: list[str] = field(default_factory=list)
    # Service URL injection
    service_url_env_var: str = "TDD_WIRE_SERVICE_URL"
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "wireIRVersion": self.version,
            "scenarioName": self.scenario_name,
            "stubs": [s.to_dict() for s in self.stubs],
            "requiredCapabilities": self.required_capabilities,
            "serviceUrlEnvVar": self.service_url_env_var,
        }
    
    def to_json(self, indent: int = 2) -> str:
        import json
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WireIR:
        """Deserialize from dict (for consuming in other languages)."""
        stubs = []
        for s in data.get("stubs", []):
            req_data = s["request"]
            req = RequestPattern(
                method=req_data["method"],
                path=req_data["path"],
                matcher=MatcherType(req_data.get("matcher", "exact")),
                headers=req_data.get("headers", {}),
                query_params=req_data.get("queryParams", {}),
                body_pattern=req_data.get("bodyPattern"),
            )
            resp_data = s["response"]
            resp = ResponseDefinition(
                status=resp_data.get("status", 200),
                headers=resp_data.get("headers", {}),
                body=resp_data.get("body"),
                delay_ms=resp_data.get("delayMs", 0),
                fault=resp_data.get("fault", "NONE"),
            )
            provenance = s.get("provenance") or {}
            stub = StubDefinition(
                name=s["name"],
                request=req,
                response=resp,
                expected_calls=s.get("expectedCalls"),
                priority=s.get("priority", 5),
                source_file=provenance.get("file"),
                source_line=provenance.get("line"),
            )
            stubs.append(stub)
        
        return cls(
            version=data.get("wireIRVersion", "1.0.0"),
            scenario_name=data.get("scenarioName", ""),
            stubs=stubs,
            required_capabilities=data.get("requiredCapabilities", []),
            service_url_env_var=data.get("serviceUrlEnvVar", "TDD_WIRE_SERVICE_URL"),
        )
