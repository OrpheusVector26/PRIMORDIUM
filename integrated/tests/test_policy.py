import pytest
from core.policy_engine import PolicyEngine, ToolRequest, Permission, RiskLevel


def test_policy_denies_shell():
    engine = PolicyEngine()
    req = ToolRequest(tool_name="cherry_run_command", arguments={"command": "ls"})
    decision = engine.evaluate(req)
    assert decision.allowed is False
    assert decision.risk == RiskLevel.CRITICAL


def test_policy_allows_snapshot():
    engine = PolicyEngine()
    req = ToolRequest(tool_name="browser_snapshot", arguments={})
    decision = engine.evaluate(req)
    assert decision.allowed is True
    assert decision.risk == RiskLevel.LOW
