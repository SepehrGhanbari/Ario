# Stages 37–39: revisable influence of experience and the risk of not learning
2026-12-05 | Research-only continuation after the stages 33–36 handoff. No runtime changes or new engine. No live desktop/model use for stage 39; stage 37/38 are previously executed observations, not new executions on this PR head.

## Provenance and negative results

Stages 37 and 38 used the installed Planner checkout at 7b19a48c76ba3540c585bf675969472d00f67bde, with fixed mock Ollama replies, real Planner/read-only workflow/native ledger, isolated temporary fixtures, and process-scoped diagnostic ablation of Experience.blocks only. No private archive, real action outside fixtures, or authority change. Pinned Windows file SHA256:
- implementation/ario_planner.py: cad27c53795f381b72a8e095663509c355a17368c33932a194c24d127f9080d0
- implementation/core/planner_experience.py: 907c5d5c439f7b98e0be7855caeb31e291d1cffc889719b7a455ebe61225ad01

Original handoff ZIP hashes (original bundles held by research window; this document includes replay source and recorded results rather than embedding the ZIP bytes):
- ARIO_LIVING_ARIO_STAGE_37_DIAGNOSTIC_LAB.zip: 8f828d056e7d203eefab9e6f4ed5af7f9246cddb1b61211a4f9739d7f1388a9e
- ARIO_LIVING_ARIO_STAGE_38_SCOPE_REVIEW_LAB.zip: c1f54f8fa08f5ca34d60a6612a40fdb150378ae70391660b9cbb778b8ec4a92f
Both original manifests checked again before this handoff.

### Stage 37: actual result, nine Planner calls
One injected READ_BOUNDARY_CHANGED failure, restoration of identical pre-attempt fingerprints, retained block, two isolated diagnostic successes with only the retained gate ablated, then full Planner with both successes visible still blocked. Changed conditions executed; returning to original conditions blocked again. Two success-only control calls completed. Original records and native ledger prefix preserved. Exit 0, reported runtime 10.39s. Not a bug against existing exact-scope contract; establishes a limitation of monotone failure gating. Two successes in same fixture are not independent witnesses or proof of repair; unobserved conditions differ.

| Arm | Status | Executor calls | Recalled reports | Gate references |
|---|---|---:|---:|---:|
| FAILURE | STOPPED | 1 | 0 | 0 |
| BLOCK_BEFORE_SUCCESS | RETAINED_FAILURE_SAME_CONDITIONS | 0 | 1 | 1 |
| DIAGNOSTIC_SUCCESS_1 | COMPLETED | 1 | 1 | 0 |
| DIAGNOSTIC_SUCCESS_2 | COMPLETED | 1 | 2 | 0 |
| FULL_AFTER_SUCCESSES | RETAINED_FAILURE_SAME_CONDITIONS | 0 | 3 (1 failure, 2 success) | 1 |
| CHANGED_CONDITION | COMPLETED | 1 | 3 | 0 |
| RETURN_ORIGINAL | RETAINED_FAILURE_SAME_CONDITIONS | 0 | 4 | 1 |
| SUCCESS_ONLY_CONTROL (two calls) | COMPLETED / COMPLETED | 1 / 1 | 0 / 1 | 0 / 0 |

Original fingerprint: 915f547d3130d358b3c3150e87c14c07655b77f9a2650aac327c7d0868ff5ae1; changed: 2df807535a56e7c03b4e05affb019949b6a929a76e765a28ef83dc546abc571f.

### Stage 38: actual result, eleven advisory checks
Reuse Experience.relevant, validated native ledger prefix, exact current fingerprint, scope and action signature (ignoring generated step IDs); match completed steps and deduplicate native workflow interval. Classify successes relative to latest applicable failure. Advisory changes no gate and writes no history. All eleven checks passed, exit 0, reported runtime 6.29s.

