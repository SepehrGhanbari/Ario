"""Reproduce the v0.30 collective discovery synthetic control."""
import json
from discovery_fixtures_v30 import run

def main():
    agenda,revision=run()
    r=revision["record"]
    n=r["new_negotiation"]["record"]
    selected=n["selected"]
    summary={
      "schema":"ARIO_208_COLLECTIVE_DISCOVERY_RESULT_V2",
      "baseline_status":agenda["record"]["baseline_negotiation"]["record"]["status"],
      "baseline_candidate_count":agenda["record"]["baseline_negotiation"]["record"]["candidate_count"],
      "question_count":len(agenda["record"]["questions"]),
      "assumption_count":len(agenda["record"]["assumptions"]),
      "answered_questions":len(r["question_coverage"]["answered_ids"]),
      "new_features":r["new_features"],
      "new_need_ids":sorted(x["need_id"] for x in r["need_history"] if x["before"] is None),
      "capability_ids":sorted(x["id"] for x in r["capability_registry"]),
      "candidate_count":n["candidate_count"],
      "selected_config":selected["config"] if selected else None,
      "selected_capabilities":selected["selected_capabilities"] if selected else [],
      "party_satisfaction":{k:v["satisfaction"] for k,v in selected["parties"].items()} if selected else {},
      "effective_cost":selected["cost"] if selected else None,
      "prior_future_feasible_under_new_conditions":r["prior_future_under_new_conditions"]["feasible_for_all"] if r["prior_future_under_new_conditions"] else None,
      "selected_capability_combination_not_preproposed":r["selected_capability_combination_not_preproposed"],
      "negotiation_status":n["status"],
      "discovery_status":r["status"],
      "action_authorized":r["action_authorized"],
      "agreement_or_consent":r["agreement_or_consent"]
    }
    print(json.dumps(summary,indent=2,sort_keys=True))

if __name__=="__main__":main()
