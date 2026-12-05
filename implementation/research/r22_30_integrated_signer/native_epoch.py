"""Bounded Ubuntu swtpm integration of the shared v5 journal. TEST_ONLY."""
import os
from pathlib import Path
import re
import sys
import time

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, ec, utils

import run_integrated as legacy
from ario_r2230.common import atomic_write, read_json
from ario_r2230.tpm import provision_signing_key

sys.path.insert(0, str(Path(__file__).resolve().parent / "v5"))
import epoch_transition as epoch
import unified_journal as v5
from epoch_transition import canonical, need, sha
from rotation_journal import durable_replace, sync_retained
from upstream_bridge_contract import check_key_binding, typed_root, verify_existing_bridge

OPERATION = "OPERATION"
ROTATION = v5.ROTATE
HANDLES = ("0x81000002", "0x81000003")


def public_der(pem):
    pub = serialization.load_pem_public_key(pem)
    return pub.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def native_scalars(signature):
    need(isinstance(signature, str) and re.fullmatch(r"(?:[0-9a-f]{2}){10,72}", signature), "NATIVE_ENCODING")
    data = bytes.fromhex(signature)
    need(data[:4] == bytes.fromhex("0018000b"), "TPMT_SIGNATURE")
    offset = 4
    scalars = []
    for _ in range(2):
        size = int.from_bytes(data[offset:offset+2], "big")
        offset += 2
        need(1 <= size <= 32 and offset + size <= len(data), "TPMT_SCALAR_LENGTH")
        value = int.from_bytes(data[offset:offset+size], "big")
        need(0 < value < epoch.N, "TPMT_SCALAR")
        scalars.append(value)
        offset += size
    need(offset == len(data), "TPMT_TRAILING")
    return scalars


def transition_proof(signature):
    r, s = native_scalars(signature)
    return (r.to_bytes(32, "big") + min(s, epoch.N-s).to_bytes(32, "big")).hex()


def native_verify(spki, signature, message):
    epoch.p256(spki).verify(utils.encode_dss_signature(*native_scalars(signature)), message, ec.ECDSA(hashes.SHA256()))


def epoch_key(base, handle):
    need(handle in HANDLES, "DEDICATED_HANDLE")
    device = legacy.role_tpm(base, "signer")
    device.key_handle = handle
    return device


def observe_key(device):
    pem = device.work / "observed.pem"
    device.tpm(["tpm2_readpublic", "-c", device.key_handle, "-f", "pem", "-o", str(pem)])
    return device.key_name().hex(), public_der(pem.read_bytes()).hex()


def rotation_auth(proposal):
    return dict(proposal, old_receipt_proof="", new_possession_proof="")


def milestone(point, selected):
    if point == selected:
        os._exit(91)


