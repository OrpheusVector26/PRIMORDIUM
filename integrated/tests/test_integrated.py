import asyncio, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.policy_engine import PolicyEngine, ToolRequest, Permission, RiskLevel
from evidence.ledger import EvidenceLedger, LedgerTamperError
from a2a.agent_card import default_card
from security.podman_sandbox import build_podman_command
from core.orchestrator import Orchestrator

class TestPolicy(unittest.TestCase):
    def test_denies_shell(self):
        d = PolicyEngine().evaluate(ToolRequest("cherry_run_command", {"command": "ls"}))
        self.assertFalse(d.allowed); self.assertEqual(d.risk, RiskLevel.CRITICAL)
    def test_allows_snapshot(self):
        d = PolicyEngine().evaluate(ToolRequest("browser_snapshot", {}))
        self.assertTrue(d.allowed); self.assertEqual(d.risk, RiskLevel.LOW)
    def test_sandbox_needs_permission_and_human(self):
        d = PolicyEngine().evaluate(ToolRequest("sandbox_exec", {"command": ["id"]}))
        self.assertFalse(d.allowed)
        e = PolicyEngine(enabled_permissions=[Permission.SANDBOX_EXEC])
        d = e.evaluate(ToolRequest("sandbox_exec", {"command": ["id"]}))
        self.assertTrue(d.allowed); self.assertTrue(d.requires_human); self.assertEqual(d.risk, RiskLevel.HIGH)

class TestLedger(unittest.TestCase):
    def test_chain_verify_and_tamper_refusal(self):
        with tempfile.TemporaryDirectory() as td:
            p = str(Path(td) / "l.jsonl"); led = EvidenceLedger(p)
            led.append("t1", {"a": 1}, {"b": 2}, "first")
            led.append("t2", {"a": 3}, {"b": 4}, "second")
            ok, n, head = EvidenceLedger(p).verify()
            self.assertTrue(ok); self.assertEqual(n, 2); self.assertTrue(head)
            lines = Path(p).read_text().splitlines()
            rec = json.loads(lines[0]); rec["claim_summary"] = "forged"
            Path(p).write_text(json.dumps(rec) + "\n" + lines[1] + "\n")
            with self.assertRaises(LedgerTamperError): EvidenceLedger(p)

class TestCard(unittest.TestCase):
    def test_required_fields(self):
        c = default_card().to_well_known()
        for k in ["name","description","version","supportedInterfaces","capabilities",
                  "defaultInputModes","defaultOutputModes","skills"]:
            self.assertIn(k, c)
        self.assertTrue(c["skills"])
        for sk in c["skills"]:
            for k in ["id","name","description","tags"]: self.assertIn(k, sk)
        self.assertNotIn("github.com/example", json.dumps(c))

class TestPodman(unittest.TestCase):
    def test_hardened_flags_and_runtime(self):
        cmd = build_podman_command(command=["id"], runtime="runsc")
        for f in ["--cap-drop=ALL","--security-opt=no-new-privileges","--read-only",
                  "--network=none","--runtime=runsc"]:
            self.assertIn(f, cmd)
    def test_volume_allowlist(self):
        with self.assertRaises(ValueError):
            build_podman_command(extra_volumes=["/etc:/etc:ro"])
        with self.assertRaises(ValueError):
            build_podman_command(extra_volumes=["/tmp/x:/work"],
                                 allowed_volume_roots=["/tmp"])
        cmd = build_podman_command(extra_volumes=["/tmp/x:/work:ro"],
                                   allowed_volume_roots=["/tmp"], command=["ls"])
        self.assertIn("/tmp/x:/work:ro", cmd)

class TestOrchestrator(unittest.TestCase):
    def test_sandbox_blocked_without_approval(self):
        o = Orchestrator(); o.policy = PolicyEngine(enabled_permissions=[Permission.SANDBOX_EXEC])
        with tempfile.TemporaryDirectory() as td:
            o.ledger = EvidenceLedger(str(Path(td) / "l.jsonl"))
            r = asyncio.run(o.execute("sandbox_exec", {"command": ["id"]}))
            self.assertFalse(r["allowed"])

if __name__ == "__main__": unittest.main()
