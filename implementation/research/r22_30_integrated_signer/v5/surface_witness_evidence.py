"""Read-only evidence bridge for the completed Surface TEST_ONLY epoch trial.
No key operations, witness writes, trust activation, or retrospective attestation.
The caller must independently pin report/retirement bytes and witness policy/history.
"""
import json
from pathlib import Path
import epoch_transition as et
from upstream_bridge_contract import typed_root, verify_existing_bridge

def prepare(report, retirement, *, report_sha256, retirement_sha256, public_verifier):
    report, retirement = Path(report), Path(retirement)
    for pin in (report_sha256, retirement_sha256): et.hexbytes(pin, 32)
    raw = report.read_bytes()
    retired_raw = retirement.read_bytes()
    et.need(len(raw) <= 4*1024*1024 and len(retired_raw) <= 65536, 'SIZE')
    et.need(et.sha(raw) == report_sha256 and et.sha(retired_raw) == retirement_sha256, 'EVIDENCE_PIN')
    result = public_verifier(report)
    et.need(result['status']=='PUBLIC_TRANSCRIPT_VERIFIED_TEST_ONLY' and result['report_sha256'] == report_sha256, 'VERIFIER_PIN')
    d, r = json.loads(raw), json.loads(retired_raw)
    et.need(set(r) == {'scope','status','report_sha256','keys','additional_sign_calls'}, 'RETIREMENT_SCHEMA')
    et.need(r['scope']=='TEST_ONLY' and r['status']=='BOTH_LAB_KEYS_DELETED_AND_NOT_FOUND' and r['report_sha256']==report_sha256 and type(r['additional_sign_calls']) is int and r['additional_sign_calls']==0, 'RETIREMENT')
    et.need(d['scope']=='TEST_ONLY' and d['authority']=='NONE' and d['hardware_attestation']=='NOT_ESTABLISHED' and d['witness']=='NOT_EXECUTED', 'SOURCE_LIMITS')
    et.need(len(d['registry'])==2 and [k['name'] for k in r['keys']]==[k['name'] for k in d['registry']], 'RETIREMENT_NAMES')
    for key, entry in zip(r['keys'], d['registry']):
        et.need(key['spki_sha256']==entry['spki_sha256'] and key['delete_status']=='0x00000000' and key['post_delete_open_status']=='0x80090016', 'RETIREMENT_KEY')
    manifest = dict(profile='ARIO-SURFACE-EPOCH-WITNESS-EVIDENCE-TEST-v1', scope='TEST_ONLY',
        authority='NONE', report_sha256=report_sha256, retirement_sha256=retirement_sha256,
        journal_head=d['journal_head'], provider=d['provider'], key_spki_sha256=[k['spki_sha256'] for k in d['registry']],
        hardware_attestation='NOT_ESTABLISHED', independent_custody='NOT_ESTABLISHED',
        nv='NOT_AVAILABLE', original_witness='NOT_EXECUTED')
    scope_pin = et.sha(et.canonical(manifest))
    roots, kinds = [], []
    for line in bytes.fromhex(d['journal_hex']).splitlines():
        event = json.loads(line)['body']['event']
        if event['type']!='INTENT': continue
        data = event['data']
        kind = 'RECEIPT_SIGNER_ROTATION' if 'transition' in data else 'OPERATION'
        roots.append(typed_root(kind, data['transition'] if 'transition' in data else data['statement'], scope_pin=scope_pin))
        kinds.append(kind)
    et.need(kinds==['OPERATION','RECEIPT_SIGNER_ROTATION','OPERATION'] and len(set(roots))==3, 'EVENT_SEQUENCE')
    return dict(manifest=manifest, scope_pin=scope_pin, event_kinds=kinds, proposed_roots=roots,
        status='WITNESS_REQUEST_PREPARED_TEST_ONLY', witness='NOT_EXECUTED',
        history_migration='EXPLICIT_POLICY_PIN_REQUIRED')

def verify_receipts(report, retirement, *, report_sha256, retirement_sha256, public_verifier,
                    binary, pins, binary_sha256, pins_sha256, prior_roots,
                    expected_scope_pin, nonce, proofs):
    """Reuse the existing bridge. The caller pins a NEW typed-event policy/scope;
    prior_roots are independently authenticated, not inferred from proofs.
    A verified receipt is not a hardware attestation or proof of independent administration.
    """
    request = prepare(report, retirement, report_sha256=report_sha256, retirement_sha256=retirement_sha256, public_verifier=public_verifier)
    et.need(request['scope_pin']==expected_scope_pin, 'SCOPE_PIN')
    et.need(type(prior_roots) is list, 'PRIOR_ROOTS')
    roots = prior_roots + request['proposed_roots']
    checked = verify_existing_bridge(binary, pins, roots, nonce, proofs,
        binary_sha256=binary_sha256, pins_sha256=pins_sha256)
    return dict(request=request, bridge=checked, witness='BRIDGE_CHAIN_VERIFIED_TEST_ONLY',
        hardware_attestation='NOT_ESTABLISHED', independent_custody='NOT_ESTABLISHED',
        authority='NONE')
