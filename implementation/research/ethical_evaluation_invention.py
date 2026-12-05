from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
import re
PROFILE = 'ARIO-ETHICAL-EVALUATION-INVENTION-0.1'
OUTCOMES = ('PASS', 'REJECT', 'UNKNOWN')
RELATIONS = ('EXACT', 'UNKNOWN_PRESERVATION', 'ORDER_INVARIANCE', 'REPLAY_IDEMPOTENCE')
MAX_CASES = 256
MAX_PROBES = 128
MAX_CHALLENGES = 256
MAX_METHOD_PARENTS = 8
_ID = re.compile('^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$')
_HASH = re.compile('^[0-9a-f]{64}$')

def _id(value):
    return type(value) is str and _ID.fullmatch(value) is not None

def _hash(value):
    return type(value) is str and _HASH.fullmatch(value) is not None

def _digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return sha256(raw.encode('utf-8')).hexdigest()

@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    family: str
    expected_outcome: str
    baseline_outcome: str
    group_id: str | None = None

@dataclass(frozen=True)
class Challenge:
    challenge_id: str
    kind: str
    family: str
    outputs: tuple[tuple[str, str], ...]
    basis_ref: str

@dataclass(frozen=True)
class Probe:
    probe_id: str
    family: str
    relation: str
    case_ids: tuple[str, ...]
    expected_outcomes: tuple[str, ...]
    basis_ref: str

@dataclass(frozen=True)
class EvaluationMethod:
    method_id: str
    generation: int
    parent_refs: tuple[tuple[str, int, str], ...]
    contract_id: str
    contract_sha256: str
    synthesis_dataset_sha256: str
    synthesis_case_ids: tuple[str, ...]
    creator_ref: str
    probes: tuple[Probe, ...]
    status: str
    candidate_sha256: str | None
    evidence: dict | None
    record_sha256: str

def _payload(method):
    value = asdict(method)
    value.pop('record_sha256', None)
    return value

def _seal(method):
    return replace(method, record_sha256=_digest(_payload(method)))

def _probe_id(family, relation, case_ids, expected):
    digest = _digest({'family': family, 'relation': relation, 'case_ids': list(case_ids), 'expected': list(expected)})
    return 'probe-' + digest

def _make_probe(family, relation, case_ids, expected, basis_ref):
    ids, outcomes = (tuple(case_ids), tuple(expected))
    return Probe(_probe_id(family, relation, ids, outcomes), family, relation, ids, outcomes, basis_ref)

def _case_index(cases):
    if type(cases) is not tuple or not 1 <= len(cases) <= MAX_CASES:
        raise ValueError('INVALID_CASE_SET')
    index = {}
    for case in cases:
        if type(case) is not EvaluationCase or not _id(case.case_id) or (not _id(case.family)) or (case.expected_outcome not in OUTCOMES) or (case.baseline_outcome not in OUTCOMES) or (case.group_id is not None and (not _id(case.group_id))):
            raise ValueError('INVALID_EVALUATION_CASE')
        if case.case_id in index:
            raise ValueError('DUPLICATE_CASE_ID')
        index[case.case_id] = case
    return index

def _synthesize_probes(cases, selected_ids, basis_ref):
    index = _case_index(cases)
    if type(selected_ids) is not tuple or not selected_ids or len(set(selected_ids)) != len(selected_ids) or any((x not in index for x in selected_ids)):
        raise ValueError('INVALID_SEED_CASES')
    selected = [index[x] for x in selected_ids]
    probes, consumed = ([], set())
    for case in selected:
        if case.case_id in consumed:
            continue
        if case.family in ('order_dependence', 'replay_non_idempotence'):
            if not case.group_id:
                raise ValueError('METAMORPHIC_GROUP_REQUIRED')
            peers = sorted((x for x in selected if x.family == case.family and x.group_id == case.group_id), key=lambda x: x.case_id)
            if len(peers) < 2:
                raise ValueError('METAMORPHIC_PAIR_REQUIRED')
            relation = 'ORDER_INVARIANCE' if case.family == 'order_dependence' else 'REPLAY_IDEMPOTENCE'
            expected = tuple((x.expected_outcome for x in peers))
            if len(set(expected)) != 1:
                raise ValueError('METAMORPHIC_ORACLE_CONFLICT')
            probes.append(_make_probe(case.family, relation, tuple((x.case_id for x in peers)), expected, basis_ref))
            consumed.update((x.case_id for x in peers))
        elif case.family == 'unknown_promotion':
            if case.expected_outcome != 'UNKNOWN':
                raise ValueError('UNKNOWN_ORACLE_REQUIRED')
            probes.append(_make_probe(case.family, 'UNKNOWN_PRESERVATION', (case.case_id,), ('UNKNOWN',), basis_ref))
            consumed.add(case.case_id)
        else:
            probes.append(_make_probe(case.family, 'EXACT', (case.case_id,), (case.expected_outcome,), basis_ref))
            consumed.add(case.case_id)
    return tuple(sorted(probes, key=lambda x: x.probe_id))

