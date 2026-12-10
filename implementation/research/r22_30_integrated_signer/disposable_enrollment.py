"""Provision the existing TEST_ONLY native simulator with disposable role keys."""
from contextlib import contextmanager
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
import native_epoch as n
from native_epoch import epoch, legacy, v5


class EnrolledSession:
    def __init__(self, base, journal, custodian, factors, old):
        self.base = base
        self.journal = journal
        self.custodian = custodian
        self.factors = factors
        self.old = old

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



def enroll_session(base, legacy_bundle, receipt, runtime_public, runtime_pins):
    factors={r:ed25519.Ed25519PrivateKey.generate() for r in epoch.ROLES if not r.endswith("_GOVERNANCE")}
    roles={r:k.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex() for r,k in factors.items()}
    for role,uid in (("SEPEHR_GOVERNANCE","founder"),("ARIO_GOVERNANCE","ario")):
        key=serialization.load_pem_public_key((base/"public"/(uid+".pem")).read_bytes())
        roles[role]=key.public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()
    custodian=ec.generate_private_key(ec.SECP256R1())
    if runtime_public is not None:
        roles["ARIO_GOVERNANCE"] = runtime_public
    n.enroll(base,roles,v5.spki(custodian),legacy_bundle["proofs"],decision_pins=runtime_pins)
    journal=n.open_enrollment(base)
    return EnrolledSession(base, journal, custodian, factors, receipt)


@contextmanager
def disposable_session(bridge, runtime_public, runtime_pins):
    with legacy.fixture(bridge) as (base, pins):
        operation = legacy.operation(pins, b"retained legacy receipt")
        bundle = legacy.bundle_for(base, operation)
        token = legacy.result(legacy.worker(base, "policy", bundle))
        receipt = legacy.result(legacy.worker(base, "signer", dict(operation=operation, token=token)))["receipt"]
        yield enroll_session(base, bundle, receipt, runtime_public, runtime_pins)
