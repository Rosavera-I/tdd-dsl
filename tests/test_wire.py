import json
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from tdd_dsl.wire import (
    InProcessProvider,
    MatcherType,
    RequestPattern,
    ResponseDefinition,
    StubDefinition,
    WireIR,
    WireManifest,
    emit_manifest,
)


def _stub(
    name: str = "status ok",
    method: str = "GET",
    path: str = "/status",
    status: int = 200,
    body: object = None,
    expected_calls: int | None = None,
    priority: int = 5,
    matcher: MatcherType = MatcherType.EXACT,
    body_pattern: str | None = None,
    delay_ms: int = 0,
    fault: str = "NONE",
) -> StubDefinition:
    return StubDefinition(
        name=name,
        request=RequestPattern(method=method, path=path, matcher=matcher, body_pattern=body_pattern),
        response=ResponseDefinition(status=status, body=body, delay_ms=delay_ms, fault=fault),
        expected_calls=expected_calls,
        priority=priority,
    )


class WireIRTests(unittest.TestCase):
    def test_round_trips_through_dict(self) -> None:
        ir = WireIR(
            scenario_name="payment gateway",
            stubs=[
                _stub(name="charge ok", method="POST", path="/api/charge", body={"id": "ch_1"}, expected_calls=1),
                _stub(name="charge declined", method="POST", path="/api/decline", status=402, priority=8),
            ],
            required_capabilities=["HTTP_STUBBING"],
        )

        restored = WireIR.from_dict(ir.to_dict())

        self.assertEqual(ir, restored)

    def test_to_json_is_deterministic(self) -> None:
        ir = WireIR(scenario_name="s", stubs=[_stub()])

        self.assertEqual(ir.to_json(), ir.to_json())

    def test_from_dict_defaults_missing_fields(self) -> None:
        restored = WireIR.from_dict({})

        self.assertEqual(restored.version, "1.0.0")
        self.assertEqual(restored.stubs, [])
        self.assertEqual(restored.service_url_env_var, "TDD_WIRE_SERVICE_URL")