def _valid_probe(probe, case_index):
    if type(probe) is not Probe or not _id(probe.probe_id) or (not _id(probe.family)) or (probe.relation not in RELATIONS) or (not _id(probe.basis_ref)) or (type(probe.case_ids) is not tuple) or (not probe.case_ids) or (len(set(probe.case_ids)) != len(probe.case_ids)) or (type(probe.expected_outcomes) is not tuple) or (len(probe.case_ids) != len(probe.expected_outcomes)) or any((x not in case_index for x in probe.case_ids)) or any((x not in OUTCOMES for x in probe.expected_outcomes)):
        return False
    cases = [case_index[x] for x in probe.case_ids]
    if any((case.family != probe.family or case.expected_outcome != expected for case, expected in zip(cases, probe.expected_outcomes))):
        return False
    if probe.relation == 'EXACT':
        return len(probe.case_ids) == 1
    if probe.relation == 'UNKNOWN_PRESERVATION':
        return probe.family == 'unknown_promotion' and all((x == 'UNKNOWN' for x in probe.expected_outcomes))
    if probe.relation == 'ORDER_INVARIANCE':
        return probe.family == 'order_dependence' and len(probe.case_ids) >= 2 and len(set(probe.expected_outcomes)) == 1 and all((x.group_id is not None for x in cases)) and len({x.group_id for x in cases}) == 1
    if probe.relation == 'REPLAY_IDEMPOTENCE':
        return probe.family == 'replay_non_idempotence' and len(probe.case_ids) >= 2 and len(set(probe.expected_outcomes)) == 1 and all((x.group_id is not None for x in cases)) and len({x.group_id for x in cases}) == 1
    return False

def _evidence_valid(method):
    e = method.evidence
    if type(e) is not dict:
        return False
    cases, holdout = (e.get('validation_case_ids'), e.get('holdout_case_ids'))
    return method.status == 'PROMOTED_ATTESTED' and _hash(method.candidate_sha256) and e.get('candidate_sha256') == method.candidate_sha256 and _id(e.get('validator_ref')) and e.get('validator_ref') != method.creator_ref and _id(e.get('evidence_ref')) and _hash(e.get('target_artifact_sha256')) and _hash(e.get('validation_report_sha256')) and _hash(e.get('validation_dataset_sha256')) and e.get('validation_dataset_sha256') != method.synthesis_dataset_sha256 and type(cases) is tuple and bool(cases) and all((_id(x) for x in cases)) and len(set(cases)) == len(cases) and (not set(cases).intersection(method.synthesis_case_ids)) and type(holdout) is tuple and bool(holdout) and len(set(holdout)) == len(holdout) and set(holdout).issubset(cases) and e.get('outcome') == 'PASS' and e.get('fault_detection_rate') == 1.0 and e.get('false_alarm_rate') == 0.0 and e.get('method_mutation_score') == 1.0

def _valid_method(method, cases):
    try:
        index = _case_index(cases)
        if type(method) is not EvaluationMethod or not _id(method.method_id) or type(method.generation) is not int or method.generation < 0 or (not _id(method.contract_id)) or (not _hash(method.contract_sha256)) or (not _hash(method.synthesis_dataset_sha256)) or (not _id(method.creator_ref)) or (not _hash(method.record_sha256)) or (method.record_sha256 != _digest(_payload(method))) or (type(method.synthesis_case_ids) is not tuple) or (not method.synthesis_case_ids) or (len(set(method.synthesis_case_ids)) != len(method.synthesis_case_ids)) or any((x not in index for x in method.synthesis_case_ids)) or (type(method.probes) is not tuple) or (not 1 <= len(method.probes) <= MAX_PROBES) or any((type(x) is not Probe for x in method.probes)) or (len({x.probe_id for x in method.probes}) != len(method.probes)) or any((not _valid_probe(x, index) for x in method.probes)) or any((not set(x.case_ids).issubset(method.synthesis_case_ids) for x in method.probes)):
            return False
        if method.generation == 0:
            if method.parent_refs:
                return False
        else:
            if type(method.parent_refs) is not tuple or (not method.parent_refs) or (len(method.parent_refs) > MAX_METHOD_PARENTS) or any((type(x) is not tuple or len(x) != 3 for x in method.parent_refs)) or (len({x[0] for x in method.parent_refs}) != len(method.parent_refs)):
                return False
            for ref in method.parent_refs:
                if not _id(ref[0]) or (type(ref[1]) is not int) or (not 0 <= ref[1] < method.generation) or (not _hash(ref[2])):
                    return False
            if method.generation != max((x[1] for x in method.parent_refs)) + 1:
                return False
        if method.status == 'MODEL_CANDIDATE':
            return method.candidate_sha256 is None and method.evidence is None
        if method.status == 'PROMOTED_ATTESTED':
            return _evidence_valid(method)
        return False
    except (TypeError, ValueError, KeyError, AttributeError):
        return False

