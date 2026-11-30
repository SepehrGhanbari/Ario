"""v0.19: synthesize measurement requirements from an unresolved equivalence.

Trace semantics are NEW explicit operational hypotheses, not entailed by the
v0.18 stochastic laws. No actual sensor or trustworthy clock is assumed.
"""
from fractions import Fraction as F
from itertools import combinations, product
from latent_regime_v18 import SCHEMA as LATENT_SCHEMA, _law, _rows, _predict, _public
from predictive_revision import digest
from experiment_design import tv, nonnegative

SCHEMA="ARIO_208_INSTRUMENT_V1"
DYNAMIC="LATENT_MARKOV_STATE"
TAPE="CORRELATED_OPEN_LOOP_SCHEDULE"

def _exact(x):
    if isinstance(x,(float,bool)):raise ValueError("Exact rational required")
    return F(x)

def _checked(obj,key,h):
    r=obj[key]
    if digest(r)!=h or obj["sha256"]!=h:raise ValueError("Digest mismatch")
    return r

def _equivalence(entity,families,n):
    # Exhaustive over the parent protocol, irrespective of resource budget.
    rows=[]
    for clamp in [None]+[(i,b) for i in range(n-1) for b in (0,1)]:
        laws={k:_predict(entity,k,n,clamp) for k in families}
        rows.append({"clamp":list(clamp) if clamp is not None else None,
                     "tv":str(tv(*laws.values()))})
    return rows

def _operational_models(n):
    # The mathematical families alone have no timing semantics. These
    # refinements deliberately make different production-time predictions.
    # Event tuple = (event kind, logical epoch, semantic slot).
    return {
        DYNAMIC:[("COMMIT",i,i) for i in range(n)]+[("REPORT",i,i) for i in range(n)],
        TAPE:[("COMMIT",0,i) for i in range(n)]+[("REPORT",i,i) for i in range(n)]}

def _observe_trace(events, spec):
    return int(any(k==spec["event"] and lo<=epoch<=hi and slot==spec["slot"]
                   for k,epoch,slot in events for lo,hi in [spec["window"]]))

