"""v0.48-geography: map conditional prerequisites among declared unknowns."""
from itertools import combinations,product
import json
from unknown_variable_v29 import digest
from unknown_kinship_v47 import SCHEMA as PARENT,evaluate as replay
from method_audit_v34 import require
SCHEMA="ARIO_208_UNKNOWN_GEOGRAPHY_V1"

def text(x):
    return type(x) is str and 0<len(x.strip())<=1000

def check(packet,expected,schema):
    require(type(packet) is dict and type(packet.get("record")) is dict and packet["record"].get("schema")==schema and digest(packet["record"])==expected==packet.get("sha256"),"packet mismatch")

def closure(nodes,rules,answers,concepts):
    # Researchability, not resolution. Newly researchable questions do NOT
    # automatically acquire answers; only explicit answers satisfy gates.
    available=set(answers); witnesses={}
    for n in nodes:
        if n in available:continue
        for rule in rules.get(n,[]):
            if not set(rule["concepts"])<=concepts:continue
            if all(answers.get(x["question"]) in x["allowed"] for x in rule["requires"]):
                available.add(n);witnesses[n]=rule["id"];break
    return available,witnesses

def freeze(parent,expected_digest,rows,assignments,nodes,rules,known_answers,concepts,*,budget):
    check(parent,expected_digest,PARENT)
    prior=replay(parent,expected_digest,rows,assignments)
    require(prior["status"]=="CROSS_DOMAIN_PREDICTION_SUPPORTED","prior transfer unsupported")
    require(type(nodes) is list and 1<=len(nodes)<=256,"bad question count")
    require(type(budget) is int and 1<=budget<=100,"bad budget")
    by={}
    for n in nodes:
        require(type(n) is dict and set(n)=={"id","question","domain","kind","answers","cost","harm","feasibility","source_ref"},"bad node")
        require(all(text(n[k]) for k in ("id","question","domain","source_ref")) and n["id"] not in by,"bad node identity")
        require(n["kind"] in ("QUESTION","KINSHIP_QUESTION"),"bad question kind")
        require(type(n["answers"]) is list and 2<=len(n["answers"])<=4 and all(text(v) for v in n["answers"]) and len(set(n["answers"]))==len(n["answers"]),"bad answer roster")
        require(type(n["cost"]) is int and 1<=n["cost"]<=100 and (n["harm"] is None or type(n["harm"]) is int and n["harm"]>=0),"bad cost/harm")
        require(n["feasibility"] in ("DECLARED_FEASIBLE","UNKNOWN","UNAVAILABLE"),"bad feasibility")
        if n["kind"]=="KINSHIP_QUESTION":
            require(n["question"]==parent["record"]["higher_question"] and n["source_ref"]==expected_digest,"kinship question mismatch")
        by[n["id"]]=n
    require(sum(n["kind"]=="KINSHIP_QUESTION" for n in nodes)==1,"need exact kinship question")
    require(type(concepts) is dict and len(concepts)<=256 and all(text(k) and v in ("DECLARED_AVAILABLE","MISSING","UNKNOWN") for k,v in concepts.items()),"bad concepts")
    require(type(known_answers) is dict and set(known_answers)<=set(by),"bad known answers")
    for n,a in known_answers.items():require(a in by[n]["answers"],"unknown answer")
    require(type(rules) is list and len(rules)<=1024,"bad dependency rules")
    grouped={};seen=set()
    for r in rules:
        require(type(r) is dict and set(r)=={"id","target","requires","concepts","source_ref","status"},"bad dependency rule")
        require(text(r["id"]) and r["id"] not in seen and r["target"] in by and text(r["source_ref"]),"bad rule identity")
        seen.add(r["id"])
        require(r["status"] in ("DECLARED_SUPPORTED","HYPOTHETICAL","CONTRADICTED"),"bad rule status")
        require(type(r["concepts"]) is list and all(type(c) is str and c in concepts for c in r["concepts"]) and len(set(r["concepts"]))==len(r["concepts"]),"bad concept gate")
        require(type(r["requires"]) is list and len(r["requires"])<=16,"bad prerequisites")
        prereq=set()
        for q in r["requires"]:
            require(type(q) is dict and set(q)=={"question","allowed"} and q["question"] in by and q["question"] not in prereq and q["question"]!=r["target"],"bad prerequisite")
            prereq.add(q["question"])
            require(type(q["allowed"]) is list and q["allowed"] and all(v in by[q["question"]]["answers"] for v in q["allowed"]),"bad answer gate")
        if r["status"]=="DECLARED_SUPPORTED":grouped.setdefault(r["target"],[]).append(r)
    ready,witness=closure(by,grouped,known_answers,{k for k,v in concepts.items() if v=="DECLARED_AVAILABLE"})
    unresolved=set(by)-set(known_answers)
    eligible=sorted(n for n in ready&unresolved if by[n]["harm"]==0 and by[n]["feasibility"]=="DECLARED_FEASIBLE" and by[n]["cost"]<=budget)
    # Bound exact portfolio enumeration. Do not silently truncate.
    require(len(eligible)<=64,"too many eligible roots for pair portfolio")
    available_concepts={k for k,v in concepts.items() if v=="DECLARED_AVAILABLE"}
    portfolios=[]
    for length in (1,2):
        for names in combinations(eligible,length):
            cost=sum(by[n]["cost"] for n in names)
            if cost>budget:continue
            branches=[]
            for values in product(*(by[n]["answers"] for n in names)):
                future={**known_answers,**dict(zip(names,values))}
                unlocked,proof=closure(by,grouped,future,available_concepts)
                delta=sorted(unlocked-ready-set(names))
                branches.append({"answers":dict(zip(names,values)),"newly_researchable":delta,"witness_rules":{n:proof[n] for n in delta}})
            portfolios.append({"questions":list(names),"cost":cost,"branches":branches,
                              "min_unlock":min(len(b["newly_researchable"]) for b in branches),
                              "max_unlock":max(len(b["newly_researchable"]) for b in branches)})
    portfolios.sort(key=lambda p:(-p["min_unlock"],-p["max_unlock"],p["cost"],p["questions"]))
    # A missing concept is an obstacle on a particular alternative, not
    # necessarily a universal obstacle to the question.
    blockers={}
    for n in sorted(unresolved-ready):
        alternatives=[]
        for r in grouped.get(n,[]):
            alternatives.append({"rule":r["id"],"missing_concepts":[c for c in r["concepts"] if c not in available_concepts],
                                 "unanswered":[q["question"] for q in r["requires"] if q["question"] not in known_answers],
                                 "incompatible_answers":[q["question"] for q in r["requires"] if q["question"] in known_answers and known_answers[q["question"]] not in q["allowed"]]})
        blockers[n]=alternatives
    # Structural reachability is a search hint, not an unlock prediction.
    # It includes only declared supported edges but ignores answer gates.
    adjacency={n:set() for n in by}
    for target,rs in grouped.items():
        for rule in rs:
            for q in rule["requires"]:adjacency[q["question"]].add(target)
    reach={}; cycles=[]
    for n in sorted(by):
        visited=set();todo=list(adjacency[n])
        while todo:
            x=todo.pop()
            if x in visited:continue
            visited.add(x);todo.extend(adjacency[x]-visited)
        if n in visited:cycles.append(n)
        reach[n]=sorted(visited-{n})
    rec={"schema":SCHEMA,"parent_sha256":expected_digest,"prior_transfer":prior,"nodes":nodes,"rules":rules,
         "known_answers":known_answers,"concepts":concepts,"budget":budget,"ready":sorted(ready&unresolved),
         "blocked":blockers,"structural_reach_hints":reach,"cycle_members":cycles,"portfolios":portfolios,"ranking":"MAX_WORST_CASE_DIRECT_UNLOCK_THEN_BEST_CASE_THEN_COST",
         "coverage":"DECLARED_MAP_NOT_COMPLETE","action_authorized":False}
    rec=json.loads(json.dumps(rec))
    return {"record":rec,"sha256":digest(rec)}