class NativeJournal(v5.Unified):
    """The only writer in a fresh scope migrated under the original signer lock."""

    def __init__(self, base, roles, custodian_public, registry, old_receipt, old_proofs, decision_pins=None):
        self.base = base
        self.registry = registry
        self.bridge = base / "public" / "bridge"
        self.witnesses = base / "public" / "witnesses.json"
        self.bridge_pin = sha(self.bridge.read_bytes())
        self.witness_pin = sha(self.witnesses.read_bytes())
        pins = read_json(base / "public" / "pins.json")
        old = epoch.parse(old_receipt)
        op = old["operation"]
        self.prefix = [sha(canonical(op))]
        self.old_proofs = old_proofs
        self.verify_quorum(self.prefix, sha(op["request_id"].encode()), old_proofs)
        spki = public_der((base / "public" / "signer.pem").read_bytes()).hex()
        check_key_binding(registry[0]["binding"], pins["identity"], spki)
        manifest = sha(canonical([sha(old_receipt)]))
        scope = dict(keys=registry, witnesses=self.witness_pin, bridge=self.bridge_pin,
                     history=manifest, legacy_roots=self.prefix, clear_epoch=0)
        self.decision_pins = None
        if decision_pins is not None:
            from decision_ballot import validate_pins
            validate_pins(decision_pins)
            self.decision_pins = canonical(decision_pins)
            scope["local_decision_lab"] = decision_pins
        self.scope_pin = sha(canonical(scope))
        genesis = dict(epoch=1, generation=1, head=sha(old_receipt), signer_spki=spki, policy_sha256=self.scope_pin,
                       prior_transition=v5.ZERO, role_registry_sha256=sha(canonical(roles)), retired_spki_sha256=[])

        def check_old(raw, generation, previous, seen):
            receipt = epoch.parse(raw)
            operation = receipt["operation"]
            legacy.validate_op(operation, pins)
            need(operation["generation"] == generation and operation["previous"] == previous and
                 operation["request_id"] not in seen, "LEGACY_FLOOR")
            legacy.check_receipt(base, receipt, operation, base / "signer")
            seen.add(operation["request_id"])
            return sha(raw)

        super().__init__(base / "signer" / "epochs.jsonl", genesis, roles, custodian_public,
                         identity=pins["identity"], legacy_receipts=[old_receipt], legacy_manifest_sha256=manifest,
                         legacy_genesis=pins["genesis"], native_legacy=check_old)
        self.authority = serialization.load_pem_public_key((base / "public" / "authority.pem").read_bytes())
        self.authority_name = pins["authority_name"]

    def legacy_response(self, operation):
        for raw in self.legacy:
            if canonical(epoch.parse(raw)["operation"]) == canonical(operation):
                return raw
        raise epoch.Rejected("UNKNOWN_LEGACY_OPERATION")

    def lock(self):
        return legacy.locked(self.base / "signer")

    def operate(self, *args, **kwargs):
        raise epoch.Rejected("NATIVE_ENTRYPOINT_REQUIRED")

    rotate = operate

    def verify_quorum(self, roots, nonce, proofs):
        return verify_existing_bridge(self.bridge, self.witnesses, roots, nonce, proofs,
                                      binary_sha256=self.bridge_pin, pins_sha256=self.witness_pin)

    def verify_commit(self, receipt, bundle, floor):
        body = v5.receipt_body(bundle, floor)
        need(set(receipt) == set(body) | {"signature"} and canonical(dict(body, signature=receipt["signature"])) ==
             canonical(receipt), "NATIVE_RECEIPT_BINDING")
        native_verify(floor["signer_spki"], receipt["signature"], canonical(body))

    def check_decision_profile(self, proposal):
        statement = proposal.get("statement")
        decision_profile = type(statement) is dict and statement.get("profile") == v5.DECISION_OP
        need(decision_profile == (self.decision_pins is not None), "DECISION_ENROLLMENT_PROFILE")

    def statements(self, proposal, floor, now):
        self.check_decision_profile(proposal)
        if "statement" in proposal:
            statement = v5.validate_operation(proposal, floor, self.pins, self.identity, now)
            return OPERATION, statement, [(floor["epoch"], canonical(v5.receipt_body(proposal, floor)))]
        need(set(proposal) == {"transition", "proofs"}, "ROTATION_SCHEMA")
        t = epoch.authorized_transition(canonical(rotation_auth(proposal)), floor, self.pins, now)["transition"]
        need(t["next_epoch"] <= len(self.registry), "BOUNDED_KEY_REGISTRY")
        check_key_binding(self.registry[t["next_epoch"]-1]["binding"], self.registry[t["next_epoch"]-1]["binding"]["tpm_name"], t["new_spki"])
        return ROTATION, t, [(t["epoch"], epoch.message("retirement_binding", "OLD_RECEIPT_KEY", "BIND", t)),
                             (t["next_epoch"], epoch.message("possession", "NEW_RECEIPT_KEY", "BIND", t))]

    def _apply(self, state, event, now):
        typ, data = event["type"], event["data"]
        floor = state["floor"]
        roots = state.setdefault("roots", self.prefix.copy())
        nv = state.setdefault("nv", 2)
        flow = state.get("flow")
        if typ == "INTENT":
            need(flow is None, "PENDING_EXACT_INTENT")
            proposal = data["proposal"]
            kind, st, steps = self.statements(proposal, floor, now)
            need(st["nonce"] not in state["nonces"], "NONCE_REUSE")
            root = typed_root(kind, st, scope_pin=self.scope_pin)
            need(data["roots"] == roots + [root] and data["nonce"] == st["nonce"], "WITNESS_REQUEST")
            state["flow"] = dict(proposal=proposal, kind=kind, steps=steps, phase=typ, results=[], request=data, authorized_at=now)
            return
        need(flow is not None, "NO_TYPED_INTENT")
        phase = flow["phase"]
        if typ == "QUORUM":
            need(phase == "INTENT", "WITNESS_ORDER")
            self.verify_quorum(flow["request"]["roots"], flow["request"]["nonce"], data)
            state["proofs"] = data
        elif typ == v5.RESERVE:
            need(flow["kind"] == OPERATION and phase == "QUORUM" and data == flow["proposal"], "OP_RESERVE_ORDER")
            super()._apply(state, event, now)
        elif typ == "POLICY_REQUEST":
            expected = v5.RESERVE if flow["kind"] == OPERATION else ("EFFECT" if flow["results"] else "QUORUM")
            need(phase == expected and len(flow["results"]) < len(flow["steps"]), "ISSUE_ORDER")
            number, msg = flow["steps"][len(flow["results"])]
            need(data["counter"] == nv and data["binding"] == self.registry[number-1]["binding"] and
                 data["message"] == sha(msg) and len(epoch.hexbytes(data["policy"],32)) == 32 and
                 epoch.hexbytes(data["cp"],34)[:2] == b"\x00\x20", "POLICY_BINDING")
            flow["policy"] = data
        elif typ == "ISSUED":
            need(phase == "POLICY_REQUEST", "ISSUE_STATE")
            self.authority.verify(epoch.hexbytes(data,256), bytes.fromhex(flow["policy"]["policy"]),
                                  padding.PKCS1v15(), hashes.SHA256())
            flow["token"] = data
        elif typ == "SIGN_ENTER":
            need(phase == "ISSUED" and data == flow["policy"]["message"], "SIGN_ORDER")
        elif typ == "SIGN_RETURN":
            need(phase == "SIGN_ENTER", "SIGN_ORDER")
            number, msg = flow["steps"][len(flow["results"])]
            native_verify(self.registry[number-1]["spki"], data, msg)
            flow["returned"] = data
        elif typ == "EFFECT":
            need(phase == "SIGN_RETURN" and type(data) is int and data == nv+1, "NV_ADVANCE")
            state["nv"] = data
            flow["results"].append(flow.pop("returned"))
        elif typ in (v5.COMPLETE, ROTATION):
            need(phase == "EFFECT" and len(flow["results"]) == len(flow["steps"]), "NATIVE_EFFECT_REQUIRED")
            proposal = flow["proposal"]
            if typ == ROTATION:
                need(flow["kind"] == ROTATION and data == dict(proposal, old_receipt_proof=transition_proof(flow["results"][0]),
                     new_possession_proof=transition_proof(flow["results"][1])), "ROTATION_BINDING")
            else:
                need(flow["kind"] == OPERATION and data["signature"] == flow["results"][0], "OP_BINDING")
            # All native effects are already verified in the signed journal.
            # For a rotation, verify consent at its recorded intent time; do
            # not reauthorize an already executed effect at publication time.
            super()._apply(state, event, flow["authorized_at"] if typ == ROTATION else now)
            state["roots"] = flow["request"]["roots"]
            state.setdefault("responses", {})[sha(canonical(proposal))] = canonical(data)
            state["flow"] = None
            return
        else:
            raise epoch.Rejected("UNKNOWN_NATIVE_EVENT")
        flow["phase"] = typ

    def submit(self, proposal, custodian, stop=None, *, planner_inputs=None):
        proposal = epoch.parse(canonical(proposal))
        with self.lock():
            self.check_decision_profile(proposal)
            statement = proposal.get("statement")
            if self.decision_pins is not None:
                from decision_ballot import decision_payload
                payload = decision_payload(statement, epoch.parse(self.decision_pins),
                                           self.pins["ARIO_GOVERNANCE"], planner_inputs)
                need(statement.get("payload_sha256") == sha(payload), "PAYLOAD_BINDING")
            elif type(statement) is dict and statement.get("profile") == v5.PLANNER_OP:
                from planner_handoff import planner_payload
                need(type(planner_inputs) is tuple and len(planner_inputs) == 2, "PLANNER_INPUTS_REQUIRED")
                # The signed digest covers immutable report and ledger snapshots.
                payload = planner_payload(*planner_inputs)
                need(statement.get("payload_sha256") == sha(payload), "PAYLOAD_BINDING")
            else:
                need(planner_inputs is None, "PLANNER_PROFILE_REQUIRED")
            loaded = self._load()
            state = loaded[0]
            def append(typ, data):
                nonlocal loaded
                self._append(loaded, dict(type=typ, data=data), custodian, int(time.time()))
                # Reload through the signed-record verifier before the next external effect.
                loaded = self._load()
                return loaded[0]

            replay = state.get("responses", {}).get(sha(canonical(proposal)))
            if replay is not None:
                sync_retained(self.path)
                return replay
            flow = state.get("flow")
            if flow:
                need(canonical(flow["proposal"]) == canonical(proposal), "PENDING_EXACT_INTENT")
                need(flow["phase"] not in ("SIGN_ENTER","SIGN_RETURN","POLICY_REQUEST"), "HOLD_UNKNOWN_EFFECT")
            if flow and flow["phase"] == "EFFECT" and len(flow["results"]) == len(flow["steps"]):
                # Exact intent and every signature/counter effect were checked
                # by _load(). Only finalize the retained response; no new Sign.
                kind, steps = flow["kind"], flow["steps"]
            else:
                kind, st, steps = self.statements(proposal, state["floor"], int(time.time()))
            if not flow:
                milestone("before-intent",stop)
                root = typed_root(kind, st, scope_pin=self.scope_pin)
                state = append("INTENT",dict(proposal=proposal, roots=state.get("roots",self.prefix)+[root], nonce=st["nonce"]))
                milestone("after-intent",stop)
            if state["flow"]["phase"] == "INTENT":
                proofs = []
                req = state["flow"]["request"]
                for role in ("w1","w2","w3"):
                    args = [self.bridge,"reserve-next",self.base/role,self.witnesses,req["nonce"],canonical(req["roots"]).decode()]
                    outcome = legacy.as_role(role,args,data=canonical(state.get("proofs",self.old_proofs)))
                    proofs.append(legacy.strict_loads(legacy.successful(outcome).strip(), canonical=False))
                    milestone("after-"+role,stop)
                state = append("QUORUM",proofs)
                milestone("after-quorum",stop)
            if kind == OPERATION and state["flow"]["phase"] == "QUORUM":
                state = append(v5.RESERVE,proposal)
            for index, (number, msg) in enumerate(steps):
                flow = state["flow"]
                if index < len(flow["results"]):
                    continue
                entry = self.registry[number-1]
                tpm = epoch_key(self.base,entry["handle"])
                name, public = observe_key(tpm)
                check_key_binding(entry["binding"],name,public)
                need(tpm.read_counter() == state["nv"], "NATIVE_COUNTER")
                nv = state["nv"]
                message, cp, policy, sig, ctx, auth_name, ticket, session, output = [
                    tpm.work/("epoch-"+key) for key in ("msg","cp","policy","token","ctx","authority","ticket","session","signature")]
                message.write_bytes(msg)
                tpm.cp_hash(message,cp)
                tpm.trial_policy(nv,cp,policy,"epoch")
                req = dict(counter=nv,binding=entry["binding"],message=sha(msg),cp=cp.read_bytes().hex(),policy=policy.read_bytes().hex())
                if flow["phase"] != "ISSUED":
                    state = append("POLICY_REQUEST",req)
                    milestone("before-issue",stop)
                    policy_dir = self.base/"policy"
                    legacy.owned_write(policy_dir/"epoch-digest",policy.read_bytes(),"policy")
                    token = legacy.successful(legacy.as_role("policy",["openssl","dgst","-sha256","-sign",policy_dir/"authority.private.pem",policy_dir/"epoch-digest"]))
                    milestone("after-issue",stop)
                    state = append("ISSUED",token.hex())
                need(state["flow"]["policy"] == req,"EXACT_POLICY_REQUEST")
                sig.write_bytes(bytes.fromhex(state["flow"]["token"]))
                tpm.flush_all()
                tpm.tpm(["tpm2_loadexternal","-C","o","-G","rsa","-u",str(self.base/"public"/"authority.pem"),"-c",str(ctx),"-n",str(auth_name)])
                need(auth_name.read_bytes().hex() == self.authority_name,"AUTHORITY_NAME")
                tpm.tpm(["tpm2_verifysignature","-c",str(ctx),"-g","sha256","-m",str(policy),"-s",str(sig),"-t",str(ticket),"-f","rsassa"])
                tpm.flush_all()
                tpm.start_policy_session(counter=nv,cp_hash=cp,approved_policy=policy,authority_name=auth_name,ticket=ticket,session=session)
                try:
                    self.statements(proposal, state["floor"], int(time.time()))
                    append("SIGN_ENTER",sha(msg))
                    milestone("before-sign",stop)
                    tpm.sign_with_session(message,session,output)
                    milestone("after-sign",stop)
                    need(tpm.verify_with_tpm(message,output),"TPM_VERIFY")
                finally:
                    tpm.tpm(["tpm2_flushcontext",str(session)],check=False)
                append("SIGN_RETURN",output.read_bytes().hex())
                milestone("before-nv",stop)
                after = tpm.increment_counter()
                milestone("after-nv",stop)
                state = append("EFFECT",after)
            results = state["flow"]["results"]
            if kind == ROTATION:
                response = dict(proposal,old_receipt_proof=transition_proof(results[0]),new_possession_proof=transition_proof(results[1]))
                typ = ROTATION
            else:
                response = dict(v5.receipt_body(proposal,state["floor"]),signature=results[0])
                typ = v5.COMPLETE
            milestone("before-commit",stop)
            append(typ,response)
            milestone("after-commit",stop)
            return canonical(response)

