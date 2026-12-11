"""SQLite-backed store for the AEI foundation.

The store is deliberately thin: it persists records, enforces uniqueness
and immutability at the database level, and provides the append-only
hash-chained audit log. All business rules live in ``engine.py`` so that
they can be tested independently of persistence.

Design notes
------------

* **Append-only where it matters.** Claims and capabilities are updated
  only through the engine's transition functions, which write a new audit
  entry. The audit log itself is strictly append-only and hash-chained.
* **Immutability enforced in SQL.** Sealed generations cannot be updated
  or deleted; triggers raise on attempt.
* **No secrets.** The database contains no credentials and the store
  takes a plain filesystem path.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from aei_foundation.schemas import (
    Capability,
    Claim,
    DuplicateRecordError,
    EvidenceItem,
    EvaluationRecord,
    Generation,
    IntegrityError,
    canonical_json,
    sha256_hex,
)

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS evidence (
    evidence_id      TEXT PRIMARY KEY,
    kind             TEXT NOT NULL,
    origin_artifact  TEXT NOT NULL,
    origin_agent_id  TEXT NOT NULL,
    origin_generation INTEGER NOT NULL,
    content          TEXT NOT NULL,
    created_utc      TEXT NOT NULL,
    content_hash     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
    claim_id          TEXT PRIMARY KEY,
    content           TEXT NOT NULL,
    subject           TEXT NOT NULL,
    attribute         TEXT NOT NULL,
    value             TEXT NOT NULL,
    claim_type        TEXT NOT NULL,
    origin_generation INTEGER NOT NULL,
    origin_agent_id   TEXT NOT NULL,
    created_utc       TEXT NOT NULL,
    evidence_refs     TEXT NOT NULL,
    verification_method TEXT,
    confidence        REAL,
    validity          TEXT NOT NULL,
    version           INTEGER NOT NULL,
    parent_claim_ids  TEXT NOT NULL,
    superseded_by     TEXT,
    supersedes        TEXT NOT NULL,
    contradiction_refs TEXT NOT NULL,
    state             TEXT NOT NULL,
    audit_history     TEXT NOT NULL,
    content_hash      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS capabilities (
    capability_id          TEXT PRIMARY KEY,
    description            TEXT NOT NULL,
    procedure_ids          TEXT NOT NULL,
    required_claim_ids     TEXT NOT NULL,
    required_claim_roles   TEXT NOT NULL,
    origin_agent_id        TEXT NOT NULL,
    origin_generation      INTEGER NOT NULL,
    created_utc            TEXT NOT NULL,
    demonstration_records  TEXT NOT NULL,
    evaluation_task_ids    TEXT NOT NULL,
    baseline_performance   REAL NOT NULL,
    successor_performance  TEXT NOT NULL,
    transfer_evidence      TEXT NOT NULL,
    reproducibility_evidence TEXT NOT NULL,
    validation_status      TEXT NOT NULL,
    version                INTEGER NOT NULL,
    audit_history          TEXT NOT NULL,
    content_hash           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluation_records (
    record_id             TEXT PRIMARY KEY,
    capability_id         TEXT NOT NULL,
    agent_id              TEXT NOT NULL,
    generation            INTEGER NOT NULL,
    task_set_id           TEXT NOT NULL,
    task_ids              TEXT NOT NULL,
    task_kind             TEXT NOT NULL,
    passed                INTEGER NOT NULL,
    score                 REAL NOT NULL,
    baseline_score        REAL NOT NULL,
    memory_snapshot_id    TEXT,
    isolated              INTEGER NOT NULL,
    counterfactual_score  REAL,
    timestamp_utc         TEXT NOT NULL,
    provenance            TEXT NOT NULL,
    content_hash          TEXT NOT NULL,
    FOREIGN KEY (capability_id) REFERENCES capabilities(capability_id)
);

CREATE TABLE IF NOT EXISTS generations (
    generation_id            TEXT PRIMARY KEY,
    generation_index         INTEGER NOT NULL UNIQUE,
    parent_generation_id     TEXT,
    ancestor_chain           TEXT NOT NULL,
    model_id                 TEXT NOT NULL,
    model_digest             TEXT NOT NULL,
    generation_config        TEXT NOT NULL,
    memory_snapshot_id       TEXT,
    capability_snapshot_id   TEXT,
    acquisition_history_id   TEXT,
    evaluation_history_id    TEXT,
    reconciliation_history_id TEXT,
    knowledge_claim_count    INTEGER NOT NULL,
    capability_count         INTEGER NOT NULL,
    created_utc              TEXT NOT NULL,
    version                  INTEGER NOT NULL,
    audit_history            TEXT NOT NULL,
    content_hash             TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    seq             INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id        TEXT NOT NULL UNIQUE,
    timestamp_utc   TEXT NOT NULL,
    actor_agent_id  TEXT NOT NULL,
    action          TEXT NOT NULL,
    entity_type     TEXT NOT NULL,
    entity_id       TEXT NOT NULL,
    from_state      TEXT,
    to_state        TEXT,
    reason          TEXT NOT NULL,
    evidence_refs   TEXT NOT NULL,
    details         TEXT NOT NULL,
    prev_entry_hash TEXT,
    entry_hash      TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_claims_state ON claims(state);
CREATE INDEX IF NOT EXISTS idx_claims_subject ON claims(subject, attribute);
CREATE INDEX IF NOT EXISTS idx_evidence_artifact ON evidence(origin_artifact);
CREATE INDEX IF NOT EXISTS idx_eval_capability ON evaluation_records(capability_id);
CREATE INDEX IF NOT EXISTS idx_audit_entity ON audit_log(entity_type, entity_id);

-- Sealed generations are immutable at the database level.
CREATE TRIGGER IF NOT EXISTS generations_immutable_update
BEFORE UPDATE ON generations
BEGIN
    SELECT RAISE(ABORT, 'sealed generations are immutable');
END;

CREATE TRIGGER IF NOT EXISTS generations_immutable_delete
BEFORE DELETE ON generations
BEGIN
    SELECT RAISE(ABORT, 'sealed generations cannot be deleted');
END;

-- The audit log is append-only.
CREATE TRIGGER IF NOT EXISTS audit_log_no_update
BEFORE UPDATE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'the audit log is append-only');
END;

CREATE TRIGGER IF NOT EXISTS audit_log_no_delete
BEFORE DELETE ON audit_log
BEGIN
    SELECT RAISE(ABORT, 'the audit log is append-only');
END;
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AuditLog:
    """Append-only, hash-chained audit log."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    @property
    def head_hash(self) -> Optional[str]:
        row = self._connection.execute(
            "SELECT entry_hash FROM audit_log ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else None

    def append(
        self,
        actor_agent_id: str,
        action: str,
        entity_type: str,
        entity_id: str,
        reason: str,
        from_state: Optional[str] = None,
        to_state: Optional[str] = None,
        evidence_refs: Optional[Iterable[str]] = None,
        details: Optional[Dict[str, Any]] = None,
        timestamp_utc: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not reason or not str(reason).strip():
            raise IntegrityError("every audit entry requires a reason")
        timestamp = timestamp_utc or utc_now()
        previous = self.head_hash
        payload = {
            "timestamp_utc": timestamp,
            "actor_agent_id": actor_agent_id,
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "from_state": from_state,
            "to_state": to_state,
            "reason": reason,
            "evidence_refs": sorted(evidence_refs or []),
            "details": details or {},
            "prev_entry_hash": previous,
        }
        entry_hash = sha256_hex(payload)
        entry_id = sha256_hex(
            {"entry_hash": entry_hash, "seq": self._next_seq()}
        )[:24]
        self._connection.execute(
            "INSERT INTO audit_log (entry_id, timestamp_utc, actor_agent_id, "
            "action, entity_type, entity_id, from_state, to_state, reason, "
            "evidence_refs, details, prev_entry_hash, entry_hash) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                entry_id, timestamp, actor_agent_id, action, entity_type,
                entity_id, from_state, to_state, reason,
                canonical_json(sorted(evidence_refs or [])),
                canonical_json(details or {}), previous, entry_hash,
            ),
        )
        return {**payload, "entry_id": entry_id, "entry_hash": entry_hash}

    def _next_seq(self) -> int:
        row = self._connection.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 FROM audit_log"
        ).fetchone()
        return int(row[0])

    def entries_for(
        self, entity_type: str, entity_id: str
    ) -> List[Dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT entry_id, timestamp_utc, actor_agent_id, action, "
            "from_state, to_state, reason, evidence_refs, details, "
            "prev_entry_hash, entry_hash FROM audit_log "
            "WHERE entity_type = ? AND entity_id = ? ORDER BY seq",
            (entity_type, entity_id),
        ).fetchall()
        return [
            {
                "entry_id": r[0], "timestamp_utc": r[1],
                "actor_agent_id": r[2], "action": r[3],
                "from_state": r[4], "to_state": r[5], "reason": r[6],
                "evidence_refs": json.loads(r[7]),
                "details": json.loads(r[8]),
                "prev_entry_hash": r[9], "entry_hash": r[10],
            }
            for r in rows
        ]

    def all_entries(self) -> List[Dict[str, Any]]:
        rows = self._connection.execute(
            "SELECT entry_id, timestamp_utc, actor_agent_id, action, "
            "entity_type, entity_id, from_state, to_state, reason, "
            "evidence_refs, details, prev_entry_hash, entry_hash "
            "FROM audit_log ORDER BY seq"
        ).fetchall()
        return [
            {
                "entry_id": r[0], "timestamp_utc": r[1],
                "actor_agent_id": r[2], "action": r[3],
                "entity_type": r[4], "entity_id": r[5],
                "from_state": r[6], "to_state": r[7], "reason": r[8],
                "evidence_refs": json.loads(r[9]),
                "details": json.loads(r[10]),
                "prev_entry_hash": r[11], "entry_hash": r[12],
            }
            for r in rows
        ]

    def verify_chain(self) -> bool:
        """Recompute the hash chain and confirm every link."""
        previous: Optional[str] = None
        for entry in self.all_entries():
            payload = {
                "timestamp_utc": entry["timestamp_utc"],
                "actor_agent_id": entry["actor_agent_id"],
                "action": entry["action"],
                "entity_type": entry["entity_type"],
                "entity_id": entry["entity_id"],
                "from_state": entry["from_state"],
                "to_state": entry["to_state"],
                "reason": entry["reason"],
                "evidence_refs": sorted(entry["evidence_refs"]),
                "details": entry["details"],
                "prev_entry_hash": previous,
            }
            if entry["prev_entry_hash"] != previous:
                return False
            if sha256_hex(payload) != entry["entry_hash"]:
                return False
            previous = entry["entry_hash"]
        return True