class WireManifestTests(unittest.TestCase):
    def test_round_trips_through_disk(self) -> None:
        manifest = WireManifest(
            wire_ir=WireIR(scenario_name="s", stubs=[_stub()]),
            provider_id="inprocess",
            source_tdd_file="contract.tdd",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "manifest.json"
            manifest.write(path)
            restored = WireManifest.read(path)

        self.assertEqual(manifest.wire_ir, restored.wire_ir)
        self.assertEqual(manifest.provider_id, restored.provider_id)
        self.assertEqual(manifest.source_tdd_file, restored.source_tdd_file)

    def test_emit_manifest_writes_provenance(self) -> None:
        ir = WireIR(scenario_name="s", stubs=[_stub()])
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "manifest.json"
            manifest = emit_manifest(ir, path, source_file="contract.tdd")
            data = json.loads(path.read_text())

        self.assertEqual(manifest.source_tdd_file, "contract.tdd")
        self.assertEqual(data["source"]["tddFile"], "contract.tdd")
        self.assertIsNotNone(data["source"]["generatedAt"])
        self.assertEqual(data["wireIR"]["scenarioName"], "s")


class InProcessProviderValidateTests(unittest.TestCase):
    def test_accepts_supported_ir(self) -> None:
        provider = InProcessProvider()

        self.assertEqual(provider.validate(WireIR(stubs=[_stub()])), [])

    def test_rejects_fault_delay_and_matchers(self) -> None:
        provider = InProcessProvider()
        ir = WireIR(stubs=[
            _stub(name="faulty", fault="CONNECTION_RESET"),
            _stub(name="slow", delay_ms=250),
            _stub(name="fuzzy", matcher=MatcherType.REGEX),
            _stub(name="any-method", method="ANY"),
            _stub(name="bad-body", body_pattern="{not json"),
        ])

        violations = provider.validate(ir)

        self.assertEqual(len(violations), 5)
        self.assertTrue(any("fault injection" in v for v in violations))
        self.assertTrue(any("delay injection" in v for v in violations))
        self.assertTrue(any("matcher 'regex'" in v for v in violations))
        self.assertTrue(any("method 'ANY'" in v for v in violations))
        self.assertTrue(any("body pattern" in v for v in violations))

    def test_rejects_unknown_required_capability(self) -> None:
        provider = InProcessProvider()

        violations = provider.validate(WireIR(required_capabilities=["FAULT_INJECTION", "NOT_A_CAPABILITY"]))

        self.assertTrue(any("missing capability: FAULT_INJECTION" in v for v in violations))
        self.assertTrue(any("Unknown capability: NOT_A_CAPABILITY" in v for v in violations))

    def test_start_raises_on_violations(self) -> None:
        provider = InProcessProvider()

        with self.assertRaises(RuntimeError):
            provider.start(WireIR(stubs=[_stub(fault="EMPTY_RESPONSE")]))


class InProcessProviderLifecycleTests(unittest.TestCase):
    def test_serves_stubbed_responses_and_verifies(self) -> None:
        provider = InProcessProvider()
        ir = WireIR(stubs=[
            _stub(name="status ok", path="/status", body={"ok": True}, expected_calls=1),
            _stub(name="never called", path="/other", expected_calls=1),
        ])
        url = provider.start(ir)
        try:
            with urllib.request.urlopen(f"{url}/status") as response:
                payload = json.loads(response.read())
            self.assertEqual(payload, {"ok": True})

            mismatches = provider.verify()
        finally:
            provider.stop()

        self.assertEqual(mismatches, [{"stub": "never called", "expected": 1, "actual": 0}])

    def test_reports_unexpected_requests(self) -> None:
        provider = InProcessProvider()
        url = provider.start(WireIR(stubs=[_stub(path="/known")]))
        try:
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(f"{url}/unknown")
            self.assertEqual(caught.exception.code, 404)

            mismatches = provider.verify()
        finally:
            provider.stop()

        self.assertEqual(len(mismatches), 1)
        self.assertIsNone(mismatches[0]["stub"])
        self.assertIn("unexpected GET request for /unknown", mismatches[0]["detail"])

    def test_matches_json_body_pattern(self) -> None:
        provider = InProcessProvider()
        ir = WireIR(stubs=[
            _stub(
                name="charge",
                method="POST",
                path="/charge",
                body={"id": "ch_1"},
                body_pattern='{"amount": 100}',
            ),
        ])
        url = provider.start(ir)
        try:
            request = urllib.request.Request(
                f"{url}/charge",
                data=json.dumps({"amount": 100}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request) as response:
                payload = json.loads(response.read())
            self.assertEqual(payload, {"id": "ch_1"})

            with self.assertRaises(urllib.error.HTTPError):
                mismatch = urllib.request.Request(
                    f"{url}/charge",
                    data=json.dumps({"amount": 999}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                urllib.request.urlopen(mismatch)
        finally:
            provider.stop()

    def test_higher_priority_stub_wins(self) -> None:
        provider = InProcessProvider()
        ir = WireIR(stubs=[
            _stub(name="fallback", path="/status", body={"source": "fallback"}, priority=1),
            _stub(name="specific", path="/status", body={"source": "specific"}, priority=9),
        ])
        url = provider.start(ir)
        try:
            with urllib.request.urlopen(f"{url}/status") as response:
                payload = json.loads(response.read())
        finally:
            provider.stop()

        self.assertEqual(payload, {"source": "specific"})

    def test_verify_after_stop_returns_empty(self) -> None:
        provider = InProcessProvider()
        provider.start(WireIR(stubs=[_stub(expected_calls=1)]))
        provider.stop()

        self.assertEqual(provider.verify(), [])


if __name__ == "__main__":
    unittest.main()