def open_enrollment(base):
    anchor = read_json(base / "public" / "epoch-anchor.json")
    journal = NativeJournal(base, anchor["role_pins"], anchor["custodian"], anchor["registry"],
                            bytes.fromhex(anchor["legacy"]), anchor["proofs"], anchor.get("local_decision_lab"))
    need(journal.anchor == anchor["journal_anchor"] and journal.scope_pin == anchor["scope_pin"], "ENROLLMENT_PIN")
    return journal


def enroll(base, role_pins, custodian_public, proofs, *, decision_pins=None):
    """One bounded migration following one committed native operation in a fresh fixture."""
    with legacy.locked(base / "signer"), legacy.locked(base / "policy"):
        active = read_json(base / "signer" / "state")
        policy = read_json(base / "policy" / "state")
        need(active.get("phase") == "COMMITTED" and len(active["history"]) == 1, "LEGACY_PREFIX_REQUIRED")
        receipt = active["history"][0]
        need(policy.get("phase") == "ISSUED" and policy["operation"] == sha(canonical(receipt["operation"])),
             "LEGACY_POLICY_FLOOR")
        anchor_file = base / "public" / "epoch-anchor.json"
        path = base / "signer" / "epochs.jsonl"
        need(not path.exists() and not anchor_file.exists(), "ENROLLMENT_ALREADY_STARTED")
        first = epoch_key(base,HANDLES[0])
        need(first.read_counter() == 2,"LEGACY_NV")
        second = epoch_key(base,HANDLES[1])
        second.work = base / "tpm" / "second-key"
        second.work.mkdir(mode=0o700)
        provision_signing_key(second, base / "tpm" / "tpm-work" / "key-auth.policy")
        registry = []
        for device in (first, second):
            name, spki = observe_key(device)
            registry.append(dict(handle=device.key_handle, spki=spki,
                                 binding=dict(tpm_name=name, spki_sha256=sha(bytes.fromhex(spki)))))
        need(len({k["binding"]["tpm_name"] for k in registry}) == len({k["spki"] for k in registry}) == 2,
             "DISTINCT_EPOCH_KEYS")
        journal = NativeJournal(base, role_pins, custodian_public, registry, canonical(receipt), proofs, decision_pins)
        # Keep the original token and receipt history in the sealed state for audit.
        # The legacy workers already reject this phase. A partial handoff stays closed.
        for role, old in (("policy",policy),("signer",active)):
            legacy.owned_write(base/role/"state",dict(phase="EPOCH_HANDOFF", prior=old),role)
        durable_replace(path,b"")
        legacy.public_write(anchor_file,dict(role_pins=role_pins,custodian=custodian_public,registry=registry,
                                            legacy=canonical(receipt).hex(),proofs=proofs,journal_anchor=journal.anchor,scope_pin=journal.scope_pin,
                                            **({"local_decision_lab":decision_pins} if decision_pins is not None else {})))
        return journal
