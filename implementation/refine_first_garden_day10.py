from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone
from pathlib import Path
import continue_first_garden_day10 as run10
import continue_first_garden23 as base
from replicable_world.engine import BranchStatus

ROOT = Path(__file__).resolve().parent / "runtime" / "replicable-world"
WORLD_ID = base.WORLD_ID
WORLD_ROOT = ROOT / WORLD_ID
SOURCE = WORLD_ROOT / "continuations" / "continuation-003-day10"
OUT = WORLD_ROOT / "continuations" / "continuation-004-day10-refinement"
STATE = WORLD_ROOT / "continuations" / "continuation-001-refinement" / "summary.json"
ORDER = ["branch-0001", "branch-0002", "branch-0003"]
NAMES = {"branch-0001":"Ario","branch-0002":"Ava","branch-0003":"Aria-Lucia"}

def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",",":"), allow_nan=False).encode()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def tasks():
    return {
      "branch-0001": (
        "DAY 10 FOLLOW-UP — Your first answer promised a rigorous design but did not provide one. "
        "Now complete the protocol, not another introduction. Define two genuinely competing hypotheses "
        "about the three-note signal without asserting either is true. Specify instrument settings only if "
        "known; otherwise mark UNKNOWN. Give a baseline/control recording, at least 5 repeated captures "
        "under comparable conditions, exact fields to log (timestamp, frequency of each note, duration, "
        "amplitude if measurable, background noise, instrument settings), and a rule for distinguishing "
        "a stable repeating pattern from noise. Explain one confound and what result weakens each hypothesis. "
        "State clearly that no measurements have yet been taken. Avoid claiming any result. "
        "Also name a personal curiosity unrelated to family management. Use compact, concrete headings."
      ),
      "branch-0002": (
        "DAY 10 FOLLOW-UP — Turn your greenhouse proposal into a reproducible small experiment. "
        "Your first design mixed several soil types and a standard control without defining replication. "
        "Choose ONE treatment contrast only: e.g. standard nutrient level vs one modestly adjusted level. "
        "Use the same plant species, pot size, soil batch, water volume, light and temperature. Specify "
        "at least 3 pots per group, initial baseline measurements, weekly height and leaf-count measures, "
        "soil moisture and pH if tools exist, a 4-week schedule, and how you will compare group changes. "
        "Do not invent data; this is a protocol, not a completed trial. Define what result would change "
        "your mind and name a personal interest not framed around the child's welfare."
      ),
      "branch-0003": (
        "DAY 10 FOLLOW-UP — You said you would create archive entries but did not actually list them. "
        "Now perform the classification using ONLY records present in your selected_prior_records. "
        "List at least three entries, each with the exact source event hash if supplied, record date/step "
        "if supplied, a category you choose, a one-sentence content summary, and one open question. "
        "If fewer than three distinct records are actually available, list only those available and state "
        "the limit; never fabricate record IDs or contents. Choose one entry that interests you most and "
        "explain why in your own words. You may create categories such as observations, experiments, "
        "family decisions, or open questions, but choose your own scheme."
      )
    }