def synthesize(theory,theory_digest,proposal,proposal_digest,evaluation,evaluation_digest,*,
               minimum_tv="1/2",calibrated_error_bound=None):
    """Public records only. Re-derive survivors and generate event predicates.

    Hypothetical symmetric independent bit-error channel. An uncalibrated
    instrument is a specification, never evidence or authorization.
    """
    t=_checked(theory,"theory",theory_digest)
    p=_checked(proposal,"record",proposal_digest)
    if t["schema"]!=LATENT_SCHEMA or p["theory_sha256"]!=theory_digest or digest(evaluation)!=evaluation_digest:
        raise ValueError("Parent evidence mismatch")
    if evaluation["proposal_sha256"]!=proposal_digest or p["selected"] is None:
        raise ValueError("Frozen selected parent probe required")
    reports=_public(p["reports"],p["context"]); n=len(reports)
    if n<3 or p["alphabet"]!=t["entity"]["emission_concept_ids"] or p["context"]!=t["evidence"]["context"]:
        raise ValueError("Invalid parent scope")
    clamp=tuple(p["selected"]["clamp"])
    if len(clamp)!=2 or type(clamp[0]) is not int or not 0<=clamp[0]<n-1 or type(clamp[1]) is not int or clamp[1] not in (0,1):
        raise ValueError("Invalid parent clamp")
    actual=[]
    for key,c in [("natural",None),("controlled",clamp)]:
        e=evaluation[key]
        if (e["task_id"],e["reports"],e["context"],e["alphabet"],e["clamp"])!=(p["task_id"],p["reports"],p["context"],p["alphabet"],list(c) if c is not None else None):
            raise ValueError("Measurement scope mismatch")
        actual.append(_law(e["law"],n))
    survivors=[k for k in t["candidates"] if
               _predict(t["entity"],k,n,None)==actual[0] and _predict(t["entity"],k,n,clamp)==actual[1]]
    if survivors!=evaluation["remaining"]:raise ValueError("Survivor mismatch")
    if set(survivors)!={DYNAMIC,TAPE}:
        return {"status":"NO_TARGET_EQUIVALENCE","record":None,"action_authorized":False}
    existing=_equivalence(t["entity"],survivors,n)
    if any(F(x["tv"]) for x in existing):
        return {"status":"EXISTING_PROBE_CAN_DISCRIMINATE","record":None,"action_authorized":False}
    target=_exact(minimum_tv)
    if not 0<target<=1:raise ValueError("TV target must be in (0,1]")
    error=None if calibrated_error_bound is None else _exact(calibrated_error_bound)
    if error is not None and not 0<=error<=F(1,2):raise ValueError("Invalid error bound")
    models=_operational_models(n)
    events=sorted({k for trace in models.values() for k,_,_ in trace})
    # Generate predicates from model traces, not from a menu of sensor names.
    options=[]
    for event,slot,lo,hi in product(events,range(n),range(n),range(n)):
        if hi<lo:continue
        spec={"event":event,"slot":slot,"window":[lo,hi]}
        ideal={k:_observe_trace(v,spec) for k,v in models.items()}
        separation=F(abs(ideal[DYNAMIC]-ideal[TAPE]))
        if not separation:continue
        max_error=(1-target/separation)/2
        if max_error<0:continue
        guaranteed=None if error is None else separation*(1-2*error)
        options.append({"spec":spec,"ideal":ideal,"ideal_tv":str(separation),
                        "max_symmetric_bit_error":str(max_error),
                        "tv_at_declared_error_bound":str(guaranteed) if guaranteed is not None else None,
                        "meets_target_at_declared_bound":guaranteed>=target if guaranteed is not None else None})
    options.sort(key=lambda o:(o["spec"]["window"][1]-o["spec"]["window"][0],
                               o["spec"]["window"][1],o["spec"]["slot"],o["spec"]["event"]))
    selected=next((o for o in options if error is None or o["meets_target_at_declared_bound"]),None)
    status=("HYPOTHETICAL_INSTRUMENT_SPECIFICATION" if selected and error is None else
            "INSTRUMENT_REQUIREMENTS_MET_IN_DECLARED_CHANNEL" if selected else "NO_INSTRUMENT_MEETS_TARGET")
    record={"schema":SCHEMA,"theory_sha256":theory_digest,"proposal_sha256":proposal_digest,
            "evaluation_sha256":evaluation_digest,"existing_probe_laws":existing,"survivors":survivors,
            "operational_models":{k:[list(e) for e in v] for k,v in models.items()},
            "operational_semantics":"ADDITIONAL_HYPOTHESES_NOT_ENTAILED_BY_PARENT_LAWS",
            "instrument_candidates":options,"selected":selected,"minimum_tv":str(target),
            "declared_error_bound":str(error) if error is not None else None,
            "requirements":["COMMON_SLOT_SEMANTICS","TRUSTED_EPOCH_BOUNDARY",
                            "DISTINGUISH_FIRST_COMMIT_FROM_COPY_OR_READ","NONINVASIVE_OBSERVATION",
                            "INDEPENDENT_CHANNEL_CALIBRATION"],
            "physical_feasibility":"UNKNOWN","calibration_evidence":"NOT_AUTHENTICATED",
            "completeness":"UNVERIFIED","action_authorized":False}
    return {"status":status,"record":record,"sha256":digest(record),"action_authorized":False}

def evaluate(instrument,expected_digest,observed_law,*,measurement_id,error_rate):
    """Compare exact synthetic sensor law, no refit. Not a single noisy bit."""
    r=_checked(instrument,"record",expected_digest)
    if r["schema"]!=SCHEMA or r["selected"] is None:raise ValueError("No selected instrument")
    if type(measurement_id) is not str or not measurement_id:raise ValueError("Measurement ID required")
    error=_exact(error_rate)
    if not 0<=error<=F(1,2):raise ValueError("Invalid channel")
    actual=_law(observed_law,1)
    predictions={}
    for k,bit in r["selected"]["ideal"].items():
        predictions[k]={b:p for b,p in [((bit,),1-error),((1-bit,),error)] if p}
    matching=[k for k,v in predictions.items() if v==actual]
    informative=tv(*predictions.values())>=F(r["minimum_tv"])
    status=("BELOW_REQUIRED_DISCRIMINATION" if not informative else
            "CONDITIONAL_OPERATIONAL_MATCH" if len(matching)==1 else
            "ALL_OPERATIONAL_REFINEMENTS_FALSIFIED" if not matching else "UNRESOLVED")
    return {"status":status,"instrument_sha256":expected_digest,"measurement_id":measurement_id,
            "predictions":{k:_rows(v) for k,v in predictions.items()},"matching":matching,
            "actual":observed_law,"actual_channel_tv":str(tv(*predictions.values())),
            "physical_existence":"UNESTABLISHED","independence":"NOT_AUTHENTICATED",
            "action_authorized":False}
