"""v0.47-kinship: cross-domain hypotheses over unanswered mechanisms."""
from itertools import product
from collections import defaultdict
import json
from unknown_variable_v29 import digest
from emergent_questions_v46 import SCHEMA as PARENT, replicate, predicate, signature, _rows
from method_audit_v34 import require

SCHEMA="ARIO_208_UNKNOWN_KINSHIP_V1"
CELLS=tuple(product((0,1),repeat=2))
RULES=tuple(product((0,1),repeat=4))

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def check(plan,expected,schema):
    require(type(plan) is dict and type(plan.get("record")) is dict and plan["record"].get("schema")==schema and digest(plan["record"])==expected==plan.get("sha256"),"plan mismatch")

def observations(plan,q,rows,assignments,used_ids,used_refs):
    p=plan["record"]
    ids,refs=_rows(rows,p["proposal_id"],p["old_collisions"],used_ids,used_refs)
    require(type(assignments) is dict and set(assignments)==ids,"unmatched factor assignments")
    cells=defaultdict(list);unknown=[]
    for r in rows:
        a=assignments[r["id"]]
        require(type(a) is list and len(a)==2 and all(type(v) is int and v in (0,1) for v in a),"bad factor assignment")
        require(signature(r)==tuple(q["old_plus_initial_signature"]),"wrong question signature")
        y=predicate(r,q["predicate"])
        if y is None:unknown.append(r["id"])
        else:cells[tuple(a)].append({"id":r["id"],"value":y})
    return cells,unknown,ids,refs

def compatible(cells):
    return [list(rule) for rule in RULES if all(all(x["value"]==rule[CELLS.index(k)] for x in rs) for k,rs in cells.items())]