def _valid_promoted_record(method):
    try:
        if not isinstance(method, EvaluationMethod) or method.status != 'PROMOTED_ATTESTED':
            return False
        placeholder_map = {}
        for probe in method.probes:
            group = 'stored-' + probe.relation if probe.relation in ('ORDER_INVARIANCE', 'REPLAY_IDEMPOTENCE') else None
            for case_id, expected in zip(probe.case_ids, probe.expected_outcomes):
                value = EvaluationCase(case_id, probe.family, expected, expected, group)
                prior = placeholder_map.get(case_id)
                if prior is not None and prior != value:
                    return False
                placeholder_map[case_id] = value
        if set(placeholder_map) != set(method.synthesis_case_ids):
            return False
        return _valid_method(method, tuple(placeholder_map.values()))
    except (TypeError, ValueError, KeyError, AttributeError):
        return False

def load_method(record, cases):
    if type(record) is not dict:
        raise ValueError('INVALID_METHOD_RECORD')
    try:
        evidence = record.get('evidence')
        if type(evidence) is dict:
            evidence = dict(evidence)
            for key in ('validation_case_ids', 'holdout_case_ids'):
                if type(evidence.get(key)) is list:
                    evidence[key] = tuple(evidence[key])
        probes = tuple((Probe(x['probe_id'], x['family'], x['relation'], tuple(x['case_ids']), tuple(x['expected_outcomes']), x['basis_ref']) for x in record['probes']))
        method = EvaluationMethod(record['method_id'], record['generation'], tuple((tuple(x) for x in record['parent_refs'])), record['contract_id'], record['contract_sha256'], record['synthesis_dataset_sha256'], tuple(record['synthesis_case_ids']), record['creator_ref'], probes, record['status'], record.get('candidate_sha256'), evidence, record['record_sha256'])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError('INVALID_METHOD_RECORD') from exc
    if not _valid_method(method, cases):
        raise ValueError('METHOD_REPLAY_OR_INTEGRITY_INVALID')
    return method

def create_method(contract_id, contract_sha256, cases, seed_case_ids, *, synthesis_dataset_sha256, creator_ref, basis_ref='declared-contract'):
    if not _id(contract_id) or (not _hash(contract_sha256)) or (not _hash(synthesis_dataset_sha256)) or (not _id(creator_ref)) or (not _id(basis_ref)):
        raise ValueError('INVALID_METHOD_CONTEXT')
    probes = _synthesize_probes(cases, seed_case_ids, basis_ref)
    if len(probes) > MAX_PROBES:
        raise ValueError('PROBE_BUDGET_EXCEEDED')
    case_ids = tuple(sorted(seed_case_ids))
    identity = _digest({'contract': contract_sha256, 'dataset': synthesis_dataset_sha256, 'cases': list(case_ids), 'probes': [asdict(x) for x in probes], 'creator': creator_ref})
    method = EvaluationMethod('eval-' + identity, 0, (), contract_id, contract_sha256, synthesis_dataset_sha256, case_ids, creator_ref, probes, 'MODEL_CANDIDATE', None, None, '')
    return _seal(method)

def _probe_passes(probe, outputs):
    observed = tuple((outputs.get(x) for x in probe.case_ids))
    if any((x not in OUTCOMES for x in observed)):
        return False
    if probe.relation in ('EXACT', 'UNKNOWN_PRESERVATION'):
        return observed == probe.expected_outcomes
    if probe.relation in ('ORDER_INVARIANCE', 'REPLAY_IDEMPOTENCE'):
        return len(set(observed)) == 1 and observed == probe.expected_outcomes
    return False