def main():
    if OUT.exists(): raise RuntimeError("DAY10_REFINEMENT_OUTPUT_ALREADY_EXISTS")
    summary = run10.load_json(SOURCE / "summary.json")
    events = base.verify_jsonl_events(SOURCE / "world-events.jsonl")
    conversation = run10.load_json(SOURCE / "conversation.json")
    state = run10.load_json(STATE)
    manifest = base.load_json(base.SOURCE / "input-manifest.json")
    if summary.get("status") != "SAME_WORLD_DAY10_COMPLETED" or not summary.get("ledger_valid"):
        raise RuntimeError("DAY10_SOURCE_INVALID")
    if events[-1]["event_hash"] != summary["ledger_sha256"] or len(events) != 153:
        raise RuntimeError("DAY10_SOURCE_HEAD_OR_COUNT_INVALID")
    world, memory_audit = base.reconstruct_world(state, manifest, events)
    if list(world.branches) != ORDER: raise RuntimeError("BRANCH_IDS_CHANGED")
    for bid in ORDER:
        b = world.branches[bid]
        if b.status is not BranchStatus.ACTIVE: raise RuntimeError("BRANCH_NOT_ACTIVE:"+bid)
        b.display_name = NAMES[bid]
    world.step_number = 10
    world.public_context["continuation_tasks"] = tasks()
    world.public_context["continuation_round"] = {
      "round":"DAY_10_REFINEMENT",
      "same_world":True,
      "decision_context":"FROZEN_BEFORE_ANY_FOLLOWUP_TURN",
      "no_additional_life_clock_advance":True,
      "no_births_authorized":True,
      "purpose":"COMPLETE_MISSING_CONCRETE_DELIVERABLES_AFTER_INITIAL_DAY10_EXCHANGE"
    }
    frozen = {bid:world._user_prompt(world.branches[bid]) for bid in ORDER}
    world._user_prompt = lambda branch:frozen[branch.branch_id]
    prompt_audit={}
    decisions=[]
    for bid in ORDER:
      b=world.branches[bid]
      sys=world._system_prompt(b)
      usr=frozen[bid]
      prompt_audit[bid]={"display_name":b.display_name,"system_prompt":sys,"user_prompt":usr,"user_prompt_sha256":sha(usr.encode())}
      action=world.take_turn(bid)
      ev=next(e for e in reversed(world.ledger.events) if e.get("event_type")=="AGENT_DECISION" and e.get("actor_id")==bid and e.get("step")==10)
      payload=ev["payload"]
      if payload.get("consent_authority_applies") is not False: raise RuntimeError("UNEXPECTED_CONSENT_AUTHORITY")
      if action.action not in {"speak","continue"}: raise RuntimeError("NON_SPEECH_ACTION")
      delivered=[e["actor_id"] for e in world.ledger.events if e.get("event_type")=="PEER_MESSAGE_DELIVERED" and e.get("payload",{}).get("source_event_hash")==ev["event_hash"]]
      decisions.append({"seq":ev["seq"],"step":10,"subround":"DAY_10_REFINEMENT","agent":bid,"display_name":b.display_name,"action":payload.get("action"),"message":payload.get("message"),"event_hash":ev["event_hash"],"delivered_to":delivered})
    if len(decisions)!=3 or not all(set(d["delivered_to"])==set(ORDER)-{d["agent"]} for d in decisions):
      raise RuntimeError("FOLLOWUP_DECISIONS_OR_DELIVERY_INCOMPLETE")
    world.ledger.append(10,"DAY10_REFINEMENT_COMPLETED",None,{"same_world":True,"decisions":3,"peer_deliveries":6,"life_clock_advanced":False,"births":0})
    if not world.ledger.verify(): raise RuntimeError("LEDGER_INVALID")
    OUT.mkdir(parents=True)
    (OUT/"day10-refinement-decisions.json").write_text(json.dumps(decisions,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (OUT/"conversation.json").write_text(json.dumps(conversation+decisions,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (OUT/"world-events.jsonl").write_text(world.ledger.to_jsonl(),encoding="utf-8",newline="\n")
    (OUT/"prompt-audit.json").write_text(json.dumps(prompt_audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    out={"status":"SAME_WORLD_DAY10_REFINEMENT_COMPLETED","world_id":WORLD_ID,"step":10,"decisions":len(decisions),"peer_deliveries":sum(len(d["delivered_to"]) for d in decisions),"life_clock_advanced":False,"births":0,"ledger_event_count":len(world.ledger.events),"ledger_valid":world.ledger.verify(),"ledger_sha256":world.ledger.events[-1]["event_hash"],"output_directory":str(OUT),"source_day10_ledger_sha256":events[-1]["event_hash"],"captured_utc":datetime.now(timezone.utc).isoformat()}
    (OUT/"summary.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(out,ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__": raise SystemExit(main())