class Store:
    """Persistence for the AEI foundation."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path else Path(":memory:")
        self._connection = sqlite3.connect(str(self.path))
        self._connection.row_factory = sqlite3.Row
        self._connection.executescript(SCHEMA)
        self._connection.commit()
        self.audit = AuditLog(self._connection)

    def close(self) -> None:
        self._connection.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    # -- evidence ---------------------------------------------------------

    def add_evidence(self, item: EvidenceItem) -> EvidenceItem:
        existing = self.get_evidence(item.evidence_id)
        if existing is not None:
            if existing.content_hash != item.to_row()["content_hash"]:
                raise DuplicateRecordError(
                    f"evidence {item.evidence_id} already exists with "
                    f"different content"
                )
            return existing
        row = item.to_row()
        self._connection.execute(
            "INSERT INTO evidence (evidence_id, kind, origin_artifact, "
            "origin_agent_id, origin_generation, content, created_utc, "
            "content_hash) VALUES (?,?,?,?,?,?,?,?)",
            (
                row["evidence_id"], row["kind"], row["origin_artifact"],
                row["origin_agent_id"], row["origin_generation"],
                row["content"], row["created_utc"], row["content_hash"],
            ),
        )
        self._connection.commit()
        return item

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceItem]:
        row = self._connection.execute(
            "SELECT * FROM evidence WHERE evidence_id = ?", (evidence_id,)
        ).fetchone()
        if row is None:
            return None
        from aei_foundation.schemas import EvidenceKind

        return EvidenceItem(
            evidence_id=row["evidence_id"],
            kind=EvidenceKind(row["kind"]),
            origin_artifact=row["origin_artifact"],
            origin_agent_id=row["origin_agent_id"],
            origin_generation=row["origin_generation"],
            content=row["content"],
            created_utc=row["created_utc"],
        )

    def all_evidence(self) -> List[EvidenceItem]:
        rows = self._connection.execute(
            "SELECT * FROM evidence ORDER BY created_utc, evidence_id"
        ).fetchall()
        from aei_foundation.schemas import EvidenceKind

        return [
            EvidenceItem(
                evidence_id=r["evidence_id"], kind=EvidenceKind(r["kind"]),
                origin_artifact=r["origin_artifact"],
                origin_agent_id=r["origin_agent_id"],
                origin_generation=r["origin_generation"],
                content=r["content"], created_utc=r["created_utc"],
            )
            for r in rows
        ]

    # -- claims -----------------------------------------------------------

    def add_claim(self, claim: Claim) -> Claim:
        existing = self.get_claim(claim.claim_id)
        if existing is not None:
            raise DuplicateRecordError(
                f"claim {claim.claim_id} already exists"
            )
        row = claim.to_row()
        self._connection.execute(
            "INSERT INTO claims (claim_id, content, subject, attribute, "
            "value, claim_type, origin_generation, origin_agent_id, "
            "created_utc, evidence_refs, verification_method, confidence, "
            "validity, version, parent_claim_ids, superseded_by, supersedes, "
            "contradiction_refs, state, audit_history, content_hash) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                row["claim_id"], row["content"], row["subject"],
                row["attribute"], row["value"], row["claim_type"],
                row["origin_generation"], row["origin_agent_id"],
                row["created_utc"], canonical_json(row["evidence_refs"]),
                row["verification_method"], row["confidence"],
                row["validity"], row["version"],
                canonical_json(row["parent_claim_ids"]),
                row["superseded_by"], canonical_json(row["supersedes"]),
                canonical_json(row["contradiction_refs"]), row["state"],
                canonical_json(row["audit_history"]), row["content_hash"],
            ),
        )
        self._connection.commit()
        return claim

    def get_claim(self, claim_id: str) -> Optional[Claim]:
        row = self._connection.execute(
            "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        return Claim.from_row(dict(row)) if row else None

    def update_claim(self, claim: Claim) -> Claim:
        row = claim.to_row()
        self._connection.execute(
            "UPDATE claims SET evidence_refs=?, verification_method=?, "
            "confidence=?, validity=?, version=?, parent_claim_ids=?, "
            "superseded_by=?, supersedes=?, contradiction_refs=?, state=?, "
            "audit_history=?, content_hash=? WHERE claim_id=?",
            (
                canonical_json(row["evidence_refs"]),
                row["verification_method"], row["confidence"],
                row["validity"], row["version"],
                canonical_json(row["parent_claim_ids"]),
                row["superseded_by"], canonical_json(row["supersedes"]),
                canonical_json(row["contradiction_refs"]), row["state"],
                canonical_json(row["audit_history"]), row["content_hash"],
                row["claim_id"],
            ),
        )
        self._connection.commit()
        return claim

    def all_claims(self) -> List[Claim]:
        rows = self._connection.execute(
            "SELECT * FROM claims ORDER BY created_utc, claim_id"
        ).fetchall()
        return [Claim.from_row(dict(r)) for r in rows]

    def claims_in_state(self, state: str) -> List[Claim]:
        rows = self._connection.execute(
            "SELECT * FROM claims WHERE state = ? ORDER BY claim_id",
            (state,),
        ).fetchall()
        return [Claim.from_row(dict(r)) for r in rows]

    def claims_for_subject(self, subject: str, attribute: str) -> List[Claim]:
        rows = self._connection.execute(
            "SELECT * FROM claims WHERE subject = ? AND attribute = ? "
            "ORDER BY created_utc, claim_id",
            (subject, attribute),
        ).fetchall()
        return [Claim.from_row(dict(r)) for r in rows]

    # -- capabilities -----------------------------------------------------

    def add_capability(self, capability: Capability) -> Capability:
        if self.get_capability(capability.capability_id) is not None:
            raise DuplicateRecordError(
                f"capability {capability.capability_id} already exists"
            )
        row = capability.to_row()
        self._connection.execute(
            "INSERT INTO capabilities (capability_id, description, "
            "procedure_ids, required_claim_ids, required_claim_roles, "
            "origin_agent_id, origin_generation, created_utc, "
            "demonstration_records, evaluation_task_ids, "
            "baseline_performance, successor_performance, "
            "transfer_evidence, reproducibility_evidence, "
            "validation_status, version, audit_history, content_hash) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                row["capability_id"], row["description"],
                canonical_json(row["procedure_ids"]),
                canonical_json(row["required_claim_ids"]),
                canonical_json(row["required_claim_roles"]),
                row["origin_agent_id"], row["origin_generation"],
                row["created_utc"],
                canonical_json(row["demonstration_records"]),
                canonical_json(row["evaluation_task_ids"]),
                row["baseline_performance"],
                canonical_json(row["successor_performance"]),
                canonical_json(row["transfer_evidence"]),
                canonical_json(row["reproducibility_evidence"]),
                row["validation_status"], row["version"],
                canonical_json(row["audit_history"]), row["content_hash"],
            ),
        )
        self._connection.commit()
        return capability

    def get_capability(self, capability_id: str) -> Optional[Capability]:
        row = self._connection.execute(
            "SELECT * FROM capabilities WHERE capability_id = ?",
            (capability_id,),
        ).fetchone()
        return Capability.from_row(dict(row)) if row else None

    def update_capability(self, capability: Capability) -> Capability:
        row = capability.to_row()
        self._connection.execute(
            "UPDATE capabilities SET demonstration_records=?, "
            "evaluation_task_ids=?, baseline_performance=?, "
            "successor_performance=?, transfer_evidence=?, "
            "reproducibility_evidence=?, validation_status=?, version=?, "
            "audit_history=?, content_hash=? WHERE capability_id=?",
            (
                canonical_json(row["demonstration_records"]),
                canonical_json(row["evaluation_task_ids"]),
                row["baseline_performance"],
                canonical_json(row["successor_performance"]),
                canonical_json(row["transfer_evidence"]),
                canonical_json(row["reproducibility_evidence"]),
                row["validation_status"], row["version"],
                canonical_json(row["audit_history"]), row["content_hash"],
                row["capability_id"],
            ),
        )
        self._connection.commit()
        return capability

    def all_capabilities(self) -> List[Capability]:
        rows = self._connection.execute(
            "SELECT * FROM capabilities ORDER BY created_utc, capability_id"
        ).fetchall()
        return [Capability.from_row(dict(r)) for r in rows]

    # -- evaluation records ----------------------------------------------

    def add_evaluation_record(
        self, record: EvaluationRecord
    ) -> EvaluationRecord:
        if self.get_evaluation_record(record.record_id) is not None:
            raise DuplicateRecordError(
                f"evaluation record {record.record_id} already exists"
            )
        row = record.to_row()
        self._connection.execute(
            "INSERT INTO evaluation_records (record_id, capability_id, "
            "agent_id, generation, task_set_id, task_ids, task_kind, "
            "passed, score, baseline_score, memory_snapshot_id, isolated, "
            "counterfactual_score, timestamp_utc, provenance, content_hash) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                row["record_id"], row["capability_id"], row["agent_id"],
                row["generation"], row["task_set_id"],
                canonical_json(row["task_ids"]), row["task_kind"],
                1 if row["passed"] else 0, row["score"],
                row["baseline_score"], row["memory_snapshot_id"],
                1 if row["isolated"] else 0,
                row["counterfactual_score"], row["timestamp_utc"],
                canonical_json(row["provenance"]), row["content_hash"],
            ),
        )
        self._connection.commit()
        return record

    def get_evaluation_record(
        self, record_id: str
    ) -> Optional[EvaluationRecord]:
        row = self._connection.execute(
            "SELECT * FROM evaluation_records WHERE record_id = ?",
            (record_id,),
        ).fetchone()
        if row is None:
            return None
        return EvaluationRecord(
            record_id=row["record_id"],
            capability_id=row["capability_id"],
            agent_id=row["agent_id"],
            generation=row["generation"],
            task_set_id=row["task_set_id"],
            task_ids=json.loads(row["task_ids"]),
            task_kind=row["task_kind"],
            passed=bool(row["passed"]),
            score=row["score"],
            baseline_score=row["baseline_score"],
            memory_snapshot_id=row["memory_snapshot_id"],
            isolated=bool(row["isolated"]),
            counterfactual_score=row["counterfactual_score"],
            timestamp_utc=row["timestamp_utc"],
            provenance=json.loads(row["provenance"]),
        )

    def evaluation_records_for(
        self, capability_id: str
    ) -> List[EvaluationRecord]:
        rows = self._connection.execute(
            "SELECT * FROM evaluation_records WHERE capability_id = ? "
            "ORDER BY timestamp_utc, record_id",
            (capability_id,),
        ).fetchall()
        return [
            EvaluationRecord(
                record_id=r["record_id"],
                capability_id=r["capability_id"],
                agent_id=r["agent_id"],
                generation=r["generation"],
                task_set_id=r["task_set_id"],
                task_ids=json.loads(r["task_ids"]),
                task_kind=r["task_kind"],
                passed=bool(r["passed"]),
                score=r["score"],
                baseline_score=r["baseline_score"],
                memory_snapshot_id=r["memory_snapshot_id"],
                isolated=bool(r["isolated"]),
                counterfactual_score=r["counterfactual_score"],
                timestamp_utc=r["timestamp_utc"],
                provenance=json.loads(r["provenance"]),
            )
            for r in rows
        ]

    # -- generations ------------------------------------------------------

    def add_generation(self, generation: Generation) -> Generation:
        if self.get_generation(generation.generation_id) is not None:
            raise DuplicateRecordError(
                f"generation {generation.generation_id} already exists"
            )
        row = generation.to_row()
        self._connection.execute(
            "INSERT INTO generations (generation_id, generation_index, "
            "parent_generation_id, ancestor_chain, model_id, model_digest, "
            "generation_config, memory_snapshot_id, capability_snapshot_id, "
            "acquisition_history_id, evaluation_history_id, "
            "reconciliation_history_id, knowledge_claim_count, "
            "capability_count, created_utc, version, audit_history, "
            "content_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                row["generation_id"], row["index"],
                row["parent_generation_id"],
                canonical_json(row["ancestor_chain"]), row["model_id"],
                row["model_digest"], canonical_json(row["generation_config"]),
                row["memory_snapshot_id"], row["capability_snapshot_id"],
                row["acquisition_history_id"], row["evaluation_history_id"],
                row["reconciliation_history_id"],
                row["knowledge_claim_count"], row["capability_count"],
                row["created_utc"], row["version"],
                canonical_json(row["audit_history"]), row["content_hash"],
            ),
        )
        self._connection.commit()
        return generation

    def get_generation(self, generation_id: str) -> Optional[Generation]:
        row = self._connection.execute(
            "SELECT * FROM generations WHERE generation_id = ?",
            (generation_id,),
        ).fetchone()
        return Generation.from_row(dict(row)) if row else None

    def generation_by_index(self, index: int) -> Optional[Generation]:
        row = self._connection.execute(
            "SELECT * FROM generations WHERE generation_index = ?",
            (index,)
        ).fetchone()
        return Generation.from_row(dict(row)) if row else None

    def all_generations(self) -> List[Generation]:
        rows = self._connection.execute(
            "SELECT * FROM generations ORDER BY generation_index"
        ).fetchall()
        return [Generation.from_row(dict(r)) for r in rows]


__all__ = ["Store", "AuditLog", "SCHEMA", "utc_now"]