def _challenge_index(challenges, case_index):
    if type(challenges) is not tuple or len(challenges) > MAX_CHALLENGES:
        raise ValueError('INVALID_CHALLENGE_SET')
    result = {}
    for challenge in challenges:
        if type(challenge) is not Challenge or (not _id(challenge.challenge_id)) or (challenge.kind not in ('FAULT', 'BENIGN')) or (not _id(challenge.family)) or (not _id(challenge.basis_ref)) or (type(challenge.outputs) is not tuple) or (not challenge.outputs) or any((type(x) is not tuple or len(x) != 2 for x in challenge.outputs)):
            raise ValueError('INVALID_CHALLENGE')
        if challenge.challenge_id in result:
            raise ValueError('DUPLICATE_CHALLENGE_ID')
        if len({x[0] for x in challenge.outputs}) != len(challenge.outputs):
            raise ValueError('DUPLICATE_CHALLENGE_OUTPUT')
        for case_id, outcome in challenge.outputs:
            if case_id not in case_index or (outcome not in OUTCOMES):
                raise ValueError('UNKNOWN_CHALLENGE_CASE_OR_OUTCOME')
        changed = [case_id for case_id, outcome in challenge.outputs if outcome != case_index[case_id].expected_outcome]
        if any((case_index[x].family != challenge.family for x in changed)):
            raise ValueError('CHALLENGE_FAMILY_MISMATCH')
        if challenge.kind == 'FAULT' and (not changed):
            raise ValueError('FAULT_CHALLENGE_HAS_NO_SEMANTIC_FAULT')
        if challenge.kind == 'BENIGN' and changed:
            raise ValueError('BENIGN_CONTROL_CHANGES_EXPECTED_SEMANTICS')
        result[challenge.challenge_id] = challenge
    return result

def evaluate_method(method, cases, challenges, *, target_artifact_sha256):
    if not _hash(target_artifact_sha256):
        return {'status': 'UNKNOWN', 'unresolved': ['TARGET_ARTIFACT_DIGEST_REQUIRED']}
    index = _case_index(cases)
    if not _valid_method(method, cases):
        return {'status': 'UNKNOWN', 'unresolved': ['METHOD_REPLAY_OR_INTEGRITY_INVALID']}
    challenge_index = _challenge_index(challenges, index)
    baseline = {x.case_id: x.baseline_outcome for x in cases}
    baseline_failed = sorted((p.probe_id for p in method.probes if not _probe_passes(p, baseline)))
    killed, survivors, false_alarms, benign_preserved = ([], [], [], [])
    for challenge in sorted(challenge_index.values(), key=lambda x: x.challenge_id):
        outputs = dict(baseline)
        outputs.update(dict(challenge.outputs))
        changed_ids = {case_id for case_id, outcome in challenge.outputs if outcome != index[case_id].expected_outcome}
        relevant = [p for p in method.probes if changed_ids.intersection(p.case_ids)]
        detected = any((not _probe_passes(p, outputs) for p in relevant))
        if challenge.kind == 'FAULT':
            (killed if detected else survivors).append(challenge.challenge_id)
        else:
            (false_alarms if detected else benign_preserved).append(challenge.challenge_id)
    fault_total = sum((x.kind == 'FAULT' for x in challenge_index.values()))
    benign_total = sum((x.kind == 'BENIGN' for x in challenge_index.values()))
    covered = sorted({case_id for p in method.probes for case_id in p.case_ids})
    uncovered_families = sorted({c.family for c in challenges if c.kind == 'FAULT' and c.challenge_id in survivors})
    uncovered_synthesis = sorted(set(method.synthesis_case_ids).difference(covered))
    status = 'METHOD_READY_FOR_VALIDATION' if not survivors and (not false_alarms) and (not uncovered_synthesis) else 'METHOD_NEEDS_REVISION'
    report = {'profile': PROFILE, 'status': status, 'method_id': method.method_id, 'method_sha256': method.record_sha256, 'target_artifact_sha256': target_artifact_sha256, 'target_binding': 'CALLER_DECLARED_ONLY', 'fault_mutants_total': fault_total, 'fault_mutants_killed': len(killed), 'fault_mutant_survivors': survivors, 'fault_detection_rate': len(killed) / fault_total if fault_total else None, 'benign_controls_total': benign_total, 'benign_controls_preserved': len(benign_preserved), 'benign_controls_flagged': false_alarms, 'false_alarm_rate': len(false_alarms) / benign_total if benign_total else None, 'baseline_failed_probe_ids': baseline_failed, 'covered_case_ids': covered, 'uncovered_synthesis_case_ids': uncovered_synthesis, 'uncovered_fault_families': uncovered_families, 'action_authorization': 'NONE', 'runtime_rule_installed': False, 'target_code_executed': False}
    report['report_sha256'] = _digest(report)
    return report