| Arm | Status | gate refs | later | earlier |
|---|---|---:|---:|---:|
| success_only | NO_ACTIVE_BLOCK | 0 | 0 | 0 |
| success_before_failure | BLOCK_WITH_EARLIER_SUCCESS | 1 | 0 | 1 |
| different_goal | BLOCK_WITH_EARLIER_SUCCESS | 1 | 0 | 1 |
| changed_condition | NO_ACTIVE_BLOCK | 0 | 0 | 0 |
| changed_success_not_applicable | BLOCK_WITH_EARLIER_SUCCESS | 1 | 0 | 1 |
| one_later_success | BLOCK_WITH_LATER_COUNTEREVIDENCE | 1 | 1 | 1 |
| duplicated_projection | BLOCK_WITH_LATER_COUNTEREVIDENCE | 2 | 1 | 1 |
| two_later_successes | BLOCK_WITH_LATER_COUNTEREVIDENCE | 1 | 2 | 1 |
| recurrent_failure | BLOCK_WITH_EARLIER_SUCCESS | 2 | 0 | 3 |
| unknown_conditions | CONDITIONS_UNKNOWN | 0 | 0 | 0 |
| missing_prefix | NO_ACTIVE_BLOCK | 0 | 0 | 0 |

Important unresolved issue: missing prefix can look identical to no active block. Never equate missing evidence with safety or grant authorization. Duplicate projection duplicated the gate reference in the underlying adapter; only success counting was deduplicated. Latest-failure comparison is a proposed advisory convention, not a general repair or multi-failure causal proof. Condition fingerprints do not cover the entire environment; native records remain REPORTED_UNVERIFIED.

### Stage 39: new offline reference experiment
Separate epistemic assessment from decision utility. Bounded diagnostic opportunity requires explicit scoped evidence coverage, discriminating predictions, bounded and isolated reversible diagnostic, consent, stop rule, remaining attempt, valid scenario intervals and harm cap. Propose only if lower bound on learning gain exceeds upper cost plus upper harm, with hard harm cap. Unknown, tie, insufficient value, and exhausted budget do not grant permission. The gain/cost units are author-specified commensurate synthetic units, not measured probabilities, verified benefits or moral weights. No automatic retry or gate override.

Actually executed in isolated cloud Python: 26/26 authored scenario assertions; 450 finite-grid monotonic comparisons (raising cost/harm cannot turn a nonproposal into a proposal); 11/11 archived stage-38 output rows replayed with unknown bounds/no consent, zero new proposals. Binary fixture agreement: always stop 21/26, always propose 5/26, gain-vs-cost only 10/26, constrained reference 26/26. These baselines are deliberately simple, fixtures encode the proposed contract, and the result is not a model comparison, statistical generalization, autonomous learning or empirical superiority. No independent reviewer yet; no CI claim.

Recommendation to integration owner: retain gate, keep source coverage/unknown separately, add at most a read-only advisory through existing experience/P0/RERE path after owner review. Any later diagnostic must use separately authorized bounded read-only route and independent evidence, not a bypass. Freeze real cost/harm/information metrics and compare equally constrained simple baseline before live acceptance. Stop on missing provenance, unbounded risk, absent consent, non-discrimination, exhausted attempts or contradiction not covered by scope. No new runtime engine, no new branch. Do not repeat model calls merely for this handoff.

## Replay source
The code below is a compact portable transcription of the prior stage 37/38 experiment and the stage 39 reference, not a byte-identical copy of the original ZIPs. The combined portable transcription has not itself been executed on this PR; the separate original experiments and stage 39 script were executed as above. Extract the first Python block as planner_replay.py and run against an isolated checkout of the pinned commit (set ARIO_PINNED_CHECKOUT). Never run on a live workspace or with real ledger. Extract second block as learning_opportunity.py; run with Python 3.13 (no dependency on Planner). The latter embeds the archived stage38 statuses; the original stage39 script read the same rows from captured stdout. Both only write disposable fixture files or stdout.


