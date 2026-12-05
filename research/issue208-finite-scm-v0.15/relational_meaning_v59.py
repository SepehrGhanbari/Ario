"""Relational operational meaning: test a frozen distinction across lexicons."""
from copy import deepcopy
from predictive_revision import digest
from relational_transfer_v58 import evaluate as transfer
from unknown_kinship_v47 import compatible,CELLS
from method_audit_v34 import require

SCHEMA="ARIO_208_RELATIONAL_MEANING_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=200
def bit(x):return type(x) is int and x in (0,1)

def freeze(args,plan,pin,result,rh,lexicons,training):
    r=result["record"];p=plan["record"]
    require(rh==result["sha256"]==digest(r) and transfer(*args,plan,pin,r["readouts"],r["histories"])==result,"parent replay mismatch")
    require(r["status"]=="DECLARED_MUTUAL_DISTINCTION_TRANSFER","need parent transfer witness")
    parties=p["parties"]
    refs=set(p["used_refs"])
    for row in r["readouts"]:
        refs.add(row["source_ref"])
        for arms in row["participants"].values():
            refs.update(x["source_ref"] for x in arms.values())
    for h in r["histories"].values():refs.update(x["event"]["source_ref"] for x in h["record"]["events"])
    ids={x["id"] for x in p["cases"]}
    def ref(s):
        require(text(s) and s not in refs,"reused reference");refs.add(s)
    require(type(lexicons) is dict and set(lexicons)=={"source","target"},"two frozen lexicons required")
    tokens=set()
    for mode in ("source","target"):
        require(set(lexicons[mode])==set(parties),"lexicon roster mismatch")
        for who in parties:
            z=lexicons[mode][who]
            require(set(z)=={"mapping","source_ref"},"bad alignment")
            ref(z["source_ref"]);m=z["mapping"]
            require(type(m) is dict and len(m)==2 and all(text(k) for k in m) and all(bit(v) for v in m.values()) and set(m.values())=={0,1},"need binary bijection")
            require(not tokens&set(m),"surface vocabularies must be disjoint")
            tokens.update(m)
    def decode(symbols,mode):
        require(type(symbols) is dict and set(symbols)==set(parties),"missing contribution")
        require(all(text(symbols[q]) and symbols[q] in lexicons[mode][q]["mapping"] for q in parties),"unknown symbol")
        return tuple(lexicons[mode][q]["mapping"][symbols[q]] for q in parties)
    require(type(training) is list and 4<=len(training)<=32,"training bound")
    cells={}
    for x in training:
        require(set(x)=={"id","source_ref","symbols","reference"} and text(x["id"]) and x["id"] not in ids and bit(x["reference"]),"invalid training row")
        ids.add(x["id"]);ref(x["source_ref"])
        cells.setdefault(decode(x["symbols"],"source"),[]).append({"id":x["id"],"value":x["reference"]})
    rules=compatible(cells)
    # No choosing a preferred rule when the source observations are ambiguous.
    return wrap({"schema":SCHEMA,"parent_plan_sha256":pin,"parent_result_sha256":rh,
                 "parties":parties,"lexicons":deepcopy(lexicons),"training":deepcopy(training),
                 "rules":rules,"used_ids":sorted(ids),"used_refs":sorted(refs),
                 "status":"RULE_FROZEN" if len(rules)==1 else "UNRESOLVED_SOURCE_RULE",
                 "value_dissent_preserved":r["value_dissent_preserved"],"action_authorized":False})

def assess(args,plan,pin,result,rh,frozen,fh,holdout):
    f=frozen["record"]
    require(fh==frozen["sha256"]==digest(f) and freeze(args,plan,pin,result,rh,f["lexicons"],f["training"])==frozen,"frozen replay mismatch")
    require(type(holdout) is list and 8<=len(holdout)<=64,"holdout bound")
    parties=f["parties"];ids=set(f["used_ids"]);refs=set(f["used_refs"]);cells=set();rows=[]
    rule=f["rules"][0] if len(f["rules"])==1 else None
    for x in holdout:
        require(set(x)=={"id","source_ref","symbols","reference","sender","readouts"} and text(x["id"]) and x["id"] not in ids and bit(x["reference"]),"bad holdout row")
        ids.add(x["id"])
        def ref(s):
            require(text(s) and s not in refs,"reused holdout reference");refs.add(s)
        ref(x["source_ref"])
        require(x["sender"] in parties and set(x["symbols"])==set(parties) and set(x["readouts"])==set(parties),"invalid role coverage")
        bits=[]
        for q in parties:
            m=f["lexicons"]["target"][q]["mapping"];s=x["symbols"][q]
            require(text(s) and s in m,"unknown target symbol")
            bits.append(m[s])
            z=x["readouts"][q]
            require(set(z)=={"action","source_ref"} and (z["action"] is None or bit(z["action"])),"bad independent readout")
            ref(z["source_ref"])
        k=tuple(bits);cells.add((x["sender"],k))
        pred=rule[CELLS.index(k)] if rule is not None else None
        actions={q:x["readouts"][q]["action"] for q in parties}
        rows.append({"id":x["id"],"sender":x["sender"],"bits":bits,"predicted":pred,"reference":x["reference"],
                     "actions":actions,"agreement":len(set(actions.values()))==1 and None not in actions.values(),
                     "both_correct":all(v==x["reference"] for v in actions.values())})
    complete=len(cells)==len(parties)*len(CELLS) and all(None not in x["actions"].values() for x in rows)
    # Require a context-dependent two-input rule, rather than one party's
    # bit alone or a constant. Each input must change an outcome somewhere.
    bilateral=bool(rule is not None and any(rule[i]!=rule[i+2] for i in (0,1)) and any(rule[i]!=rule[i+1] for i in (0,2)))
    matches=rule is not None and all(x["predicted"]==x["reference"] and x["both_correct"] for x in rows)
    status=("UNRESOLVED_SOURCE_RULE" if rule is None else "INCOMPLETE_ROLE_OR_READOUT_COVERAGE" if not complete else
            "FROZEN_RULE_OR_USE_REFUTED" if not matches else "NO_BILATERAL_OPERATIONAL_DISTINCTION" if not bilateral else "CONDITIONAL_OPERATIONAL_MEANING_TRANSFER")
    return wrap({"schema":"ARIO_208_RELATIONAL_MEANING_RESULT_V1","plan_sha256":fh,"holdout":deepcopy(holdout),
                 "rows":rows,"covered_role_cells":len(cells),"bilateral_rule":bilateral,
                 "status":status,"value_dissent_preserved":f["value_dissent_preserved"],
                 "scope":"DECLARED_BINARY_ACTIONS_AND_SUPPLIED_ALIGNMENT_NOT_SEMANTIC_ORIGIN",
                 "subjective_meaning":"NOT_ESTABLISHED","causality":"NOT_ESTABLISHED",
                 "independence":"NOT_AUTHENTICATED","action_authorized":False})