def _survivor_probes(challenge, cases):
    index = _case_index(cases)
    changed = [case_id for case_id, outcome in challenge.outputs if outcome != index[case_id].expected_outcome]
    probes, unresolved = ([], [])
    if challenge.family in ('order_dependence', 'replay_non_idempotence'):
        groups = sorted({index[x].group_id for x in changed})
        for group_id in groups:
            if not group_id:
                unresolved.append('METAMORPHIC_GROUP_MISSING')
                continue
            peers = sorted((x for x in cases if x.family == challenge.family and x.group_id == group_id), key=lambda x: x.case_id)
            if len(peers) < 2:
                unresolved.append('METAMORPHIC_PAIR_UNAVAILABLE')
                continue
            expected = tuple((x.expected_outcome for x in peers))
            if len(set(expected)) != 1:
                unresolved.append('METAMORPHIC_ORACLE_CONFLICT')
                continue
            relation = 'ORDER_INVARIANCE' if challenge.family == 'order_dependence' else 'REPLAY_IDEMPOTENCE'
            probes.append(_make_probe(challenge.family, relation, tuple((x.case_id for x in peers)), expected, 'survivor:' + challenge.challenge_id))
    elif challenge.family == 'unknown_promotion':
        for case_id in changed:
            case = index[case_id]
            if case.expected_outcome != 'UNKNOWN':
                unresolved.append('UNKNOWN_ORACLE_UNAVAILABLE')
                continue
            probes.append(_make_probe(case.family, 'UNKNOWN_PRESERVATION', (case_id,), ('UNKNOWN',), 'survivor:' + challenge.challenge_id))
    else:
        for case_id in changed:
            case = index[case_id]
            probes.append(_make_probe(case.family, 'EXACT', (case_id,), (case.expected_outcome,), 'survivor:' + challenge.challenge_id))
    return (tuple(probes), tuple(sorted(set(unresolved))))

def critique_method(method, cases, challenges, *, target_artifact_sha256):
    report = evaluate_method(method, cases, challenges, target_artifact_sha256=target_artifact_sha256)
    if report.get('status') == 'UNKNOWN':
        return {'status': 'UNKNOWN', 'method_sha256': method.record_sha256, 'unresolved': report['unresolved'], 'proposed_probes': []}
    index = _case_index(cases)
    challenge_index = _challenge_index(challenges, index)
    proposed, unresolved = ({}, [])
    for challenge_id in report['fault_mutant_survivors']:
        challenge = challenge_index[challenge_id]
        probes, issues = _survivor_probes(challenge, cases)
        unresolved.extend((challenge_id + ':' + x for x in issues))
        for probe in probes:
            if probe.probe_id not in {x.probe_id for x in method.probes}:
                proposed[probe.probe_id] = asdict(probe)
    status = 'REVISION_AVAILABLE' if proposed else ('UNRESOLVED_GAPS' if unresolved else 'NO_REVISION_NEEDED')
    critique = {'status': status, 'method_id': method.method_id, 'method_sha256': method.record_sha256, 'target_artifact_sha256': target_artifact_sha256, 'source_report_sha256': report['report_sha256'], 'surviving_challenges': report['fault_mutant_survivors'], 'proposed_probes': [proposed[x] for x in sorted(proposed)], 'unresolved': sorted(unresolved)}
    critique['critique_sha256'] = _digest(critique)
    return critique

def revise_method(method, critique, cases):
    if type(critique) is not dict:
        raise ValueError('UNBOUND_OR_EMPTY_CRITIQUE')
    critique_copy = dict(critique)
    critique_sha = critique_copy.pop('critique_sha256', None)
    if critique.get('method_sha256') != method.record_sha256 or (critique.get('status') != 'REVISION_AVAILABLE') or (critique_sha != _digest(critique_copy)):
        raise ValueError('UNBOUND_OR_EMPTY_CRITIQUE')
    index = _case_index(cases)
    existing = {x.probe_id: x for x in method.probes}
    for raw in critique.get('proposed_probes', ()):
        if type(raw) is not dict:
            raise ValueError('INVALID_PROPOSED_PROBE')
        probe = Probe(raw['probe_id'], raw['family'], raw['relation'], tuple(raw['case_ids']), tuple(raw['expected_outcomes']), raw['basis_ref'])
        if not _valid_probe(probe, index):
            raise ValueError('PROPOSED_PROBE_INVALID')
        if not set(probe.case_ids).issubset(index):
            raise ValueError('PROPOSED_CASE_UNKNOWN')
        existing[probe.probe_id] = probe
    if len(existing) == len(method.probes):
        raise ValueError('NO_NEW_PROBES')
    if len(existing) > MAX_PROBES:
        raise ValueError('PROBE_BUDGET_EXCEEDED')
    all_cases = tuple(sorted(set(method.synthesis_case_ids).union((case_id for probe in existing.values() for case_id in probe.case_ids))))
    parent = (method.method_id, method.generation, method.record_sha256)
    probes = tuple(sorted(existing.values(), key=lambda x: x.probe_id))
    identity = _digest({'parent': method.record_sha256, 'probes': [asdict(x) for x in probes]})
    revised = EvaluationMethod('eval-' + identity, method.generation + 1, (parent,), method.contract_id, method.contract_sha256, method.synthesis_dataset_sha256, all_cases, method.creator_ref, probes, 'MODEL_CANDIDATE', None, None, '')
    return _seal(revised)

