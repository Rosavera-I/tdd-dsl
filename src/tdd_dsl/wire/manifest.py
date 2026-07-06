"""Wire manifest for test scenario management.

A manifest is the product contract between tdd-dsl and test harnesses.
It contains:
- The WireIR (stub definitions)
- Provider configuration
- Service URL environment variable
- Fixture resolution paths
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .ir import WireIR


@dataclass
class WireManifest:
    """Complete manifest for a wire test scenario.
    
    This is what gets written to disk and consumed by:
    - The tdd-dsl CLI (to start/stop wire servers)
    - Test harnesses (to know where services are)
    - CI/CD (to set up test environments)
    - Other language implementations (TypeScript, Go, etc.)
    """
    
    # Version of the manifest format
    manifest_version: str = "1.0.0"
    
    # The wire specification
    wire_ir: WireIR = field(default_factory=WireIR)
    
    # Provider selection
    provider_id: str = "inprocess"  # default: no Docker required
    provider_config: dict[str, Any] = field(default_factory=dict)
    
    # Service injection
    service_url_env_var: str = "TDD_WIRE_SERVICE_URL"
    
    # Source provenance
    source_tdd_file: str | None = None
    generated_at: str | None = None  # ISO timestamp
    
    # Fixture resolution
    fixture_search_paths: list[str] = field(default_factory=lambda: [".", "fixtures", "tests/fixtures"])
    
    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "manifestVersion": self.manifest_version,
            "wireIR": self.wire_ir.to_dict(),
            "provider": {
                "id": self.provider_id,
                "config": self.provider_config,
            },
            "serviceUrlEnvVar": self.service_url_env_var,
            "source": {
                "tddFile": self.source_tdd_file,
                "generatedAt": self.generated_at,
            },
            "fixtureSearchPaths": self.fixture_search_paths,
        }
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=indent, sort_keys=True)
    
    def write(self, path: Path | str) -> None:
        """Write manifest to disk."""
        path = Path(path)
        path.write_text(self.to_json())
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WireManifest:
        """Deserialize from dictionary."""
        wire_ir_data = data.get("wireIR", {})
        provider_data = data.get("provider", {})
        source_data = data.get("source", {})
        
        return cls(
            manifest_version=data.get("manifestVersion", "1.0.0"),
            wire_ir=WireIR.from_dict(wire_ir_data),
            provider_id=provider_data.get("id", "inprocess"),
            provider_config=provider_data.get("config", {}),
            service_url_env_var=data.get("serviceUrlEnvVar", "TDD_WIRE_SERVICE_URL"),
            source_tdd_file=source_data.get("tddFile"),
            generated_at=source_data.get("generatedAt"),
            fixture_search_paths=data.get("fixtureSearchPaths", ["."]),
        )
    
    @classmethod
    def read(cls, path: Path | str) -> WireManifest:
        """Read manifest from disk."""
        path = Path(path)
        data = json.loads(path.read_text())
        return cls.from_dict(data)
    
    def get_service_url(self) -> str | None:
        """Get the current service URL from environment or config."""
        import os
        return os.environ.get(self.service_url_env_var)
    
    def set_service_url(self, url: str) -> None:
        """Set the service URL in environment."""
        import os
        os.environ[self.service_url_env_var] = url


def emit_manifest(
    wire_ir: WireIR,
    output_path: Path | str,
    *,
    provider_id: str = "inprocess",
    source_file: str | None = None,
) -> WireManifest:
    """Emit a wire manifest from WireIR.
    
    This is the main entry point for the `tdd wire emit` command.
    """
    from datetime import datetime, timezone
    
    manifest = WireManifest(
        wire_ir=wire_ir,
        provider_id=provider_id,
        source_tdd_file=source_file,
        generated_at=datetime.now(timezone.utc).isoformat(),
        service_url_env_var=wire_ir.service_url_env_var,
    )
    
    manifest.write(output_path)
    return manifest
