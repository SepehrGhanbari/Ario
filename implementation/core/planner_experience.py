"""Opt-in local Planner experience adapter. Reports are not attestations."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import uuid

from local_live_memory.planner_ledger_reader import bind_outcome, read_segment, workflow_stages

from core.ledger_memory_bridge import EpistemicLedgerBridge, MAX_LEDGER_BYTES, MAX_EVENTS, MAX_LINE_BYTES
from ario_agent import MAX_READ_BYTES, MAX_STEPS, bounded_native_append
from core.memory_consolidation import ConsolidationEngine, NodeEpistemicStatus
from core.source_monitoring import SourceMonitoringGuard
from core.working_memory import WorkingMemoryBuffer
from research.w38_receipt_fd_guard import read_bounded_regular

PAIRS = (
    ("implementation/ario_planner.py", "implementation/tests/test_planner_runtime.py"),
    ("implementation/ario_workflow.py", "implementation/tests/test_workflow_runtime.py"),
)
MAX_RECORD = 256 * 1024
MAX_RECORDS = 1000
# Both chat projections also bound the aggregate retained record bytes.
MAX_EXPERIENCE_BYTES = 16 * 1024 * 1024
# Two-stage source review: each read appears in STEP_OBSERVED and again inside
# WORKFLOW_STAGE_OBSERVED. JSON escaping can expand bytes sixfold.
# Maximum lifecycle events: workflow start/finish (2) + two tasks start/finish
# (4) + two stage observations (2) + up to 16 step observations = 24.
# Extra 1 MiB covers bounded workflow metadata and ordinary read errors.
SOURCE_REVIEW_MAX_READS = 2 * MAX_STEPS
REVIEW_LEDGER_RESERVE = 2 * SOURCE_REVIEW_MAX_READS * MAX_READ_BYTES * 6 + 1024 * 1024
REVIEW_EVENT_RESERVE = 2 + 2 * (MAX_STEPS + 3)  # 24 for MAX_STEPS=8
SCHEMA = "ARIO-LOCAL-PLANNER-EXPERIENCE-1"


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate experience field")
        out[key] = value
    return out


def native_events(raw, before, end, workflow_id, status):
    return workflow_stages(read_segment(raw, before, end, workflow_id, status), workflow_id)


def fingerprint(root, paths):
    """Bounded observable condition, not a proof of all environmental conditions."""
    if tuple(sorted(paths)) not in tuple(tuple(sorted(p)) for p in PAIRS):
        return None
    entries = []
    for name in sorted(paths):
        path = root / name
        try:
            if path.resolve() != path.absolute():
                return None
            before = path.stat()
            raw = read_bounded_regular(path, 2 * 1024 * 1024)
            after = path.stat()
            if (before.st_size, before.st_mtime_ns, before.st_mode) != (
                    after.st_size, after.st_mtime_ns, after.st_mode):
                return None
            entries.append([name, digest(raw), stat.S_IMODE(after.st_mode)])
        except (OSError, ValueError):
            return None
    return digest(canonical(entries))


class Experience:
    """Immutable per-event files, local single-writer directory, recorded-only recall.

    The native execution ledger remains the observation source. The additional
    files bind decisions and revisions to its retained prefix; neither is an
    independent witness. An incomplete decision remains visible after a crash.
    """
    def __init__(self, directory, root, ledger, goal):
        self.root = Path(root).resolve()
        self.ledger = Path(ledger).resolve()
        self.directory = Path(directory).absolute()
        if (self.directory.resolve() != self.directory or
                self.directory == self.root or self.directory == self.ledger or
                self.directory in self.ledger.parents or
                self.directory == self.root / "implementation" or
                self.root / "implementation" in self.directory.parents):
            raise ValueError("experience directory must be dedicated and separate from source and execution ledger")
        self.directory.mkdir(exist_ok=True)
        self.lock = self.directory / ".active"
        self.lock.mkdir()  # refuse concurrent runs; interrupted lock requires inspection
        try:
            self.scope = digest(canonical([str(self.root), str(self.ledger), goal]))
            self._reload("SESSION_START_VALIDATED_OUTCOMES")
        except BaseException:
            self.close()
            raise

    def close(self):
        self.lock.rmdir()

    def _reload(self, outcome_scope):
        # Same lock, scope and files; rebuild only the existing recall projection.
        self.engine = ConsolidationEngine(node_id_version="v2",
                                          default_status=NodeEpistemicStatus.RECORDED)
        self.guard = SourceMonitoringGuard()
        self.bridge = EpistemicLedgerBridge(self.engine, self.guard, report_only_tools={"scm_simulate"})
        self.rows = self._load()
        self.raw_ledger = self._ledger_bytes()
        if self.raw_ledger:
            self.bridge.ingest_agent_ledger(self.ledger, expected_sha256=digest(self.raw_ledger))
        self.relevant = self._recall()
        self.outcome_scope = outcome_scope

    def refresh_for_revision(self, prior_outcome):
        if not self.lock.is_dir():
            raise ValueError("retained lock unavailable")
        self._reload("REVISION_REBOUND_VALIDATED_OUTCOMES")
        matches = [r for r in self.relevant if r["record_sha256"] == prior_outcome]
        if len(matches) != 1:
            raise ValueError("REVISION_OUTCOME_NOT_BOUND")
        prior = matches[0]
        # Same bounded nomination pattern as the existing MCI cycle.
        self.context = [prior] + [r for r in self.context
                                  if r["record_sha256"] != prior_outcome][:3]

    def refresh_scm_continuation(self, outcome_id):
        """Rebind a just-committed synthetic outcome before the next native step."""
        if not self.lock.is_dir():
            raise ValueError("retained lock unavailable")
        self._reload("SCM_STEP_REBOUND_VALIDATED_OUTCOMES")
        matches = [r for r in self.relevant if r["record_sha256"] == outcome_id
                   and r["paths"] == [] and "scm" in r]
        if len(matches) != 1:
            raise ValueError("SCM_OUTCOME_NOT_BOUND")
        self.validate_present_history(self.raw_ledger)

    def validate_present_history(self, raw):
        # Only known retained records: joint loss cannot be detected without an
        # independently retained checkpoint. This is not a completeness claim.
        decisions = {r["sha256"]: r["payload"] for r in self.rows
                     if r["payload"].get("kind") == "DECISION"}
        recalled = {r["record_sha256"] for r in self.relevant}
        for row in self.rows:
            p = row["payload"]
            if p.get("scope") != self.scope or p.get("kind") != "OUTCOME":
                continue
            try:
                bind_outcome(raw, decisions, p)
            except (ValueError, KeyError, TypeError) as exc:
                raise ValueError("INCOMPLETE_OR_INVALID_RETAINED_HISTORY") from exc
            if row["sha256"] not in recalled:
                raise ValueError("RETAINED_OUTCOME_NOT_RECALLED")

    def _ledger_bytes(self):
        if not self.ledger.exists():
            return b""
        return read_bounded_regular(self.ledger, MAX_LEDGER_BYTES)

    def _load(self):
        rows = []
        self.record_bytes = 0
        for path in sorted(self.directory.glob("*.experience.json")):
            if len(rows) >= MAX_RECORDS:
                raise ValueError("experience record limit reached")
            raw = read_bounded_regular(path, MAX_RECORD)
            self.record_bytes += len(raw)
            if self.record_bytes > MAX_EXPERIENCE_BYTES:
                raise ValueError("experience byte budget exceeded")
            row = json.loads(raw, object_pairs_hook=unique)
            if (type(row) is not dict or set(row) != {"payload", "sha256"} or
                    digest(canonical(row["payload"])) != row["sha256"] or
                    row["payload"].get("schema") != SCHEMA or
                    path.name != row["sha256"] + ".experience.json"):
                raise ValueError("invalid retained experience")
            rows.append(row)
        return rows

    def _write(self, payload):
        if len(self.rows) >= MAX_RECORDS:
            raise ValueError("experience record limit reached")
        payload = {"schema": SCHEMA, "scope": self.scope, **payload}
        key = digest(canonical(payload))
        row = {"payload": payload, "sha256": key}
        raw = canonical(row) + b"\n"
        if len(raw) > MAX_RECORD:
            raise ValueError("experience record too large")
        if self.record_bytes + len(raw) > MAX_EXPERIENCE_BYTES:
            raise ValueError("experience byte budget exceeded")
        # Publish only fully written, synced bytes, with atomic no-replace
        # hard-link creation on filesystems supporting it (NTFS / POSIX).
        # Orphan temporary files are not committed records. Never overwrite
        # a committed record, and never fall back to a partial final write.
        target = self.directory / (key + ".experience.json")
        fd, name = tempfile.mkstemp(prefix=".pending-", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as f:
                if f.write(raw) != len(raw):
                    raise OSError("short experience write")
                f.flush()
                os.fsync(f.fileno())
            os.link(name, target)
        finally:
            Path(name).unlink(missing_ok=True)
        self.rows.append(row)
        self.record_bytes += len(raw)
        return key

    def _recall(self):
        decisions = {r["sha256"]: r["payload"] for r in self.rows
                     if r["payload"].get("kind") == "DECISION"}
        reports = []
        self.feedback_discrepancies = {}
        for row in self.rows:
            p = row["payload"]
            if p.get("scope") != self.scope or p.get("kind") != "OUTCOME":
                continue
            try:
                d, events = bind_outcome(self.raw_ledger, decisions, p)
                stages = workflow_stages(events, d["workflow_id"])
            except (ValueError, KeyError, TypeError):
                continue
            paths = d.get("paths")
            choice = d.get("choice", {})
            is_scm = (paths==[] and choice.get("kind")=="SCM_COMPUTATIONAL_EXPERIMENT")
            if not is_scm and (type(paths) is not list or tuple(paths) not in tuple(tuple(sorted(x)) for x in PAIRS)):
                continue
            fb = p.get("feedback")
            scm = None
            if is_scm:
                steps=stages[0].get("task_result",{}).get("steps",[]) if len(stages)==1 else []
                if len(steps)!=1 or steps[0].get("tool")!="scm_simulate" or type(fb) is not dict:
                    continue
                obs=steps[0].get("observation",{})
                if p["status"]=="COMPLETED":
                    if steps[0].get("status")!="SUCCEEDED" or obs.get("receipt_sha256")!=fb.get("receipt_sha256"):
                        continue
                elif p["status"]!="STOPPED" or steps[0].get("status")!="FAILED":
                    continue
                scm={"observation":obs,"next_task":fb.get("next_task"),
                     "planner_record_sha256":fb.get("planner_record_sha256"),
                     "observation_kind":"SYNTHETIC_COMPUTATIONAL_SAMPLE",
                     "claim_truth":"UNKNOWN","authority":"NONE"}
                if type(fb.get("statistical_summary")) is dict:
                    scm["statistical_summary"]=fb["statistical_summary"]
            # bind_outcome above validates the declared actions and native step
            # observations. Reuse the existing live feedback projection on that
            # bound evidence, not on a retained summary supplied by a caller.
            failure = None
            failed_step = None
            if not is_scm:
                from ario_planner import _failed_review_feedback
                native_feedback = _failed_review_feedback(
                    d["workflow"], {"workflow_id": d["workflow_id"], "stages": stages})
                if native_feedback is not None:
                    failure = native_feedback["failure_kind"]
                    failed_step = native_feedback["observations"][-1]
                # Only compare fields consumed by the historical failure
                # projection; keep the full original on disk, and expose a
                # separate, attributed review view on each reload.
                historical = {k: fb.get(k) for k in ("failure_kind", "observations")} if type(fb) is dict else None
                reconstructed = {k: native_feedback[k] for k in ("failure_kind", "observations")} if native_feedback else None
                historical_has_failure = (historical is not None and
                                          any(v is not None for v in historical.values()))
                if ((reconstructed is not None or historical_has_failure)
                        and historical != reconstructed):
                    self.feedback_discrepancies[row["sha256"]] = {
                        "outcome_id": row["sha256"], "decision_id": p["decision"],
                        "ledger_sha256": p["ledger_sha256"],
                        "historical_report": historical,
                        "historical_role": "RETAINED_REPORT_NOT_INDEPENDENT_WITNESS",
                        "native_projection": reconstructed,
                        "native_role": "BOUND_RECORDED_OBSERVATIONS_NOT_CAUSAL_PROOF",
                        "authority": "NONE", "claim_truth": "UNKNOWN",
                    }
            now = fingerprint(self.root, paths)
            same = now is not None and now == d.get("conditions")
            report = {"record_sha256": row["sha256"], "decision_sha256": p["decision"],
                      "paths": paths, "status": p["status"], "failure_kind": failure,
                      "same_observed_conditions": same,
                      "failed_step": failed_step,
                      "cause": "UNKNOWN",
                      "repair_verified": "UNKNOWN", "source": "REPORTED_UNVERIFIED",
                      "workflow_id": d["workflow_id"]}
            if scm is not None:
                report["scm"]=scm
            assertion = canonical(report).decode("ascii")
            attr = self.guard.record_unverified_ledger_report(assertion, record_sha256=row["sha256"])
            self.engine.ingest_event_stream([(row["sha256"], {"concept": "planner_experience:" + self.scope,
                                                                "assertion": assertion, "status": "RECORDED"})])
            reports.append((report, attr))
        self.engine.validate_lineage_integrity()
        recalled = {n.assertion for n in self.engine.retrieve_active_context("planner_experience:" + self.scope)}
        # Native ledger offsets, not filenames/hashes, establish local order.
        end_offsets = {r["sha256"]: r["payload"]["ledger_bytes"]
                       for r in self.rows if r["payload"].get("kind") == "OUTCOME"
                       and type(r["payload"].get("ledger_bytes")) is int}
        def blocking(pair):
            return bool(pair[0]["same_observed_conditions"] and pair[0]["failure_kind"])
        reports.sort(key=lambda pair: (not blocking(pair),
                                       -end_offsets[pair[0]["record_sha256"]],
                                       pair[0]["record_sha256"]))
        eligible = [pair for pair in reports if pair[1].assertion in recalled]
        # Reserve one blocking report per affected pair before filling the budget.
        first = []
        seen_pairs = set()
        for pair in eligible:
            key = tuple(pair[0]["paths"])
            if blocking(pair) and key not in seen_pairs:
                first.append(pair)
                seen_pairs.add(key)
        selected_ids = {pair[0]["record_sha256"] for pair in first}
        selected = first + [pair for pair in eligible if pair[0]["record_sha256"] not in selected_ids]
        focus = WorkingMemoryBuffer(capacity=4, source_guard=self.guard)
        for report, attr in selected[:4]:
            focus.ingest("planner_experience:" + self.scope, attr.assertion, attr)
        self.context = [json.loads(c.assertion) for c in focus.active_chunks]
        return [r for r, _ in reports]

    def bound_failure_feedback(self, outcome_id):
        """Rebuild feedback from the original bound ledger, never a saved summary."""
        if self._ledger_bytes() != self.raw_ledger:
            raise ValueError("native ledger changed since retained recall")
        rows = {r["sha256"]: r["payload"] for r in self.rows}
        matches = [r for r in self.relevant if r["record_sha256"] == outcome_id]
        if len(matches) != 1:
            raise ValueError("outcome not bound to retained scope")
        report = matches[0]
        outcome = rows[outcome_id]
        decision, events = bind_outcome(self.raw_ledger, rows, outcome)
        if outcome["scope"] != self.scope or not decision.get("paths"):
            return None
        from ario_planner import _failed_review_feedback
        return _failed_review_feedback(decision["workflow"], {
            "workflow_id": decision["workflow_id"],
            "stages": workflow_stages(events, decision["workflow_id"])})

    def blocks(self, paths):
        current = fingerprint(self.root, paths)
        if current is None:
            return []
        return [r["record_sha256"] for r in self.relevant
                if r["failure_kind"] and r["paths"] == sorted(paths)
                # Re-evaluate the exact fingerprint used by the retained decision.
                and any(x["sha256"] == r["decision_sha256"] and
                        x["payload"].get("conditions") == current for x in self.rows)]

    def gate_preview(self):
        """Validated outcomes at the start of the current recall epoch.
        Revisions rebind the newly committed outcome under the existing lock.
        A zero count refers only to validated present records, not all history.
        """
        selected = {r["record_sha256"] for r in self.context}
        preview = []
        for paths in PAIRS:
            blocked = self.blocks(paths)
            preview.append({"paths": sorted(paths),
                            "outcome_scope": getattr(self, "outcome_scope", "SESSION_START_VALIDATED_OUTCOMES"),
                            "blocking_count": len(blocked),
                            "example_record_sha256": blocked[0] if blocked else None,
                            "blocking_reports_omitted_from_context": sum(k not in selected for k in blocked)})
        return preview

    def retain_p0_critique(self, outcome_id, prior_raw, response_raw, *, prior_origin):
        """Append an explicitly nominated report, never an OUTCOME or semantic fact."""
        from research import ario_p0_native_review_slice as p0
        if not self.lock.is_dir():
            raise ValueError("retained lock unavailable")
        receipt = p0.audit_mutual_critique(self, outcome_id, prior_raw, response_raw,
                                           prior_origin=prior_origin)
        payload = {"outcome_id":outcome_id,"prior_raw":prior_raw,"response_raw":response_raw,
                   "prior_origin":prior_origin,"receipt":receipt}
        # Exact duplicate publication is idempotent within present history.
        matches = [r for r in self.rows if r["payload"].get("scope")==self.scope
                   and r["payload"].get("kind")=="CHOICE"
                   and r["payload"].get("status")=="P0_CRITIQUE_RECORDED_ONLY"
                   and r["payload"].get("choice")=={"p0_critique_report":payload}]
        if len(matches)>1:
            raise ValueError("ambiguous duplicate critique reports")
        if matches:
            self.rebind_p0_critique(matches[0]["sha256"])
            return matches[0]["sha256"]
        return self.choice_only({"p0_critique_report":payload},
                                "P0_CRITIQUE_RECORDED_ONLY",prior=outcome_id)

    def rebind_p0_critique(self, record_sha256):
        """Read a nominated existing report, check bytes and rebuild the audit."""
        from research import ario_p0_native_review_slice as p0
        if not self.lock.is_dir() or not p0._hex(record_sha256):
            raise ValueError("invalid critique nomination")
        raw = read_bounded_regular(self.directory/(record_sha256+".experience.json"), MAX_RECORD)
        row = json.loads(raw,object_pairs_hook=unique)
        if (type(row) is not dict or set(row)!={"sha256","payload"}
                or row["sha256"]!=record_sha256 or digest(canonical(row["payload"]))!=record_sha256
                or row not in self.rows):
            raise ValueError("critique record identity mismatch")
        value=row["payload"]
        if (value.get("scope")!=self.scope or value.get("schema")!=SCHEMA
                or value.get("kind")!="CHOICE" or value.get("status")!="P0_CRITIQUE_RECORDED_ONLY"
                or value.get("failure") is not False or value.get("paths")!=[] or value.get("blocked_by")!=[]
                or type(value.get("choice")) is not dict or set(value["choice"])!={"p0_critique_report"}):
            raise ValueError("critique record is not report-only")
        report=value["choice"]["p0_critique_report"]
        if (type(report) is not dict or set(report)!={"outcome_id","prior_raw","response_raw","prior_origin","receipt"}
                or value.get("prior")!=report["outcome_id"]
                or report["outcome_id"] not in value.get("recalled",[])):
            raise ValueError("invalid retained critique reference")
        # Check exact source rows again, not only the cached recall or report file.
        matches = [r for r in self.relevant if r["record_sha256"] == report["outcome_id"]]
        if len(matches) != 1:
            raise ValueError("historical critique outcome not bound")
        for ident in (report["outcome_id"], matches[0]["decision_sha256"]):
            source = json.loads(read_bounded_regular(self.directory/(ident+".experience.json"), MAX_RECORD),
                                object_pairs_hook=unique)
            if (type(source) is not dict or set(source)!={"sha256","payload"}
                    or source["sha256"]!=ident or digest(canonical(source["payload"]))!=ident
                    or source not in self.rows):
                raise ValueError("historical critique source changed")
        receipt=p0.audit_mutual_critique(self,report["outcome_id"],report["prior_raw"],report["response_raw"],
                                        prior_origin=report["prior_origin"],_historical=True)
        if receipt!=report["receipt"]:
            raise ValueError("retained critique receipt mismatch")
        return {"record_sha256":record_sha256,**report}

    def select_nominated_p0_context(self, handoff):
        """Opt-in bounded wire selection, not a change to default recall or final gate."""
        from research import ario_p0_native_review_slice as p0
        if not self.lock.is_dir() or self.rebind_p0_critique(handoff["record_sha256"]) != handoff:
            raise ValueError("historical critique nomination changed")
        ident = handoff["outcome_id"]
        if any(r["record_sha256"] == ident for r in self.context[:p0.MAX_ADVICE]):
            return
        matches = [r for r in self.relevant if r["record_sha256"] == ident]
        if len(matches) != 1:
            raise ValueError("historical critique outcome not bound")
        # Preserve highest-ranked current report; reserve one advice slot for
        # the exact nomination. Keep other context slots and full native gate.
        remaining = [r for r in self.context if r["record_sha256"] != ident]
        self.context = (remaining[:1] + matches + remaining[1:])[:4]

    def choice_only(self, choice, status, *, prior=None, paths=None, blocked_by=None):
        selected = sorted(paths or ())
        blocked = sorted(set(blocked_by or ()))
        if blocked and (tuple(selected) not in tuple(tuple(sorted(p)) for p in PAIRS)
                        or status != "RETAINED_FAILURE_SAME_CONDITIONS"):
            raise ValueError("invalid retained gate binding")
        return self._write({"kind": "CHOICE", "run": uuid.uuid4().hex,
                            "choice": choice, "status": status, "prior": prior,
                            "paths": selected, "blocked_by": blocked,
                            "recalled": [r["record_sha256"] for r in self.context],
                            "failure": False})

    def begin(self, workflow, choice, paths, *, prior=None):
        if len(self.rows) + 2 > MAX_RECORDS:
            raise ValueError("insufficient retained experience capacity for decision and outcome")
        raw = self._ledger_bytes()
        # Scope of the reservation is the fixed two-stage read-only Planner
        # protocol, or the separate one-stage SCM computational experiment.
        stages = workflow.get("stages", [])
        if len(canonical(workflow)) > MAX_RECORD // 4:
            raise ValueError("unsupported retained workflow reservation")
        scm = False
        if len(stages) == 1:
            task = stages[0].get("task", {})
            actions = task.get("actions", [])
            scm = (len(actions) == 1 and actions[0].get("tool") == "scm_simulate"
                   and paths == [] and type(choice) is dict
                   and choice.get("kind") == "SCM_COMPUTATIONAL_EXPERIMENT")
            if (not scm
                    or not 1 <= len(actions) <= MAX_STEPS
                    or task.get("success_criteria") or task.get("failure_diagnostics")
                    or stages[0].get("when")):
                raise ValueError("unsupported retained workflow reservation")
        else:
            from ario_planner import _source_review_paths
            if paths == [] or _source_review_paths(workflow) != set(paths or []):
                raise ValueError("unsupported retained workflow reservation")
            for stage in stages:
                task = stage.get("task", {})
                actions = task.get("actions") or []
                if (not 1 <= len(actions) <= MAX_STEPS
                        or any(a.get("tool") != "read_text" for a in actions)
                        or task.get("success_criteria") or task.get("failure_diagnostics")):
                    raise ValueError("unsupported retained workflow reservation")
        if raw and not raw.endswith(b"\n"):
            raise ValueError("incomplete native ledger; review not started")
        if (len(raw) + REVIEW_LEDGER_RESERVE > MAX_LEDGER_BYTES
                or raw.count(b"\n") + REVIEW_EVENT_RESERVE > MAX_EVENTS
                or self.record_bytes + 2 * MAX_RECORD > MAX_EXPERIENCE_BYTES):
            raise ValueError("RETAINED_CAPACITY_REQUIRED: review not started; history preserved")
        return self._write({"kind": "DECISION", "run": uuid.uuid4().hex,
                            "ledger_before_bytes": len(raw), "ledger_before_sha256": digest(raw),
                            "workflow_id": workflow["workflow_id"], "workflow": workflow,
                            "choice": choice, "paths": sorted(paths or ()),
                            "conditions": fingerprint(self.root, paths or ()),
                            "prior": prior,
                            "recalled": [r["record_sha256"] for r in self.context]})

    def execution_budget(self, decision):
        # Recheck the exact prefix just before entering the executor. The
        # native append guard is a second line of defense if the estimate
        # is exceeded. An interrupted review retains its decision, not a
        # fabricated outcome; already-written valid events remain readable.
        d = next(r["payload"] for r in self.rows if r["sha256"] == decision)
        raw = self._ledger_bytes()
        if (len(raw) != d["ledger_before_bytes"] or
                digest(raw) != d["ledger_before_sha256"]):
            raise ValueError("native ledger changed before retained execution")
        # Never let a known missing/corrupt historical binding loosen execution.
        self.validate_present_history(raw)
        if d.get("paths") and fingerprint(self.root, d["paths"]) is None:
            raise ValueError("UNKNOWN_OBSERVED_CONDITIONS")
        return bounded_native_append(
            self.ledger, initial_bytes=len(raw), initial_events=raw.count(b"\n"),
            max_bytes=MAX_LEDGER_BYTES, max_events=MAX_EVENTS,
            max_line_bytes=MAX_LINE_BYTES)

    def finish(self, decision, outcome, feedback):
        raw = self._ledger_bytes()
        d = next(r["payload"] for r in self.rows if r["sha256"] == decision)
        before = d["ledger_before_bytes"]
        if digest(raw[:before]) != d["ledger_before_sha256"]:
            raise ValueError("execution ledger prefix changed during attempt")
        native_events(raw, before, len(raw), d["workflow_id"], outcome["status"])
        return self._write({"kind": "OUTCOME", "decision": decision,
                            "status": outcome["status"], "workflow_id": outcome["workflow_id"],
                            "feedback": feedback, "result_sha256": digest(canonical(outcome)),
                            "ledger_bytes": len(raw), "ledger_sha256": digest(raw),
                            "claim_truth": "UNKNOWN", "benefit_verified": "UNKNOWN",
                            "repair_verified": "UNKNOWN"})
