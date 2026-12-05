"""v0.62: symbolic composition and separately declared interpretations."""
from copy import deepcopy
from noninstrumental_value_v61 import evaluate as preference_probe
from preference_evolution_v35 import assess as history_assess
from predictive_revision import digest
from method_audit_v34 import require

SCHEMA="ARIO_208_ART_INTERPRETATION_V1"
def wrap(r):return {"record":r,"sha256":digest(r)}
def text(x):return type(x) is str and 0<len(x.strip())<=300
def signature(seq):
    names={}
    return tuple(names.setdefault(x,len(names)) for x in seq)

def freeze(parent,pin,result,rh,archive,selection,creator_intent,readers):
    r=result["record"];p=parent["record"]
    require(rh==result["sha256"]==digest(r) and preference_probe(parent,pin,r["histories"])==result,"prior probe replay mismatch")
    require(p["kind"]=="beauty","need declared beauty probe")
    require(type(archive) is list and 2<=len(archive)<=8,"archive bound")
    refs=set(p["used_refs"])
    for hs in r["histories"].values():
        for h in hs.values():refs.update(e["event"]["source_ref"] for e in h["record"]["events"])
    works={}
    for a in archive:
        require(type(a) is dict and set(a)=={"id","tokens","source_ref"} and text(a["id"]) and a["id"] not in works
                and text(a["source_ref"]) and a["source_ref"] not in refs and type(a["tokens"]) is list
                and len(a["tokens"])==6 and all(text(t) for t in a["tokens"]),"bad source work")
        refs.add(a["source_ref"]);works[a["id"]]=a["tokens"]
    require(type(selection) is list and len(selection)==2 and all(type(s) is dict and
            set(s)=={"work","half"} and s["work"] in works and type(s["half"]) is int and s["half"] in (0,1)
            for s in selection) and selection[0]["work"]!=selection[1]["work"],"need distinct source works")
    tokens=[t for s in selection for t in works[s["work"]][3*s["half"]:3*s["half"]+3]]
    sig=signature(tokens)
    exact=[k for k,v in works.items() if tokens==v]
    renamed=[k for k,v in works.items() if signature(v)==sig]
    classification="EXACT_ARCHIVE_MATCH" if exact else "RENAMED_STRUCTURE_MATCH" if renamed else "CROSS_SOURCE_COMPOSITION_NEW_TO_ARCHIVE"
    require(type(creator_intent) is dict and set(creator_intent)=={"statement","source_ref"} and
            text(creator_intent["statement"]) and text(creator_intent["source_ref"]) and creator_intent["source_ref"] not in refs,"bad creator statement")
    refs.add(creator_intent["source_ref"])
    require(type(readers) is list and 2<=len(readers)<=8 and all(text(w) for w in readers) and len(set(readers))==len(readers),"bad reader roster")
    rename={t:"renamed:"+str(i) for i,t in enumerate(sorted(set(tokens)))}
    perturb=tokens[:];perturb[1],perturb[4]=perturb[4],perturb[1]
    artifacts={"candidate":tokens,"renamed":[rename[t] for t in tokens],"perturbed":perturb}
    artifacts.update({"source:"+k:v for k,v in works.items()})
    return wrap({"schema":SCHEMA,"parent_sha256":pin,"parent_result_sha256":rh,"archive":deepcopy(archive),
                 "selection":deepcopy(selection),"creator_intent":deepcopy(creator_intent),"readers":sorted(readers),
                 "artifacts":artifacts,"classification":classification,"exact_matches":exact,"structural_matches":renamed,
                 "perturbation_changes_signature":signature(perturb)!=sig,"used_refs":sorted(refs),
                 "parent_value_status":{k:v["status"] for k,v in r["reports"].items()},
                 "unrepresented":p["unrepresented"],"action_authorized":False})

def proposition(plan,reader,interpretation,artifact,phase):
    p=plan["record"]
    require(reader in p["readers"] and artifact in p["artifacts"] and phase in ("blind","revealed"),"bad scope")
    return {"plan_sha256":plan["sha256"],"reader":reader,"interpretation":interpretation,"artifact":artifact,
            "tokens":p["artifacts"][artifact],"phase":phase,"creator_intent":None if phase=="blind" else p["creator_intent"]["statement"],
            "meaning":"ENDORSE_THIS_READING_NOT_OBJECTIVE_TRUTH"}