def inspect_outcome(plan,expected_digest,portfolio,answers,observed_ready):
    check(plan,expected_digest,SCHEMA);r=plan["record"]
    require(type(portfolio) is list and type(answers) is dict,"bad branch")
    p=next((x for x in r["portfolios"] if x["questions"]==portfolio),None)
    require(p is not None,"unknown portfolio")
    branch=next((b for b in p["branches"] if b["answers"]==answers),None)
    require(branch is not None,"unknown answer branch")
    require(type(observed_ready) is dict and set(observed_ready)<=set(r["blocked"]) and all(v in ("DECLARED_READY","DECLARED_BLOCKED","UNKNOWN") for v in observed_ready.values()),"bad readiness observations")
    expected=set(branch["newly_researchable"])
    missing=sorted(n for n in expected if observed_ready.get(n) not in ("DECLARED_READY","DECLARED_BLOCKED"))
    contradicted=sorted(n for n,v in observed_ready.items() if (n in expected and v=="DECLARED_BLOCKED") or (n not in expected and v=="DECLARED_READY"))
    status="MAP_PREDICTION_CONTRADICTED" if contradicted else "INCOMPLETE_READINESS_EVIDENCE" if missing or set(observed_ready)!=set(r["blocked"]) or "UNKNOWN" in observed_ready.values() else "MAP_MATCHES_DECLARED_READINESS"
    return {"status":status,"plan_sha256":expected_digest,"answers":answers,"expected_newly_researchable":sorted(expected),
            "missing_expected":missing,"contradictions":contradicted,"evidence_status":"DECLARED_NOT_AUTHENTICATED","action_authorized":False}