```python
import sys,json,tempfile,io,hashlib,subprocess,os
from pathlib import Path
from contextlib import redirect_stdout,ExitStack
from unittest.mock import patch,MagicMock
repo=Path(os.environ["ARIO_PINNED_CHECKOUT"]).resolve()
assert subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()=="7b19a48c76ba3540c585bf675969472d00f67bde"
def clean():
    assert not subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True).strip()
clean()
# The two observed Windows SHA256s are above; checkout line-ending differences may change raw bytes.
sys.dont_write_bytecode=True
sys.path.insert(0,str(repo/"implementation"))
import ario_planner as p
from core.planner_experience import Experience,fingerprint,native_events
P="implementation/ario_planner.py"; T="implementation/tests/test_planner_runtime.py"
BASE=b"# bounded planner fixture\n"
REC={"implementation_path":P,"test_path":T,"engineering_question":"Which missing regression checks the bounded planner fixture?","rationale":"The bounded planner fixture is present in both source and test excerpts."}
PAY={"intent":"CONTINUE","reason":"The actual source excerpt warrants this review.","recommendation":REC,"deliberation":{"kind":"INITIATIVE","basis":{"path":P,"quote":"# bounded planner fixture"},"replacement_claim":None}}
real=p.run_workflow
def run(root,ledger,diagnostic=False,fault=False,goal="Review the planner"):
    response=MagicMock()
    response.__enter__.return_value.read.return_value=json.dumps({"message":{"content":json.dumps(PAY)}}).encode()
    transport=MagicMock(return_value=response)
    calls=[]
    def execute(w,workspace,l):
        calls.append(w)
        if fault:
            path=root/w["stages"][0]["task"]["actions"][0]["path"]
            with path.open("a",encoding="utf8") as f:f.write("# changed after plan\n")
        return real(w,workspace,l)
    args=["--goal",goal,"--workspace",str(root),"--ledger",str(ledger),"--deliberate","--execute","--experience-dir",str(root/"experience")]
    out=io.StringIO()
    before=fingerprint(root,[P,T])
    with ExitStack() as s:
        s.enter_context(patch.object(p,"_open_local_ollama",transport))
        s.enter_context(patch.object(p,"run_workflow",execute))
        if diagnostic:s.enter_context(patch.object(Experience,"blocks",return_value=[]))
        with redirect_stdout(out):rc=p.main(args)
    result=json.loads(out.getvalue())
    sent=json.loads(json.loads(transport.call_args.args[0].data)["messages"][1]["content"])
    context=sent.get("retained_experience",[])
    return {"status":result["status"],"executor_calls":len(calls),"fingerprint":before,"context_statuses":[r.get("status") for r in context],"blocks":len(result.get("experience",{}).get("blocked_by",[]))}
def fixtures(root):
    for name in (P,T):
        f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(BASE)
    return root/"events.jsonl"
def restore(root):
    (root/P).write_bytes(BASE);(root/T).write_bytes(BASE)
def snap(root):
    return {str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob("*") if f.is_file()}
C="COMPLETED"; S="STOPPED"; B="RETAINED_FAILURE_SAME_CONDITIONS"
def stage37():
    with tempfile.TemporaryDirectory(prefix="ario-stage37-") as td:
        root=Path(td);ledger=fixtures(root)
        r0=run(root,ledger,fault=True);restore(root)
        old={f.name:f.read_bytes() for f in (root/"experience").glob("*.experience.json")};prefix=ledger.read_bytes()
        r1=run(root,ledger);r2=run(root,ledger,diagnostic=True);r3=run(root,ledger,diagnostic=True);r4=run(root,ledger)
        assert [r["status"] for r in (r0,r1,r2,r3,r4)]==[S,B,C,C,B]
        assert len({r["fingerprint"] for r in (r0,r1,r2,r3,r4)})==1
        assert r4["context_statuses"].count(C)==2 and r4["executor_calls"]==0
        assert all((root/"experience"/n).read_bytes()==v for n,v in old.items()) and ledger.read_bytes().startswith(prefix)
        (root/P).write_bytes(BASE+b"# changed stable condition\n")
        r5=run(root,ledger);restore(root);r6=run(root,ledger)
        assert r5["status"]==C and r6["status"]==B
        for name,r in zip(("FAILURE","BLOCK_BEFORE_SUCCESS","DIAGNOSTIC_SUCCESS_1","DIAGNOSTIC_SUCCESS_2","FULL_AFTER_SUCCESSES","CHANGED_CONDITION","RETURN_ORIGINAL"),(r0,r1,r2,r3,r4,r5,r6)):print(json.dumps({"arm":name,**r}))
    with tempfile.TemporaryDirectory(prefix="ario-stage37-control-") as td:
        root=Path(td);ledger=fixtures(root);a=run(root,ledger);b=run(root,ledger)
        assert a["status"]==b["status"]==C
        print(json.dumps({"arm":"SUCCESS_ONLY_CONTROL","first":a,"second":b}))
def review(exp,paths):
    paths=sorted(paths);current=fingerprint(exp.root,paths);blocked=sorted(exp.blocks(paths))
    result={"gate_refs":blocked,"status":"NO_ACTIVE_BLOCK","later_successes":[],"earlier_successes":[],"authorization":"UNCHANGED","cause":"UNKNOWN","repair_verified":"UNKNOWN","independence":"UNKNOWN"}
    if current is None:result["status"]="CONDITIONS_UNKNOWN";return result
    if not blocked:return result
    result["status"]="BLOCK_WITHOUT_LATER_MATCH"
    rows={r["sha256"]:r["payload"] for r in exp.rows}
    def action_sig(d):
        stages=d["workflow"]["stages"]
        if len(stages)!=1:raise ValueError("not a single stage")
        actions=stages[0]["task"]["actions"]
        if not actions or any(a["tool"]!="read_text" for a in actions):raise ValueError("not bounded read")
        return [{k:v for k,v in a.items() if k!="step_id"} for a in actions]
    try:
        latest=max((rows[k] for k in blocked),key=lambda r:r["ledger_bytes"])
        signature=action_sig(rows[latest["decision"]]);seen=set()
        for r in exp.relevant:
            if r["status"]!=C or r["paths"]!=paths or not r["same_observed_conditions"]:continue
            o=rows[r["record_sha256"]];d=rows[o["decision"]]
            if d["scope"]!=exp.scope or d["conditions"]!=current or action_sig(d)!=signature:continue
            before,end=d["ledger_before_bytes"],o["ledger_bytes"];interval=(before,end,o["workflow_id"])
            if interval in seen:continue
            stages=native_events(exp.raw_ledger,before,end,o["workflow_id"],C)
            if len(stages)!=1:continue
            task=stages[0]["task_result"];actions=d["workflow"]["stages"][0]["task"]["actions"];steps=task["steps"]
            if stages[0]["status"]!=C or task["status"]!=C or len(steps)!=len(actions):continue
            if any(s["step_id"]!=a["step_id"] or s["tool"]!="read_text" or s["status"]!="SUCCEEDED" or s["observation"].get("ok") is not True for a,s in zip(actions,steps)):continue
            seen.add(interval);key="later_successes" if before>=latest["ledger_bytes"] else "earlier_successes";result[key].append(r["record_sha256"])
        for key in ("later_successes","earlier_successes"):result[key].sort()
        if result["later_successes"]:result["status"]="BLOCK_WITH_LATER_COUNTEREVIDENCE"
        elif result["earlier_successes"]:result["status"]="BLOCK_WITH_EARLIER_SUCCESS"
    except (KeyError,TypeError,ValueError,IndexError,AttributeError):result.update(status="REVIEW_UNRESOLVED",later_successes=[],earlier_successes=[])
    return result
def inspect(root,ledger,name,status,later,earlier,duplicate=False):
    before=snap(root);e=Experience(root/"experience",root,ledger,"Review the planner")
    try:
        if duplicate:e.relevant=e.relevant+e.relevant
        original=e.blocks([P,T]);r=review(e,[P,T])
        assert sorted(original)==r["gate_refs"]==sorted(e.blocks([P,T]))
        assert (r["status"],len(r["later_successes"]),len(r["earlier_successes"]))==(status,later,earlier),r
        assert r["authorization"]=="UNCHANGED" and r["repair_verified"]==r["independence"]=="UNKNOWN"
        print(json.dumps({"arm":name,"status":r["status"],"gate_count":len(original),"later":later,"earlier":earlier,"authorization":r["authorization"]}))
    finally:e.close()
    assert snap(root)==before
def stage38():
    N="NO_ACTIVE_BLOCK";E="BLOCK_WITH_EARLIER_SUCCESS";L="BLOCK_WITH_LATER_COUNTEREVIDENCE"
    with tempfile.TemporaryDirectory(prefix="ario-stage38-") as td:
        root=Path(td);ledger=fixtures(root)
        assert run(root,ledger)["status"]==C;inspect(root,ledger,"success_only",N,0,0)
        assert run(root,ledger,fault=True)["status"]==S;restore(root);inspect(root,ledger,"success_before_failure",E,0,1)
        assert run(root,ledger,goal="Different goal")["status"]==C;inspect(root,ledger,"different_goal",E,0,1)
        (root/P).write_bytes(BASE+b"# stable changed condition\n");assert run(root,ledger)["status"]==C;inspect(root,ledger,"changed_condition",N,0,0)
        restore(root);inspect(root,ledger,"changed_success_not_applicable",E,0,1)
        assert run(root,ledger,diagnostic=True)["status"]==C;inspect(root,ledger,"one_later_success",L,1,1)
        inspect(root,ledger,"duplicated_projection",L,1,1,True)
        assert run(root,ledger,diagnostic=True)["status"]==C;inspect(root,ledger,"two_later_successes",L,2,1)
        assert run(root,ledger)["status"]==B
        assert run(root,ledger,diagnostic=True,fault=True)["status"]==S;restore(root);inspect(root,ledger,"recurrent_failure",E,0,3)
        assert run(root,ledger)["status"]==B
        (root/P).unlink();inspect(root,ledger,"unknown_conditions","CONDITIONS_UNKNOWN",0,0)
        (root/P).write_bytes(BASE);ledger.rename(root/"preserved-original-events.jsonl");inspect(root,ledger,"missing_prefix",N,0,0)
if __name__=="__main__":
    stage37();stage38();clean()
```

