"""v0.24: imagine alternative future laws compatible with retained evidence.

Finite binary, stationary second-order worlds. Simulations are hypotheses,
not observations. No future oracle enters world construction or question design.
"""
from fractions import Fraction as F
from itertools import product, combinations
from latent_regime_v18 import SCHEMA as PARENT_SCHEMA, _law, _rows
from metacognition_v22 import _memory, _context, STRATEGIES
from predictive_revision import digest
from experiment_design import tv

SCHEMA="ARIO_208_IMAGINED_WORLDS_V1"
def _checked(obj,h):
    r=obj["record"]
    if r["schema"]!=SCHEMA or digest(r)!=h or obj["sha256"]!=h:
        raise ValueError("World digest mismatch")
    return r

def _future(initial,table,horizon):
    law=dict(initial)
    for _ in range(2,horizon):
        nxt={}
        for seq,mass in law.items():
            p=table[seq[-2:]]
            for b,q in ((0,1-p),(1,p)):
                if q:nxt[seq+(b,)]=mass*q
        law=nxt
    return law

def _project(law,indices):
    out={}
    for seq,p in law.items():
        key=tuple(seq[i] for i in indices)
        out[key]=out.get(key,F(0))+p
    return out

def imagine(theory,th,*,horizon=4):
    """Generate second-order laws by preserving every adjacent pair marginal.

    For each current bit b, let w_a=P(previous=a,current=b).
    Solve w_0*q_0+w_1*q_1=P(current=b,next=1), q_i in [0,1].
    Enumerate endpoints and the original Markov solution. This is an explicit
    finite mutation grammar, not an exhaustive set of possible worlds.
    """
    t=theory["theory"]
    if t["schema"]!=PARENT_SCHEMA or digest(t)!=th or theory["sha256"]!=th:
        raise ValueError("Parent mismatch")
    if type(horizon) is not int or not 3<=horizon<=6:raise ValueError("Horizon 3..6 required")
    initial=_law(t["evidence"]["law"],2)
    if len(initial)!=4:raise ValueError("Full support required for this grammar")
    choices=[]
    for b in (0,1):
        w0,w1=initial[(0,b)],initial[(1,b)]
        goal=initial[(b,1)]
        if w0+w1!=sum(initial[(b,a)] for a in (0,1)):
            raise ValueError("Stationary pair law required")
        low=max(F(0),(goal-w1)/w0);high=min(F(1),goal/w0)
        base=goal/(w0+w1)
        choices.append(tuple(sorted({(q,(goal-w0*q)/w1) for q in (low,base,high)})))
    baseline={(a,b):initial[(b,1)]/sum(initial[(b,j)] for j in (0,1)) for a,b in product((0,1),repeat=2)}
    worlds=[]
    for x,y in product(*choices):
        table={(0,0):x[0],(1,0):x[1],(0,1):y[0],(1,1):y[1]}
        law=_future(initial,table,horizon)
        # All adjacent pairs must remain observationally identical.
        if sum(law.values())!=1 or any(_project(law,(i,i+1))!=initial for i in range(horizon-1)):
            raise ValueError("Generated world violates retained law")
        rule=[{"previous":list(k),"p_next_one":str(v)} for k,v in sorted(table.items())]
        worlds.append({"id":digest(rule),"rule":rule,"kind":"BASELINE_MARKOV" if table==baseline else "IMAGINED_SECOND_ORDER",
                       "future_law":_rows(law),"status":"HYPOTHETICAL_NOT_OBSERVED"})
    worlds.sort(key=lambda x:x["id"])
    questions=[]
    # Measure a joint distribution of selected times; cost is number of slots,
    # not an empirical sampling-cost estimate.
    for width in range(1,4):
        for indices in combinations(range(horizon),width):
            predictions={w["id"]:_rows(_project(_law(w["future_law"],horizon),indices)) for w in worlds}
            distinct=len({digest(x) for x in predictions.values()})
            if distinct<2:continue
            laws=[_law(x,width) for x in predictions.values()]
            sep=max(tv(a,b) for a,b in combinations(laws,2))
            key={"indices":list(indices),"measurement":"JOINT_REGIME_LAW"}
            questions.append({**key,"id":digest(key),"predictions":predictions,
                              "distinct_laws":distinct,"max_pair_tv":str(sep),"cost":width,
                              "priority":str(F(distinct-1,width)),"action_authorized":False})
    questions.sort(key=lambda q:(-F(q["priority"]),-F(q["max_pair_tv"]),q["cost"],q["indices"]))
    rec={"schema":SCHEMA,"parent_sha256":th,"horizon":horizon,"initial_pair":_rows(initial),
         "alphabet":t["entity"]["emission_concept_ids"],"known_context":t["evidence"]["context"],
         "training_model_sha256":t["evidence"]["model_sha256"],"worlds":worlds,"questions":questions,
         "scope":"STATIONARY_BINARY_SECOND_ORDER_ENDPOINT_GRAMMAR",
         "world_weights":"UNASSIGNED","status":"HYPOTHETICAL_NOT_OBSERVED","action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def self_futures(worlds,wh,memory,mh,binding):
    """Project hypothetical research performance using declared state->context binding.

    Per-epoch outcomes are historical conditional means, not causal effects;
    no updating of the actual memory or actual future prediction is performed.
    """
    r=_checked(worlds,wh);m=_memory(memory,mh)
    if set(binding)!={"0","1"} or _context(binding["0"])==_context(binding["1"]):
        raise ValueError("Two distinct context bindings required")
    means={}
    for b in ("0","1"):
        rows=[x for x in m["history"] if _context(x["context"])==_context(binding[b])]
        if len(rows)<m["minimum_context_support"]:raise ValueError("Insufficient context support")
        common=[k for k in STRATEGIES if all(k in x["outcomes"] for x in rows)]
        if not common:raise ValueError("No common strategies")
        means[b]={k:{f:sum((F(x["outcomes"][k]["score"][f]) for x in rows),F(0))/len(rows)
                      for f in ("correct","wrong","probes")} for k in common}
    common=sorted(set(means["0"])&set(means["1"]))
    if not common:raise ValueError("No shared strategy")
    # Adjacent marginals are intentionally identical, so cumulative additive
    # expected scores alone cannot distinguish these worlds. Sequence-sensitive
    # risks (two consecutive context changes, three identical contexts) can.
    reports=[]
    for w in r["worlds"]:
        law=_law(w["future_law"],r["horizon"])
        scores={}
        for k in common:
            scores[k]={f:str(sum((p*sum((means[str(b)][k][f] for b in seq),F(0)) for seq,p in law.items()),F(0)))
                       for f in ("correct","wrong","probes")}
        risk=sum((p for seq,p in law.items() if any(seq[i]!=seq[i+1] and seq[i+1]!=seq[i+2]
                                                    for i in range(len(seq)-2))),F(0))
        reports.append({"world_id":w["id"],"expected_fixed_strategy_totals":scores,
                        "probability_of_two_consecutive_context_changes":str(risk)})
    rec={"worlds_sha256":wh,"memory_sha256":mh,"binding":binding,"reports":reports,
         "assumptions":"DECLARED_CONTEXT_MAPPING_AND_STABLE_HISTORICAL_CONDITIONAL_MEANS",
         "status":"IMAGINED_SELF_FUTURES_NOT_FORECAST","action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def propose(worlds,wh,task_id,*,budget,allowed_indices):
    r=_checked(worlds,wh)
    if type(task_id) is not str or not task_id or type(budget) is not int or budget<0:
        raise ValueError("Fresh task and budget required")
    a=tuple(allowed_indices)
    if len(set(a))!=len(a) or any(type(i) is not int or not 0<=i<r["horizon"] for i in a):
        raise ValueError("Invalid permission")
    q=next((q for q in r["questions"] if q["cost"]<=budget and set(q["indices"])<=set(a)),None)
    rec={"worlds_sha256":wh,"task_id":task_id,"budget":budget,"allowed_indices":sorted(a),
         "question":q,"status":"FUTURE_DISCRIMINATION_PROPOSED" if q else "NO_FEASIBLE_QUESTION",
         "action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}

def evaluate(worlds,wh,proposal,ph,model,reports,context):
    """Fresh exact SCM oracle; only the frozen projection is observed."""
    from predictive_revision import model_record
    r=_checked(worlds,wh);p=proposal["record"]
    if digest(p)!=ph or proposal["sha256"]!=ph or p!=propose(worlds,wh,p["task_id"],budget=p["budget"],allowed_indices=p["allowed_indices"])["record"]:
        raise ValueError("Proposal mismatch")
    q=p["question"]
    if q is None:raise ValueError("No question")
    reports=tuple(reports);n=r["horizon"]
    if len(reports)!=n or len(set(reports))!=n or context!=r["known_context"] or set(reports)&set(context):
        raise ValueError("Wrong report or context binding")
    model.validate()
    if len(model.endogenous_domains)>16 or len(model.exogenous_distribution)>256:
        raise ValueError("Model exceeds scope")
    if any(model.endogenous_domains.get(v)!=(0,1) for v in (*reports,*context)):
        raise ValueError("Binary variables required")
    md=digest(model_record(model))
    if md==r["training_model_sha256"]:raise ValueError("Training model reuse")
    if model.distribution(tuple(context),{})!={tuple(context.values()):F(1)}:
        raise ValueError("Known context mismatch")
    law=model.distribution(tuple(reports[i] for i in q["indices"]),{})
    actual=_rows(law)
    matches=[k for k,v in q["predictions"].items() if v==actual]
    rec={"proposal_sha256":ph,"model_sha256":md,"observed_law":actual,"remaining":matches,
         "status":"ALL_IMAGINED_WORLDS_FALSIFIED" if not matches else "ONE_IMAGINED_WORLD_MATCHES_PROJECTION" if len(matches)==1 else "PARTIAL_DISCRIMINATION",
         "scope":"EXACT_SYNTHETIC_PROJECTION_ONLY","action_authorized":False}
    return {"record":rec,"sha256":digest(rec)}