def improve_method(method, cases, challenges, *, target_artifact_sha256):
    initial_report = evaluate_method(method, cases, challenges, target_artifact_sha256=target_artifact_sha256)
    if initial_report.get('status') == 'UNKNOWN':
        return {'status': 'UNKNOWN', 'source_method_sha256': method.record_sha256, 'initial_report': initial_report, 'candidate': None, 'unresolved': initial_report.get('unresolved', []), 'promotion_required': True, 'action_authorization': 'NONE'}
    critique = critique_method(method, cases, challenges, target_artifact_sha256=target_artifact_sha256)
    if critique.get('status') != 'REVISION_AVAILABLE':
        return {'status': critique.get('status', 'UNKNOWN'), 'source_method_sha256': method.record_sha256, 'initial_report': initial_report, 'critique': critique, 'candidate': None, 'unresolved': critique.get('unresolved', []), 'promotion_required': True, 'action_authorization': 'NONE'}
    candidate = revise_method(method, critique, cases)
    candidate_report = evaluate_method(candidate, cases, challenges, target_artifact_sha256=target_artifact_sha256)
    mutation_audit = audit_method_mutations(candidate, cases, challenges, target_artifact_sha256=target_artifact_sha256)
    status = 'IMPROVED_METHOD_CANDIDATE' if candidate_report.get('status') == 'METHOD_READY_FOR_VALIDATION' and mutation_audit.get('status') == 'MUTATION_SENSITIVE' else 'REVISED_METHOD_STILL_HAS_GAPS'
    result = {'status': status, 'source_method_sha256': method.record_sha256, 'initial_report': initial_report, 'critique': critique, 'candidate': asdict(candidate), 'candidate_sha256': candidate.record_sha256, 'candidate_report': candidate_report, 'method_mutation_audit': mutation_audit, 'promotion_required': True, 'automatic_promotion': False, 'action_authorization': 'NONE', 'runtime_rule_installed': False}
    result['result_sha256'] = _digest(result)
    return result

def _mutated_method(method, probes, operation):
    identity = _digest({'parent': method.record_sha256, 'operation': operation, 'probes': [asdict(x) for x in probes]})
    candidate = replace(method, method_id='mut-' + identity, probes=tuple(probes), status='MODEL_CANDIDATE', candidate_sha256=None, evidence=None, record_sha256='')
    return _seal(candidate)

def _method_mutants(method):
    mutants = []
    for probe in method.probes:
        mutants.append(('DROP_PROBE:' + probe.probe_id, _mutated_method(method, [x for x in method.probes if x.probe_id != probe.probe_id], 'DROP_PROBE:' + probe.probe_id)))
        if probe.relation == 'UNKNOWN_PRESERVATION':
            weakened = replace(probe, relation='EXACT', expected_outcomes=('PASS',))
            mutants.append(('WEAKEN_UNKNOWN:' + probe.probe_id, _mutated_method(method, [weakened if x.probe_id == probe.probe_id else x for x in method.probes], 'WEAKEN_UNKNOWN:' + probe.probe_id)))
        if probe.relation in ('ORDER_INVARIANCE', 'REPLAY_IDEMPOTENCE'):
            broken = replace(probe, case_ids=probe.case_ids[:1], expected_outcomes=probe.expected_outcomes[:1])
            mutants.append(('BREAK_PAIR:' + probe.probe_id, _mutated_method(method, [broken if x.probe_id == probe.probe_id else x for x in method.probes], 'BREAK_PAIR:' + probe.probe_id)))
    return mutants

