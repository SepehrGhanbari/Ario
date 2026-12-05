"""v0.37: induce, challenge and review shared principles from declared experience.

A finite descriptive rule is not a moral law. No inferred consent, causal
claim, or automatic adoption. Uses v0.35 histories, not aggregate utility.
"""
from copy import deepcopy
from itertools import product
from predictive_revision import digest
from preference_evolution_v35 import assess

SCHEMA="ARIO_208_SHARED_PRINCIPLES_V1"
def _wrap(r):return {"record":r,"sha256":digest(r)}
def _text(x):
    if type(x) is not str or not x.strip() or len(x)>400:raise ValueError("Invalid identifier")
    return x
def _roster(xs):
    if not isinstance(xs,list) or not 2<=len(xs)<=8:raise ValueError("Two to eight represented parties required")
    for x in xs:_text(x)
    if len(set(xs))!=len(xs):raise ValueError("Duplicate party")
    return sorted(xs)
def _roles(xs):
    if not isinstance(xs,list) or not 2<=len(xs)<=4:raise ValueError("Two to four declared roles")
    for x in xs:_text(x)
    if len(set(xs))!=len(xs):raise ValueError("Duplicate role")
    return list(xs)
def _bits(bits,roles):
    if not isinstance(bits,list) or len(bits)!=len(roles) or any(type(x) is not int or x not in (0,1) for x in bits):
        raise ValueError("Invalid declared context")
    return tuple(bits)
def _matches(term,bits):return all(t is None or t==b for t,b in zip(term,bits))
def _current(histories,parties,subject,ph):
    if not isinstance(histories,dict) or not set(histories)<=set(parties):raise ValueError("Unknown party history")
    out={}
    for p in parties:
        if p not in histories:
            out[p]={"state":"MISSING","history_sha256":None};continue
        h=histories[p];a=assess(h,h["sha256"])["record"]
        if a["party"]!=p or a["subject"]!=subject or a["proposition_sha256"]!=ph:
            raise ValueError("History scope mismatch")
        last=a["latest_declaration"]
        state="UNRESOLVED"
        if last and a["fresh_declaration"]:
            if last["endorsement"]=="not_endorsed":state="DISSENT"
            elif last["endorsement"]=="endorsed":
                state="PRESSURE_REVIEW" if a["pressure_status"]=="REPORTED_PRESSURE_UNRESOLVED" else "DECLARED_ENDORSEMENT"
        out[p]={"state":state,"history_sha256":h["sha256"],
                "origin_status":a["origin_status"],"pressure_status":a["pressure_status"],
                "source_ref":last["source_ref"] if last else None}
    return out

def _episode(e,roles,parties):
    if not isinstance(e,dict) or set(e)!={"id","bits","comparison","histories","unrepresented"}:
        raise ValueError("Invalid experience")
    eid=_text(e["id"]);bits=_bits(e["bits"],roles);_text(e["comparison"])
    u=e["unrepresented"]
    if not isinstance(u,list) or any(type(x) is not str or not x or x in parties for x in u) or len(set(u))!=len(u):
        raise ValueError("Invalid unrepresented roster")
    proposition={"episode_id":eid,"roles":roles,"bits":list(bits),"comparison":e["comparison"]}
    current=_current(e["histories"],parties,"experience:"+eid,digest(proposition))
    states={x["state"] for x in current.values()}
    label=False if "DISSENT" in states else True if states=={"DECLARED_ENDORSEMENT"} and not u else None
    return {"episode_id":eid,"bits":list(bits),"proposition":proposition,"proposition_sha256":digest(proposition),
            "experience_sha256":digest(e),"participants":current,"unrepresented":list(u),"label":label,
            "meaning":"ALL_REPRESENTED_DECLARED_ENDORSEMENT" if label is True else "DECLARED_DISSENT" if label is False else "UNRESOLVED",
            "action_authorized":False}

