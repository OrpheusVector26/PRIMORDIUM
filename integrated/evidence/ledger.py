"""PRIMORDIUM Evidence Ledger — stdlib only, hash-chained, verifiable.
Grafted Dec 23 2026 from tested primordium-build design: fsync on
append, full chain verification, tamper refusal on load."""
from __future__ import annotations
import hashlib, json, os
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List, Optional

class LedgerTamperError(RuntimeError): pass

@dataclass
class EvidenceRecord:
    id: str; timestamp: str; tool_name: str; input_hash: str; output_hash: str
    claim_summary: str; confidence: float = 0.0
    sources: List[str] = field(default_factory=list)
    previous_hash: Optional[str] = None; record_hash: str = ""
    def model_dump(self, exclude=None):
        d = asdict(self)
        for k in (exclude or set()): d.pop(k, None)
        return d

def _hash(data: Any) -> str:
    return hashlib.sha3_512(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()

class EvidenceLedger:
    def __init__(self, path: str = "evidence_ledger.jsonl"):
        self.path = Path(path); self.path.parent.mkdir(parents=True, exist_ok=True)
        self._last_hash: Optional[str] = None; self._count = 0
        if self.path.exists() and self.path.stat().st_size:
            ok, count, head = self.verify()
            if not ok: raise LedgerTamperError(f"ledger chain verification failed: {self.path}")
            self._count, self._last_hash = count, head
    def verify(self):
        prev, count = None, 0
        if not self.path.exists(): return True, 0, None
        for line in self.path.read_text().splitlines():
            if not line.strip(): continue
            try: rec = json.loads(line)
            except json.JSONDecodeError: return False, count, prev
            if rec.get("previous_hash") != prev: return False, count, prev
            body = {k: v for k, v in rec.items() if k != "record_hash"}
            if _hash(body) != rec.get("record_hash"): return False, count, prev
            prev, count = rec["record_hash"], count + 1
        return True, count, prev
    def append(self, tool_name, arguments, result, claim_summary, confidence=0.5, sources=None):
        ih, oh = _hash(arguments), _hash(result)
        ts = datetime.now(timezone.utc).isoformat()
        rec = EvidenceRecord(
            id=hashlib.sha256(f"{tool_name}:{ts}:{ih}".encode()).hexdigest()[:20],
            timestamp=ts, tool_name=tool_name, input_hash=ih, output_hash=oh,
            claim_summary=claim_summary, confidence=confidence,
            sources=sources or [], previous_hash=self._last_hash)
        rec.record_hash = _hash(rec.model_dump(exclude={"record_hash"}))
        with open(self.path, "a") as f:
            f.write(json.dumps(asdict(rec), sort_keys=True) + "\n"); f.flush(); os.fsync(f.fileno())
        self._last_hash, self._count = rec.record_hash, self._count + 1
        return rec