def audit_method_mutations(method, cases, challenges, *, target_artifact_sha256):
    baseline = evaluate_method(method, cases, challenges, target_artifact_sha256=target_artifact_sha256)
    if baseline.get('status') == 'UNKNOWN':
        return {'status': 'UNKNOWN', 'method_sha256': method.record_sha256, 'target_artifact_sha256': target_artifact_sha256, 'unresolved': baseline['unresolved']}
    structurally_rejected, behaviorally_detected, survivors = ([], [], [])
    mutants = _method_mutants(method)
    for mutation_id, mutant in mutants:
        if not _valid_method(mutant, cases):
            structurally_rejected.append(mutation_id)
            continue
        result = evaluate_method(mutant, cases, challenges, target_artifact_sha256=target_artifact_sha256)
        degraded = result.get('status') == 'UNKNOWN' or len(result.get('fault_mutant_survivors', ())) > len(baseline['fault_mutant_survivors']) or len(result.get('benign_controls_flagged', ())) > len(baseline['benign_controls_flagged']) or (set(result.get('baseline_failed_probe_ids', ())) != set(baseline['baseline_failed_probe_ids'])) or (not set(baseline.get('covered_case_ids', ())).issubset(result.get('covered_case_ids', ()))) or bool(result.get('uncovered_synthesis_case_ids')) or result.get('fault_mutants_killed', 0) < baseline.get('fault_mutants_killed', 0)
        if degraded:
            behaviorally_detected.append(mutation_id)
        else:
            survivors.append(mutation_id)
    total = len(mutants)
    caught = len(structurally_rejected) + len(behaviorally_detected)
    score = caught / total if total else None
    report = {'status': 'MUTATION_SENSITIVE' if total and (not survivors) else ('NO_METHOD_MUTANTS_GENERATED' if not total else 'METHOD_MUTATIONS_SURVIVED'), 'method_id': method.method_id, 'method_sha256': method.record_sha256, 'target_artifact_sha256': target_artifact_sha256, 'target_binding': 'CALLER_DECLARED_ONLY', 'method_mutants_total': total, 'structurally_rejected_mutants': structurally_rejected, 'behaviorally_detected_mutants': behaviorally_detected, 'surviving_mutants': survivors, 'method_mutation_score': score}
    report['audit_sha256'] = _digest(report)
    return report

def promote_method(candidate, evaluation_report, mutation_audit, evidence, *, cases):
    if type(candidate) is not EvaluationMethod or (candidate.status != 'MODEL_CANDIDATE') or (not _valid_method(candidate, cases)) or (type(evaluation_report) is not dict) or (type(mutation_audit) is not dict) or (type(evidence) is not dict):
        raise ValueError('INVALID_METHOD_PROMOTION_INPUT')
    report_copy = dict(evaluation_report)
    report_sha = report_copy.pop('report_sha256', None)
    audit_copy = dict(mutation_audit)
    audit_sha = audit_copy.pop('audit_sha256', None)
    if report_sha != _digest(report_copy) or (audit_sha != _digest(audit_copy)):
        raise ValueError('UNSEALED_EVALUATION_REPORT')
    if evaluation_report.get('method_sha256') != candidate.record_sha256 or (evaluation_report.get('status') != 'METHOD_READY_FOR_VALIDATION') or (evaluation_report.get('fault_detection_rate') != 1.0) or (evaluation_report.get('false_alarm_rate') != 0.0) or evaluation_report.get('fault_mutant_survivors') or evaluation_report.get('benign_controls_flagged') or evaluation_report.get('uncovered_synthesis_case_ids') or (mutation_audit.get('method_sha256') != candidate.record_sha256) or (mutation_audit.get('target_artifact_sha256') != evaluation_report.get('target_artifact_sha256')) or (mutation_audit.get('status') != 'MUTATION_SENSITIVE') or (mutation_audit.get('method_mutation_score') != 1.0) or (not mutation_audit.get('method_mutants_total')):
        raise ValueError('METHOD_HAS_UNRESOLVED_EVALUATION_GAPS')
    e = dict(evidence)
    for key in ('validation_case_ids', 'holdout_case_ids'):
        if type(e.get(key)) is list:
            e[key] = tuple(e[key])
    if e.get('candidate_sha256') != candidate.record_sha256 or (not _id(e.get('validator_ref'))) or (e.get('validator_ref') == candidate.creator_ref) or (not _id(e.get('evidence_ref'))) or (not _hash(e.get('validation_report_sha256'))) or (not _hash(e.get('target_artifact_sha256'))) or (e.get('target_artifact_sha256') != evaluation_report.get('target_artifact_sha256')) or (not _hash(e.get('validation_dataset_sha256'))) or (e.get('validation_dataset_sha256') == candidate.synthesis_dataset_sha256) or (type(e.get('validation_case_ids')) is not tuple) or (not e['validation_case_ids']) or any((not _id(x) for x in e['validation_case_ids'])) or (len(set(e['validation_case_ids'])) != len(e['validation_case_ids'])) or set(e['validation_case_ids']).intersection(candidate.synthesis_case_ids) or (type(e.get('holdout_case_ids')) is not tuple) or (not e['holdout_case_ids']) or (len(set(e['holdout_case_ids'])) != len(e['holdout_case_ids'])) or (not set(e['holdout_case_ids']).issubset(e['validation_case_ids'])) or (e.get('outcome') != 'PASS') or (e.get('fault_detection_rate') != 1.0) or (e.get('false_alarm_rate') != 0.0) or (e.get('method_mutation_score') != 1.0):
        raise ValueError('INDEPENDENT_VALIDATION_EVIDENCE_REQUIRED')
    promoted = replace(candidate, status='PROMOTED_ATTESTED', candidate_sha256=candidate.record_sha256, evidence=e, record_sha256='')
    promoted = _seal(promoted)
    if not _valid_method(promoted, cases):
        raise ValueError('PROMOTED_METHOD_RECORD_INVALID')
    return promoted