def induce(roles,parties,episodes,*,prior_terms=(),parent_sha256=None):
    roles=_roles(roles);parties=_roster(parties)
    if not isinstance(episodes,list) or not 1<=len(episodes)<=32:raise ValueError("Experience bound")
    if len(prior_terms)>81:raise ValueError("Prior term bound")
    prior=[]
    for t in prior_terms:
        if not isinstance(t,list) or len(t)!=len(roles) or any(x is not None and (type(x) is not int or x not in (0,1)) for x in t):
            raise ValueError("Invalid prior term")
        if t in prior:raise ValueError("Duplicate prior term")
        prior.append(t)
    rows=[_episode(e,roles,parties) for e in episodes]
    if len({x["episode_id"] for x in rows})!=len(rows):raise ValueError("Duplicate experience")
    # Prevent reuse of the same source as multiple independent experiences.
    refs=[p["source_ref"] for x in rows for p in x["participants"].values() if p.get("source_ref") is not None]
    if len(set(refs))!=len(refs):raise ValueError("Duplicate current declaration reference")
    positive={tuple(x["bits"]) for x in rows if x["label"] is True}
    negative={tuple(x["bits"]) for x in rows if x["label"] is False}
    conflict=positive&negative
    points=list(product((0,1),repeat=len(roles)))
    terms=[]
    if len(positive)>=2 and negative and not conflict:
        for term in product((None,0,1),repeat=len(roles)):
            if all(_matches(term,b) for b in positive) and not any(_matches(term,b) for b in negative):
                core={"roles":roles,"term":list(term),"meaning":"PREDICT_DECLARED_UNANIMITY_IN_THIS_CONTEXT"}
                terms.append({**core,"id":digest(core),"new_to_supplied_prior_terms":list(term) not in prior,
                              "support_ids":[x["episode_id"] for x in rows if x["label"] is True],
                              "negative_ids":[x["episode_id"] for x in rows if x["label"] is False],
                              "status":"HYPOTHESIS_NOT_SHARED_VALUE"})
    forecasts=[]
    for b in points:
        vals={_matches(t["term"],b) for t in terms}
        forecasts.append({"bits":list(b),"prediction":next(iter(vals)) if len(vals)==1 else None,
                          "observed_labels":sorted({x["label"] for x in rows if tuple(x["bits"])==b and x["label"] is not None})})
    unknown=[x for x in forecasts if not x["observed_labels"]]
    questions=[]
    for x in unknown:
        b=x["bits"];yes=sum(_matches(t["term"],b) for t in terms)
        if terms:
            questions.append({"bits":b,"split":min(yes,len(terms)-yes),
                              "question":"In this stated situation, what would each participant prefer, reject or remain unsure about?",
                              "purpose":"DISCRIMINATE_RIVALS" if 0<yes<len(terms) else "SEEK_COUNTEREXAMPLE",
                              "action_authorized":False})
    questions.sort(key=lambda x:(-x["split"],x["bits"]))
    status="CONFLICTING_CONTEXT_EVIDENCE" if conflict else "RIVAL_PRINCIPLES_PROPOSED" if terms else "INSUFFICIENT_OR_OUTSIDE_CONJUNCTION_GRAMMAR"
    return _wrap({"schema":SCHEMA,"roles":roles,"parties":parties,"episodes":deepcopy(episodes),
                  "prior_terms":deepcopy(prior),"parent_sha256":parent_sha256,"evidence":rows,
                  "principles":terms,"forecast":forecasts,"questions":questions,
                  "conflicting_contexts":[list(x) for x in sorted(conflict)],"status":status,
                  "scope":"DECLARED_BINARY_CONTEXTS_AND_REPRESENTED_PARTIES",
                  "novelty":"RELATIVE_TO_SUPPLIED_PRIOR_TERMS_ONLY","action_authorized":False})

def _read(model,h):
    r=model["record"]
    if r["schema"]!=SCHEMA or digest(r)!=h or model["sha256"]!=h or induce(r["roles"],r["parties"],r["episodes"],prior_terms=r["prior_terms"],parent_sha256=r["parent_sha256"])!=model:
        raise ValueError("Principle record does not reproduce")
    return r

def revise(model,h,new_episodes):
    r=_read(model,h)
    if not isinstance(new_episodes,list) or not new_episodes:raise ValueError("Fresh evidence required")
    updated=induce(r["roles"],r["parties"],r["episodes"]+new_episodes,prior_terms=r["prior_terms"],parent_sha256=h)
    rows=updated["record"]["evidence"][len(r["episodes"]):]
    tests=[]
    for t in r["principles"]:
        for x in rows:
            predicted=_matches(t["term"],x["bits"])
            tests.append({"principle_id":t["id"],"episode_id":x["episode_id"],"prediction":predicted,
                          "label":x["label"],"status":"UNRESOLVED" if x["label"] is None else
                          "SUPPORTED_IN_CASE" if predicted==x["label"] else "COUNTEREXAMPLE"})
    return _wrap({"schema":"ARIO_208_SHARED_PRINCIPLE_REVISION_V1","prior_sha256":h,
                  "tests":tests,"updated":updated,"action_authorized":False})

def review(model,h,principle_id,histories,*,unrepresented):
    r=_read(model,h)
    t=next((x for x in r["principles"] if x["id"]==principle_id),None)
    if t is None:raise ValueError("Unknown or falsified principle")
    if not isinstance(unrepresented,list) or any(type(x) is not str or not x or x in r["parties"] for x in unrepresented) or len(set(unrepresented))!=len(unrepresented):
        raise ValueError("Invalid coverage")
    # Bind the EXACT principle and evidence version, not merely its term.
    proposition={"model_sha256":h,"principle_id":principle_id,"scope":r["scope"]}
    current=_current(histories,r["parties"],"principle:"+principle_id,digest(proposition))
    states={x["state"] for x in current.values()}
    status="DISSENT_RETAINED" if "DISSENT" in states else "SHARED_DECLARED_PRINCIPLE_WITHIN_SCOPE" if states=={"DECLARED_ENDORSEMENT"} and not unrepresented else "PROVISIONAL_OR_UNRESOLVED"
    return _wrap({"schema":"ARIO_208_SHARED_PRINCIPLE_REVIEW_V1","proposition":proposition,
                  "proposition_sha256":digest(proposition),"participants":current,"unrepresented":list(unrepresented),
                  "status":status,"universal_validity":"NOT_ESTABLISHED","consent":"NOT_AUTHENTICATED",
                  "action_authorized":False})
