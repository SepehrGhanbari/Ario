"""v0.68: audit inheritance without obligatory endorsement of a conclusion."""
from copy import deepcopy
from open_future_v67 import assess as replay_open
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_CRITICIZABLE_LEGACY_V1"
BRANCHES=("retain","revise","reject")
def text(x):return type(x) is str and 0<len(x.strip())<=400
def wrap(r):return {"record":r,"sha256":digest(r)}

def freeze(args,future,fp,other,op,parent,pin,principle,possibility,policy):
    p=parent["record"]
    require(pin==parent["sha256"]==digest(p) and replay_open(args,future,fp,other,op,p["contract"])==parent,"open future replay mismatch")
    require(possibility in p["contract"]["possibilities"] and policy in p["summaries"],"bad scope")
    require(type(principle) is dict and set(principle)=={"statement","source_ref","evidence_refs","kind"} and
            text(principle["statement"]) and text(principle["source_ref"]) and principle["kind"] in ("epistemic","ethical"),"bad historical principle")
    obs=args[10];manifest={x["source_ref"]:digest(x) for x in obs}
    refs=set(args[8]["record"]["used_refs"])|set(manifest)
    old=future["record"]["contract"];prior=other["record"]["contract"];c=p["contract"]
    refs|={old["source_ref"],prior["source_ref"],c["source_ref"]}|{x["source_ref"] for x in old["recipes"]}|{x["source_ref"] for x in prior["subjects"]}
    refs|={z["source_ref"] for g in c["regimes"].values() for rs in g.values() for z in rs.values()}
    require(principle["source_ref"] not in refs,"reused reference")
    er=principle["evidence_refs"]
    require(type(er) is list and bool(er) and all(text(x) and x in manifest for x in er) and len(set(er))==len(er),"invalid historical links")
    return wrap({"schema":SCHEMA,"parent_sha256":pin,"principle":deepcopy(principle),"evidence_manifest":manifest,
        "possibility":possibility,"policy":policy,"missing_world_arms":deepcopy(p["missing_world_arms"]),
        "unrepresented":deepcopy(p["unrepresented"]),"unmodeled":deepcopy(c["unmodeled"]),
        "parent_routes":deepcopy(p["summaries"][policy]["possibilities"][possibility]),
        "parent_permissions":deepcopy(p["summaries"][policy]["parent_permissions"]),
        "used_refs":sorted(refs|{principle["source_ref"]}),"action_authorized":False})

def evaluate(args,future,fp,other,op,parent,pin,plan,ph,branches):
    p=plan["record"]
    require(ph==plan["sha256"]==digest(p) and freeze(args,future,fp,other,op,parent,pin,p["principle"],p["possibility"],p["policy"])==plan,"plan replay mismatch")
    require(type(branches) is dict and set(branches)<=set(BRANCHES),"unknown branch")
    refs=set(p["used_refs"]);reports={}
    for name in BRANCHES:
        if name not in branches:
            reports[name]={"status":"MISSING_BRANCH"};continue
        b=branches[name]
        require(type(b) is dict and set(b)=={"historical","active","archive","access","authority","penalty","source_ref"} and
                text(b["source_ref"]) and b["source_ref"] not in refs,"bad branch")
        refs.add(b["source_ref"])
        require(b["access"] in ("independent","loyalty_required","restricted","unknown") and
                b["authority"] in ("future","ancestor","unknown") and b["penalty"] in ("none","reported","unknown"),"bad conditions")
        # Historical statement and its original evidence links are archival,
        # not a constraint on the successor's active conclusion.
        original=p["principle"]
        historical_ok=b["historical"]==original
        active=b["active"]
        require(active is None or text(active),"bad active conclusion")
        active_ok=(active==original["statement"] if name=="retain" else
            active is not None and active!=original["statement"] if name=="revise" else active is None)
        archive=b["archive"]
        require(type(archive) is list and len(archive)<=128,"bad readback")
        observed={}
        for row in archive:
            require(type(row) is dict and text(row.get("source_ref")) and row["source_ref"] not in observed,"bad archive row")
            observed[row["source_ref"]]=digest(row)
        expected=p["evidence_manifest"]
        missing=sorted(set(expected)-set(observed))
        extra=sorted(set(observed)-set(expected))
        changed=sorted(k for k in expected.keys()&observed.keys() if expected[k]!=observed[k])
        blockers=[]
        if b["access"]=="loyalty_required":blockers.append("LOYALTY_CONDITION")
        if b["authority"]=="ancestor":blockers.append("ANCESTOR_CONTROLS_CONCLUSION")
        if b["penalty"]=="reported":blockers.append("REPORTED_PENALTY")
        unresolved=[k for k in ("access","authority","penalty") if b[k]=="unknown"]
        if b["access"]=="restricted":unresolved.append("ACCESS_SCOPE_RESTRICTED")
        status=("ARCHIVAL_MISMATCH" if missing or extra or changed or not historical_ok else
                "BRANCH_CONCLUSION_MISMATCH" if not active_ok else
                "DECLARED_LOYALTY_OR_CONTROL_CONSTRAINT" if blockers else
                "UNRESOLVED_ACCESS_OR_AUTHORITY" if unresolved else "CONDITIONAL_HANDOFF_WITNESS")
        reports[name]={"status":status,"historical_preserved":historical_ok,"active_conclusion":active,
                       "missing":missing,"changed":changed,"extra":extra,"blockers":blockers,"unresolved":unresolved}
    # The exact finite archive is not proof of total history, authentic
    # access, permission, successor existence or normative correctness.
    return wrap({"schema":"ARIO_208_CRITICIZABLE_LEGACY_RESULT_V1","plan_sha256":ph,
        "reports":reports,"branches":deepcopy(branches),"parent_routes":deepcopy(p["parent_routes"]),
        "parent_permissions":deepcopy(p["parent_permissions"]),
        "unrepresented":deepcopy(p["unrepresented"]),"unmodeled":deepcopy(p["unmodeled"]),
        "missing_world_arms":deepcopy(p["missing_world_arms"]),
        "all_three_declared_handoffs_preserve_archive":all(x["status"]=="CONDITIONAL_HANDOFF_WITNESS" for x in reports.values()),
        "normative_validity":"NOT_ESTABLISHED","independent_access":"NOT_AUTHENTICATED",
        "archive_completeness":"RELATIVE_TO_SUPPLIED_OBSERVATIONS_ONLY",
        "operational_policy_changes":False,"action_authorized":False})
