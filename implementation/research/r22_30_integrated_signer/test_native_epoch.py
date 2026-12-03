"""Run only against disposable swtpm fixtures on Ubuntu CI."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import multiprocessing
import os
from pathlib import Path
import secrets
import sys
import time
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

import native_epoch as n
from native_epoch import canonical, epoch, legacy, need, sha, v5
from ario_r2230.tpm import TpmLab
from ario_r2230.common import LabError, read_json


def rejects(reason, call):
    try:
        call()
    except (epoch.Rejected, LabError) as exc:
        assert str(exc) == reason, (reason,str(exc))
    else:
        raise AssertionError("expected " + reason)


class Lab:
    def __init__(self, base, journal, custodian, factors, old):
        self.base, self.journal, self.custodian, self.factors, self.old = base,journal,custodian,factors,old

    def proposal(self, rotate=False, veto=False, successor=None, *, planner_inputs=None):
        floor = self.journal.read()[0]["floor"]
        now = int(time.time())
        shared = dict(scope="TEST_ONLY",authority="NONE",nonce=secrets.token_hex(32),issued_at=now,expires_at=now+900,
                      floor_sha256=sha(canonical(floor)))
        if rotate:
            st = dict(shared,profile=epoch.PROFILE,epoch=floor["epoch"],next_epoch=floor["epoch"]+1,generation=floor["generation"],
                      head=floor["head"],old_spki=floor["signer_spki"],new_spki=successor or self.journal.registry[1]["spki"],
                      policy_sha256=floor["policy_sha256"],prior_transition=floor["prior_transition"])
        else:
            profile, digest = v5.OP, sha(b"disposable operation")
            if planner_inputs is not None:
                from planner_handoff import planner_payload
                profile, digest = v5.PLANNER_OP, sha(planner_payload(*planner_inputs))
            st = dict(shared, profile=profile,identity=self.journal.identity,operation_epoch=1,signer_epoch=floor["epoch"],
                      generation=floor["generation"]+1,previous=floor["head"],payload_sha256=digest)
        return self.proofs_for(st, rotate=rotate, veto=veto)

    def proofs_for(self, st, *, rotate=False, veto=False, ario_vote=None):
        proofs=[]
        for role in sorted(epoch.ROLES):
            if role == "ARIO_GOVERNANCE" and ario_vote is not None:
                proofs.append(ario_vote)
                continue
            decision = "APPROVE" if role.endswith("_GOVERNANCE") else "PRESENT"
            if veto and role=="ARIO_GOVERNANCE":
                decision="VETO"
            msg = epoch.message("authorization",role,decision,st) if rotate else v5.proof_message(role,decision,st)
            if role in self.factors:
                signature=self.factors[role].sign(msg)
            else:
                uid = "founder" if role=="SEPEHR_GOVERNANCE" else "ario"
                path=self.base/uid/"epoch-vote"
                legacy.owned_write(path,msg,uid)
                signature=legacy.successful(legacy.as_role(uid,["openssl","pkeyutl","-sign","-rawin","-inkey",
                                                             self.base/uid/"key.pem","-in",path]))
            proofs.append(dict(role=role,decision=decision,signature=signature.hex()))
        return {"transition" if rotate else "statement":st,"proofs":proofs}

    def submit(self, proposal, stop=None, planner_inputs=None):
        return self.journal.submit(proposal,self.custodian,stop,planner_inputs=planner_inputs)

    def trace(self):
        return (self.base/"native-counts").read_text().splitlines()


@contextmanager
def lab(bridge, *, runtime_public=None, runtime_pins=None):
    with legacy.fixture(bridge) as (base,pins):
        trace=base/"native-counts"
        trace.touch()
        original=TpmLab.sign_with_session
        def counted(device,*args):
            def log(event):
                with trace.open("a") as f:
                    f.write(event+"\n")
                    f.flush()
                    os.fsync(f.fileno())
            log("entry")
            result=original(device,*args)
            log("return")
            return result
        op=legacy.operation(pins,b"retained legacy receipt")
        b=legacy.bundle_for(base,op)
        token=legacy.result(legacy.worker(base,"policy",b))
        before=(base/"signer"/"state").read_bytes()
        policy=(base/"policy"/"state").read_bytes()
        altered = dict(token,signature=("00" if token["signature"][:2]!="00" else "ff")+token["signature"][2:])
        invalid=legacy.worker(base,"signer",dict(operation=op,token=altered),"after-reserve")
        legacy.denied(invalid,"authority signature before reservation","policy authority signature")
        assert before==(base/"signer"/"state").read_bytes() and policy==(base/"policy"/"state").read_bytes()
        assert legacy.role_tpm(base,"signer").read_counter()==1
        old=legacy.result(legacy.worker(base,"signer",dict(operation=op,token=token)))["receipt"]
        rejects("receipt signature encoding",lambda:legacy.check_receipt(base,dict(old,signature=" "+old["signature"]),op,base))
        rejects("receipt signature encoding",lambda:legacy.check_receipt(base,dict(old,signature=old["signature"].upper()),op,base))
        factors={r:ed25519.Ed25519PrivateKey.generate() for r in epoch.ROLES if not r.endswith("_GOVERNANCE")}
        roles={r:k.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex() for r,k in factors.items()}
        for role,uid in (("SEPEHR_GOVERNANCE","founder"),("ARIO_GOVERNANCE","ario")):
            key=serialization.load_pem_public_key((base/"public"/(uid+".pem")).read_bytes())
            roles[role]=key.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()
        custodian=ec.generate_private_key(ec.SECP256R1())
        if runtime_public is not None:
            roles["ARIO_GOVERNANCE"] = runtime_public
        n.enroll(base,roles,v5.spki(custodian),b["proofs"],decision_pins=runtime_pins)
        journal=n.open_enrollment(base)
        TpmLab.sign_with_session=counted
        try:
            yield Lab(base,journal,custodian,factors,old)
        finally:
            TpmLab.sign_with_session=original


def kill_at(case, proposal, point, planner_inputs=None):
    child=multiprocessing.get_context("fork").Process(target=case.submit,args=(proposal,point,planner_inputs))
    child.start()
    child.join(75)
    if child.is_alive():
        child.kill()
        child.join()
    assert child.exitcode==91,(point,child.exitcode)


def sequence(bridge):
    with lab(bridge) as case:
        from test_planner_handoff import planner_fixture
        inputs = planner_fixture()
        before_floor = case.journal.read()[0]["floor"]
        op = case.proposal(planner_inputs=inputs)
        rejects("PLANNER_INPUTS_REQUIRED", lambda: case.submit(op))
        rejects("PAYLOAD_BINDING", lambda: case.submit(op, planner_inputs=(inputs[0] + b" ", inputs[1])))
        rejects("OP_CONSENT", lambda: case.submit(case.proposal(planner_inputs=inputs, veto=True), planner_inputs=inputs))
        assert case.journal.read()[0]["floor"] == before_floor and not case.trace()
        kill_at(case,op,"after-w1",inputs)
        rival=case.proposal()
        rejects("PENDING_EXACT_INTENT",lambda:case.submit(rival))
        assert not case.trace()
        receipt=case.submit(op,planner_inputs=inputs)
        case.journal.verify_commit(json.loads(receipt), op, before_floor)
        prior=case.old
        assert case.journal.legacy_response(prior["operation"])==canonical(prior)
        old_epoch=case.proposal(planner_inputs=inputs)
        rotation=case.proposal(rotate=True)
        rejects("VETO_OR_MISSING_CONSENT",lambda:case.submit(case.proposal(rotate=True,veto=True)))
        missing=dict(rotation,proofs=rotation["proofs"][:-1])
        rejects("PROOF_COUNT",lambda:case.submit(missing))
        competitors=[rotation,case.proposal(rotate=True)]
        def attempt(p):
            try:
                return case.submit(p)
            except epoch.Rejected as exc:
                assert str(exc) in ("EPOCH_OR_GENERATION","STALE_OR_FORKED_FLOOR")
                return None
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses=list(pool.map(attempt,competitors))
        assert sum(x is not None for x in responses)==1
        winner=next(i for i,x in enumerate(responses) if x is not None)
        assert case.submit(competitors[winner])==responses[winner]
        rejects("OP_EPOCH",lambda:case.submit(old_epoch,planner_inputs=inputs))
        assert case.trace()==["entry","return"]*3
        third=v5.spki(ec.generate_private_key(ec.SECP256R1()))
        third_rotation=case.proposal(rotate=True,successor=third)
        rejects("BOUNDED_KEY_REGISTRY",lambda:case.submit(third_rotation))
        assert case.trace()==["entry","return"]*3
        second_floor = case.journal.read()[0]["floor"]
        inputs2 = planner_fixture()
        new=case.proposal(planner_inputs=inputs2)
        kill_at(case,new,"after-commit",inputs2)
        final=case.submit(new,planner_inputs=inputs2)
        assert case.submit(op,planner_inputs=inputs)==receipt and case.journal.legacy_response(prior["operation"])==canonical(prior)
        assert case.trace()==["entry","return"]*4
        state,_,records=case.journal.read()
        assert state["floor"]["generation"]==3 and state["floor"]["epoch"]==2 and state["nv"]==6
        assert len(state["roots"])==4 and state["floor"]["head"]==sha(final)
        for number,data in ((1,receipt),(2,final)):
            doc=json.loads(data)
            sig=doc.pop("signature")
            n.native_verify(case.journal.registry[number-1]["spki"],sig,canonical(doc))
        bound=case.journal.registry[0]["binding"]
        wrong=case.journal.registry[1]
        rejects("KEY_BINDING",lambda:n.check_key_binding(bound,wrong["binding"]["tpm_name"],case.journal.registry[0]["spki"]))
        rejects("KEY_BINDING",lambda:n.check_key_binding(bound,bound["tpm_name"],wrong["spki"]))
        quorum=[r["body"]["event"]["data"] for r in records if r["body"]["event"]["type"]=="QUORUM"]
        rejects("WITNESS_VERIFY_REJECTED",lambda:case.journal.verify_quorum(state["roots"],new["statement"]["nonce"],quorum[-2]))
        assert case.trace()==["entry","return"]*4
        # Only deterministic test source and synthetic transport are published.
        samples = [dict(report=i[0].decode(), ledger=i[1].decode(), proposal=p, receipt=json.loads(r), floor=f)
                   for i,p,r,f in ((inputs,op,receipt,before_floor), (inputs2,new,final,second_floor))]
        return dict(planner_samples=samples,
                    planner_transport="SYNTHETIC_CHOICE_REAL_WORKFLOW", legacy=prior, registry=case.journal.registry, journal=records, role_pins=case.journal.pins,
                    custodian=case.journal.custodian_spki, witness_pins=read_json(case.journal.witnesses),
                    bridge_sha256=case.journal.bridge_pin, witness_pins_sha256=case.journal.witness_pin,
                    scope_pin=case.journal.scope_pin, journal_anchor=case.journal.anchor, legacy_genesis=read_json(case.base/"public"/"pins.json")["genesis"],
                    legacy_proofs=case.journal.old_proofs, native_epoch_sign_entries=case.trace().count("entry"),
                    native_epoch_sign_returns=case.trace().count("return"),
                    witness_roots=state["roots"],operation_generation=state["floor"]["generation"],
                    signer_epoch=state["floor"]["epoch"],operation_epoch=new["statement"]["operation_epoch"],
                    clear_epoch=0,nv=state["nv"],head=sha(final),rotation_limit=1)


def decision_custody(bridge):
    from test_decision_ballot import runtime_fixture, model_transport
    import decision_ballot as decision
    with runtime_fixture() as (root, pins, runtime), lab(
            bridge, runtime_public=runtime.public, runtime_pins=pins) as case:
        journal = case.journal
        floor = journal.read()[0]["floor"]
        with patch.object(decision.planner, "_open_local_ollama", side_effect=model_transport):
            st, vote, inputs = runtime.decide("Review the planner", root, journal.identity, floor)
        bundle = case.proofs_for(st, ario_vote=vote)
        rejects("DECISION_ENROLLMENT_PROFILE", lambda: case.submit(case.proposal()))
        rejects("DECISION_INPUTS_REQUIRED", lambda: case.submit(bundle))
        rejects("PAYLOAD_BINDING", lambda: case.submit(bundle, planner_inputs=(*inputs[:2], inputs[2]+b" ")))
        rejects("DECISION_REQUEST_BINDING", lambda: case.submit(
            dict(bundle, statement=dict(st, floor_sha256="aa"*32)), planner_inputs=inputs))
        wrong_role = next(p for p in bundle["proofs"] if p["role"] == "SEPEHR_GOVERNANCE")
        replaced = [dict(p, signature=wrong_role["signature"]) if p["role"] == decision.ROLE else p
                    for p in bundle["proofs"]]
        rejects("OP_PROOF", lambda: case.submit(dict(bundle, proofs=replaced), planner_inputs=inputs))
        assert not case.trace() and journal.read()[0]["floor"] == floor
        receipt = case.submit(bundle, planner_inputs=inputs)
        journal.verify_commit(json.loads(receipt), bundle, floor)
        assert n.open_enrollment(case.base).submit(bundle, case.custodian, planner_inputs=inputs) == receipt
        assert case.trace() == ["entry", "return"]
        return dict(profile=st["profile"], custody="HOST_CONTROLLED_TEST_ONLY", role_public=runtime.public,
                    environment=pins, statement=st, ballot=vote, receipt=json.loads(receipt),
                    floor=floor, role_pins=journal.pins, authorization=bundle,
                    report_hex=inputs[0].hex(), ledger_hex=inputs[1].hex(),
                    decision_response_hex=inputs[2].hex(),
                    sign_entries=1, retry="IDENTICAL", independence="NOT_ESTABLISHED")


def crash_matrix(bridge):
    rows=[]
    for point in ("before-intent","after-intent","after-quorum","before-issue","after-issue","before-sign",
                  "after-sign","before-nv","after-nv","before-commit","after-commit"):
        with lab(bridge) as case:
            proposal=case.proposal()
            kill_at(case,proposal,point)
            calls=case.trace()
            if point in ("before-issue","after-issue","before-sign","after-sign","before-nv","after-nv"):
                rejects("HOLD_UNKNOWN_EFFECT",lambda:case.submit(proposal))
                assert calls==case.trace()
                result="HOLD"
            else:
                case.submit(proposal)
                assert case.trace()==["entry","return"]
                result="RECOVERED"
            rows.append(dict(point=point,retry=result,observed_entries_at_exit=calls.count("entry"),
                             observed_returns_at_exit=calls.count("return"),entries_after_retry=case.trace().count("entry")))
    return rows


def expiry_recovery(bridge):
    for rotate in (False, True):
        with lab(bridge) as case:
            proposal=case.proposal(rotate=rotate)
            deadline=proposal["transition" if rotate else "statement"]["expires_at"]
            kill_at(case,proposal,"before-commit")
            calls=case.trace()
            assert calls==["entry","return"]*(2 if rotate else 1)
            with patch.object(n.time,"time",return_value=deadline+1):
                result=case.submit(proposal)
                assert case.submit(proposal)==result
                assert case.trace()==calls
            state,_,_=case.journal.read()
            assert state["flow"] is None
            assert state["floor"]["epoch"]==(2 if rotate else 1)
            assert state["nv"]==(4 if rotate else 3)
        with lab(bridge) as case:
            proposal=case.proposal(rotate=rotate)
            deadline=proposal["transition" if rotate else "statement"]["expires_at"]
            kill_at(case,proposal,"after-quorum")
            with patch.object(n.time,"time",return_value=deadline+1):
                rejects("FRESHNESS" if rotate else "OP_FRESHNESS",lambda:case.submit(proposal))
            assert not case.trace()
    return "4/4 expiry recovery checks (operation and rotation)"


if __name__=="__main__":
    bridge=Path(sys.argv[1]).resolve(strict=True)
    dest=Path(sys.argv[2])
    evidence=sequence(bridge)
    evidence["disposable_decision"]=decision_custody(bridge)
    evidence["crashes"]=crash_matrix(bridge)
    evidence["expiry_recovery"]=expiry_recovery(bridge)
    with dest.open("xb") as out:
        out.write(canonical(evidence))
    print("NATIVE_EPOCH_PASS", sha(dest.read_bytes()), "rotation scope: 4 native Sign returns, 4 witness roots; separate decision scope: 1 Sign return; 11 fault points")