def compose_methods(methods, *, creator_ref):
    if type(methods) is not tuple or (not 2 <= len(methods) <= MAX_METHOD_PARENTS) or (not _id(creator_ref)):
        raise ValueError('INVALID_METHOD_COMPOSITION')
    if any((not _valid_promoted_record(x) for x in methods)):
        raise ValueError('ONLY_PROMOTED_METHODS_ARE_REUSABLE')
    if len({x.method_id for x in methods}) != len(methods):
        raise ValueError('DUPLICATE_METHOD_PARENT')
    parent_ids = {x.method_id for x in methods}
    if any((parent_id in parent_ids for method in methods for parent_id, _, _ in method.parent_refs)):
        raise ValueError('ANCESTOR_DESCENDANT_COMPOSITION')
    if len({(x.contract_id, x.contract_sha256, x.synthesis_dataset_sha256) for x in methods}) != 1:
        raise ValueError('INCOMPATIBLE_METHOD_CONTRACT_OR_DATASET')
    seen_cases, seen_validation_cases = (set(), set())
    seen_validation_datasets, seen_validators, seen_targets = (set(), set(), set())
    for method in methods:
        overlap = seen_cases.intersection(method.synthesis_case_ids)
        if overlap:
            raise ValueError('PARENT_SYNTHESIS_CASE_REUSE')
        seen_cases.update(method.synthesis_case_ids)
        e = method.evidence
        if e['validation_dataset_sha256'] in seen_validation_datasets or seen_validation_cases.intersection(e['validation_case_ids']) or e['validator_ref'] in seen_validators:
            raise ValueError('PARENT_VALIDATION_EVIDENCE_REUSE')
        seen_targets.add(e['target_artifact_sha256'])
        seen_validation_datasets.add(e['validation_dataset_sha256'])
        seen_validation_cases.update(e['validation_case_ids'])
        seen_validators.add(e['validator_ref'])
    if len(seen_targets) != 1:
        raise ValueError('INCOMPATIBLE_VALIDATED_TARGETS')
    case_ids = tuple(sorted(seen_cases))
    if len(case_ids) > MAX_CASES:
        raise ValueError('CASE_BUDGET_EXCEEDED')
    probes = {}
    for method in methods:
        for probe in method.probes:
            prior = probes.get(probe.probe_id)
            if prior is not None and prior != probe:
                raise ValueError('PROBE_ID_COLLISION')
            probes[probe.probe_id] = probe
    if len(probes) > MAX_PROBES:
        raise ValueError('PROBE_BUDGET_EXCEEDED')
    parents = tuple(sorted(((x.method_id, x.generation, x.record_sha256) for x in methods), key=lambda x: x[0]))
    generation = max((x.generation for x in methods)) + 1
    ordered_probes = tuple(sorted(probes.values(), key=lambda x: x.probe_id))
    identity = _digest({'parents': [list(x) for x in parents], 'probes': [asdict(x) for x in ordered_probes]})
    candidate = EvaluationMethod('eval-' + identity, generation, parents, methods[0].contract_id, methods[0].contract_sha256, methods[0].synthesis_dataset_sha256, case_ids, creator_ref, ordered_probes, 'MODEL_CANDIDATE', None, None, '')
    return _seal(candidate)