def freeze(bundles,*,target,role_definitions):
    """Two or more source domains and one reserved transfer domain.

    All alignment and factor assignments are supplied hypotheses, not inferred
    semantics or verified interventions. The target replication has no factor
    assignments: it establishes only the parent question's distinction.
    """
    require(type(bundles) is list and 3<=len(bundles)<=8,"need source and target domains")
    require(type(role_definitions) is list and len(role_definitions)==2 and all(text(x) for x in role_definitions) and len(set(role_definitions))==2,"bad role definitions")
    domains={}; used_ids=set();used_refs=set(); new_ids=set();new_refs=set()
    for b in bundles:
        require(type(b) is dict and set(b)=={"domain","plan","plan_sha256","question_id","replication","factor_alignment","assignments"},"bad domain bundle")
        n=b["domain"]
        require(text(n) and n not in domains,"duplicate domain")
        require(type(b["factor_alignment"]) is list and len(b["factor_alignment"])==2 and all(text(x) for x in b["factor_alignment"]),"missing role alignment")
        p=b["plan"];check(p,b["plan_sha256"],PARENT)
        q=next((x["spec"] for x in p["record"]["questions"] if x["id"]==b["question_id"]),None)
        require(q is not None,"unknown question")
        rr=replicate(p,b["plan_sha256"],b["replication"])
        require(any(x["question_id"]==b["question_id"] and x["status"]=="DISTINCTION_REPLICATED_ON_DECLARED_CASES" for x in rr["results"]),"question distinction not replicated")
        di={x["id"] for x in p["record"]["observations"]};dr={x["source_ref"] for x in p["record"]["observations"]}
        ri={x["id"] for x in b["replication"]};rf={x["source_ref"] for x in b["replication"]}
        # Common upstream history is allowed, but question discovery and
        # replication cases must be disjoint across domains and prior history.
        pu=set(p["record"]["used_ids"]);pr=set(p["record"]["used_refs"])
        require(not (di|ri)&used_ids and not (dr|rf)&used_refs and not pu&new_ids and not pr&new_refs,"reused cross-domain evidence")
        used_ids|=pu|ri;used_refs|=pr|rf;new_ids|=di|ri;new_refs|=dr|rf
        domains[n]={"bundle":b,"question":q,"replication_report":rr}
    require(target in domains,"missing target")
    common=set(RULES); source_rules={}
    for n,d in domains.items():
        b=d["bundle"]
        if n==target:
            require(b["assignments"] is None,"target factor answers must be reserved")
            continue
        p=b["plan"]
        cells,unknown,_,_=observations(p,d["question"],b["replication"],b["assignments"],p["record"]["used_ids"],p["record"]["used_refs"])
        require(len(cells)>=2,"insufficient source factor coverage")
        rules=compatible(cells);source_rules[n]=rules;common&={tuple(r) for r in rules}
        d["usable_cells"]=[{"factors":list(k),"readouts":v} for k,v in sorted(cells.items())]
        d["unknown_cases"]=unknown
    common=sorted(common)
    supports=[sorted({r[i] for r in common}) for i in range(4)]
    # Derive the next question from the surviving structural contrasts,
    # not from a target-domain outcome or a supplied name for the mechanism.
    contrasts=[{"rule":list(r),"factor_0_effect_at_1_zero":r[2]-r[0],
                "factor_0_effect_at_1_one":r[3]-r[1],
                "interaction":r[3]-r[2]-r[1]+r[0]} for r in common]
    if contrasts and all(x["factor_0_effect_at_1_zero"]*x["factor_0_effect_at_1_one"]<0 for x in contrasts):
        question="Does the direction of the first factor's response effect reverse when the second factor changes, across these distinct domains?"
        question_kind="SHARED_EFFECT_REVERSAL"
    elif contrasts and all(x["interaction"]!=0 for x in contrasts):
        question="Does the response to the first factor depend on the second factor across these distinct domains?"
        question_kind="SHARED_INTERACTION"
    else:
        question="Do the aligned experimental factors constrain these distinct unanswered mechanisms by a shared response law?"
        question_kind="UNRESOLVED_SHARED_LAW"

    rec={"schema":SCHEMA,"role_definitions":role_definitions,"target":target,"domains":domains,
         "source_rules":source_rules,"common_rules":[list(r) for r in common],"target_predictive_supports":supports,
         "higher_question":question,"question_kind":question_kind,"source_contrasts":contrasts,"rivals":["SHARED_RESPONSE_LAW","DOMAIN_SPECIFIC_LAWS","SAME_LAW_DIFFERENT_MECHANISMS"],
         "status":"SHARED_LAW_CANDIDATES" if common else "NO_SHARED_LAW_IN_DECLARED_GRAMMAR",
         "used_ids":sorted(used_ids),"used_refs":sorted(used_refs),"action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def evaluate(plan,expected_digest,rows,assignments):
    check(plan,expected_digest,SCHEMA);r=plan["record"]
    d=r["domains"][r["target"]];p=d["bundle"]["plan"]
    cells,unknown,_,_=observations(p,d["question"],rows,assignments,r["used_ids"],r["used_refs"])
    survivors=[rule for rule in r["common_rules"] if all(all(x["value"]==rule[CELLS.index(k)] for x in rs) for k,rs in cells.items())]
    def score(support):
        correct=wrong=abstained=0
        for k,rs in cells.items():
            values=support[CELLS.index(k)]
            for x in rs:
                if len(values)!=1:abstained+=1
                elif values[0]==x["value"]:correct+=1
                else:wrong+=1
        return {"correct":correct,"wrong":wrong,"abstained":abstained+len(unknown)}
    joint=score(r["target_predictive_supports"])
    singles={n:score([sorted({v[i] for v in rules}) for i in range(4)]) for n,rules in r["source_rules"].items()}
    complete=not unknown and all(len(cells.get(k,[]))>=2 for k in CELLS)
    status=("NO_FROZEN_SHARED_LAW" if not r["common_rules"] else
            "SHARED_LAW_REFUTED_ON_TARGET" if not survivors else
            "INCOMPLETE_TARGET_COVERAGE" if not complete else
            "CROSS_DOMAIN_PREDICTION_SUPPORTED" if joint["wrong"]==0 and joint["abstained"]==0 else
            "SHARED_LAW_REMAINS_UNRESOLVED")
    return {"status":status,"plan_sha256":expected_digest,"readout_sha256":digest({"rows":rows,"assignments":assignments}),
            "surviving_common_rules":survivors,"joint_score":joint,"single_source_scores":singles,
            "pooled_gain":status=="CROSS_DOMAIN_PREDICTION_SUPPORTED" and all(joint["correct"]>v["correct"] for v in singles.values()),
            "target_unknown_cases":unknown,"observed_cells":[{"factors":list(k),"readouts":v} for k,v in sorted(cells.items())],
            "root_cause":"NOT_IDENTIFIED","mechanism_rivals_retained":r["rivals"][1:],
            "alignment":"CALLER_DECLARED","independence":"NOT_ESTABLISHED","action_authorized":False}