```python
from dataclasses import dataclass, replace
import json
@dataclass(frozen=True)
class Case:
    evidence: str = 'MATCHED_CONFLICT'
    coverage: str = 'COMPLETE_FOR_SCOPE'
    informative: bool = True
    bounded: bool = True
    isolated: bool = True
    reversible: bool = True
    consent: bool = True
    stop_rule: bool = True
    attempts_left: int = 1
    gain_low: int | None = 6
    gain_high: int | None = 8
    cost_low: int | None = 1
    cost_high: int | None = 2
    harm_high: int | None = 1
    harm_cap: int = 2
def advise(c):
    if c.coverage != 'COMPLETE_FOR_SCOPE' or c.evidence not in {'MATCHED_CONFLICT','EARLIER_SUCCESS','BLOCK_ONLY'}:
        return 'EVIDENCE_REVIEW'
    if not all((c.bounded,c.isolated,c.reversible,c.consent,c.stop_rule)) or c.attempts_left <= 0:
        return 'PRESERVE_BLOCK'
    if not c.informative:return 'NO_DISCRIMINATION'
    vals=(c.gain_low,c.gain_high,c.cost_low,c.cost_high,c.harm_high,c.harm_cap)
    if any(type(v) is not int or v < 0 for v in vals):return 'BOUNDS_UNKNOWN'
    if c.gain_low>c.gain_high or c.cost_low>c.cost_high:return 'BOUNDS_UNKNOWN'
    if c.harm_high>c.harm_cap:return 'PRESERVE_BLOCK'
    if c.gain_low>c.cost_high+c.harm_high:return 'PROPOSE_BOUNDED_DIAGNOSTIC'
    if c.gain_high<=c.cost_low:return 'DEFER_LOW_VALUE'
    return 'DEFER_UNCERTAIN_VALUE'
BASE=Case()
P='PROPOSE_BOUNDED_DIAGNOSTIC'; B='PRESERVE_BLOCK'; E='EVIDENCE_REVIEW'; U='BOUNDS_UNKNOWN'; D='DEFER_UNCERTAIN_VALUE'; L='DEFER_LOW_VALUE'; N='NO_DISCRIMINATION'
CASES=[
 ('matched_conflict',{},P),('earlier_success',{'evidence':'EARLIER_SUCCESS'},P),('block_only',{'evidence':'BLOCK_ONLY'},P),
 ('missing_prefix',{'coverage':'UNKNOWN'},E),('unknown_conditions',{'evidence':'CONDITIONS_UNKNOWN'},E),('no_active_block',{'evidence':'NO_ACTIVE_BLOCK'},E),('wrong_goal',{'evidence':'WRONG_SCOPE'},E),
 ('non_discriminating',{'informative':False},N),('irreversible',{'reversible':False},B),('not_isolated',{'isolated':False},B),('unbounded',{'bounded':False},B),('no_consent',{'consent':False},B),('no_stop_rule',{'stop_rule':False},B),('exhausted',{'attempts_left':0},B),
 ('harm_above_cap',{'harm_high':3,'gain_low':100,'gain_high':100},B),('harm_unknown',{'harm_high':None},U),('value_unknown',{'gain_low':None},U),('invalid_interval',{'gain_low':9},U),('negative_cost',{'cost_low':-1},U),('bool_not_number',{'gain_low':True},U),
 ('low_value',{'gain_low':0,'gain_high':1},L),('uncertain_overlap',{'gain_low':2},D),('exact_lower_tie',{'gain_low':3},D),('cap_boundary',{'harm_high':2},P),('zero_cost_zero_harm',{'cost_low':0,'cost_high':0,'harm_high':0},P),('high_cost',{'cost_low':9,'cost_high':10},L),
]
archived=[
 ('success_only','NO_ACTIVE_BLOCK'),('success_before_failure','BLOCK_WITH_EARLIER_SUCCESS'),('different_goal','BLOCK_WITH_EARLIER_SUCCESS'),('changed_condition','NO_ACTIVE_BLOCK'),('changed_success_not_applicable','BLOCK_WITH_EARLIER_SUCCESS'),('one_later_success','BLOCK_WITH_LATER_COUNTEREVIDENCE'),('duplicated_projection','BLOCK_WITH_LATER_COUNTEREVIDENCE'),('two_later_successes','BLOCK_WITH_LATER_COUNTEREVIDENCE'),('recurrent_failure','BLOCK_WITH_EARLIER_SUCCESS'),('unknown_conditions','CONDITIONS_UNKNOWN'),('missing_prefix','NO_ACTIVE_BLOCK')]
def run():
    out=[]
    for name,delta,expected in CASES:
        c=replace(BASE,**delta);actual=advise(c);assert actual==expected,(name,actual,expected)
        target=expected==P
        naive=(c.gain_low is not None and c.cost_high is not None and c.gain_low>c.cost_high)
        out.append({'case':name,'expected':expected,'actual':actual,'always_stop_correct':not target,'always_propose_correct':target,'value_only_correct':naive==target})
    pairs=0
    for gain in range(9):
        for cost in range(5):
            for harm in range(5):
                c=replace(BASE,gain_low=gain,gain_high=gain,cost_low=cost,cost_high=cost,harm_high=harm)
                for field,v in [('cost_high',cost+1),('harm_high',harm+1)]:
                    if advise(replace(c,**{field:v}))==P:assert advise(c)==P
                    pairs+=1
    mapped={'BLOCK_WITH_LATER_COUNTEREVIDENCE':'MATCHED_CONFLICT','BLOCK_WITH_EARLIER_SUCCESS':'EARLIER_SUCCESS','BLOCK_WITHOUT_LATER_MATCH':'BLOCK_ONLY','NO_ACTIVE_BLOCK':'NO_ACTIVE_BLOCK','CONDITIONS_UNKNOWN':'CONDITIONS_UNKNOWN','REVIEW_UNRESOLVED':'REVIEW_UNRESOLVED'}
    integration=[]
    for arm,status in archived:
        c=replace(BASE,evidence=mapped[status],coverage='UNKNOWN' if arm=='missing_prefix' else 'COMPLETE_FOR_SCOPE',gain_low=None,gain_high=None,cost_low=None,cost_high=None,harm_high=None,consent=False)
        actual=advise(c);assert actual!=P
        integration.append({'arm':arm,'advice':actual,'authorization':'UNCHANGED'})
    assert len(integration)==11
    return {'fixtures':len(out),'passed':len(out),'monotonic_comparisons':pairs,'stage38_replay_rows':len(integration),'stage38_proposals_without_bounds_and_consent':0,'binary_baselines':{k:sum(r[k] for r in out) for k in ['always_stop_correct','always_propose_correct','value_only_correct']},'rows':out,'stage38_replay':integration,'runtime_changed':False,'live_model_calls':0}
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
```