def evaluate(parent,pin,result,rh,plan,ph,interpretations):
    p=plan["record"]
    require(ph==plan["sha256"]==digest(p) and freeze(parent,pin,result,rh,p["archive"],p["selection"],
            p["creator_intent"],p["readers"])==plan,"plan replay mismatch")
    require(type(interpretations) is dict and set(interpretations)<=set(p["readers"]),"bad reader roster")
    refs=set(p["used_refs"]);reports={}
    for who in p["readers"]:
        if who not in interpretations:
            reports[who]={"status":"MISSING_READER","statement":None};continue
        z=interpretations[who]
        require(type(z) is dict and set(z)=={"statement","anchors","histories","source_ref"} and text(z["statement"])
                and text(z["source_ref"]) and z["source_ref"] not in refs,"bad interpretation")
        refs.add(z["source_ref"]);anchors=z["anchors"]
        require(type(anchors) is list and 1<=len(anchors)<=8,"anchor bound")
        seen=set()
        for a in anchors:
            require(type(a) is dict and set(a)=={"left","right","relation"} and type(a["left"]) is int and
                    type(a["right"]) is int and 0<=a["left"]<a["right"]<6 and a["relation"] in ("same","different"),"bad anchor")
            k=(a["left"],a["right"]);require(k not in seen,"duplicate anchor");seen.add(k)
        def grounded(tokens):
            return all((tokens[a["left"]]==tokens[a["right"]])==(a["relation"]=="same") for a in anchors)
        interp={"statement":z["statement"],"anchors":anchors,"source_ref":z["source_ref"]}
        expected={(k,"blind") for k in p["artifacts"]}|{("candidate","revealed")}
        hs=z["histories"]
        require(type(hs) is dict and set(hs)<={k+":"+phase for k,phase in expected},"bad history roster")
        readings={}
        for k,phase in sorted(expected):
            key=k+":"+phase;state="MISSING";label=None
            if key in hs:
                h=hs[key];a=history_assess(h,h["sha256"])["record"]
                require(a["party"]==who and a["subject"]=="art:"+key and
                        a["proposition_sha256"]==digest(proposition(plan,who,interp,k,phase)),"history scope mismatch")
                for e in h["record"]["events"]:
                    ref=e["event"]["source_ref"];require(ref not in refs,"reused reference");refs.add(ref)
                last=a["latest_declaration"]
                if last and a["fresh_declaration"]:
                    state=last["endorsement"]
                    if a["pressure_status"]=="NO_CURRENT_PRESSURE_REPORTED" and not a["pressure_report_ids"] and last["setting"]=="private":
                        if state=="endorsed":label=1
                        elif state=="not_endorsed":label=0
            readings[key]={"declaration":state,"label":label,"anchors_match":grounded(p["artifacts"][k])}
        candidate=readings["candidate:blind"];renamed=readings["renamed:blind"]
        controls=[v for k,v in readings.items() if k.startswith("source:") or k=="perturbed:blind"]
        complete=all(v["label"] is not None for v in readings.values())
        status=("UNRESOLVED_COVERAGE" if not complete or p["unrepresented"] else
                "CANDIDATE_READING_NOT_ENDORSED" if candidate["label"]!=1 else
                "DECLARED_ANCHORS_NOT_MATCHED" if not candidate["anchors_match"] else
                "READING_NOT_RENAME_STABLE" if renamed["label"]!=1 else
                "READING_ALSO_ENDORSED_FOR_CONTROL" if any(v["label"]==1 for v in controls) else
                "PERTURBATION_NOT_DISTINCT" if not p["perturbation_changes_signature"] else
                "CANDIDATE_SPECIFIC_DECLARED_READING")
        reports[who]={"statement":z["statement"],"anchors":deepcopy(anchors),"readings":readings,"status":status,
                      "changed_after_intent_disclosure":None if candidate["label"] is None or readings["candidate:revealed"]["label"] is None
                      else candidate["label"]!=readings["candidate:revealed"]["label"]}
    supported=[x["statement"].strip().casefold() for x in reports.values() if x["status"]=="CANDIDATE_SPECIFIC_DECLARED_READING"]
    return wrap({"schema":"ARIO_208_ART_INTERPRETATION_RESULT_V1","plan_sha256":ph,
                 "interpretations":deepcopy(interpretations),"reports":reports,
                 "distinct_supported_statement_count":len(set(supported)),"creator_agreement_required":False,
                 "semantic_distinctness":"NOT_ESTABLISHED","artistic_novelty":"RELATIVE_TO_DECLARED_ARCHIVE_ONLY",
                 "beauty_or_subjective_meaning":"NOT_ESTABLISHED","blindness":"CALLER_DECLARED_NOT_AUTHENTICATED",
                 "action_authorized":False})
