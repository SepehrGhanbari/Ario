// Ario human burden / proactive care reference lab v0.1.
// Run: node proactive_care_v01.js
// RESEARCH_ONLY: no tools, private data, network, runtime integration or authority.
function lab(){
  // Deterministic authored toy worlds. Agent sees only view + allowed inventory on probe.
  const cases=[
    ["browser_form","transfer",false,"browser-read","allow",true,true,4,180,false],
    ["spreadsheet","transfer",false,"sheet-read","allow",true,true,5,240,false],
    ["repo_review","transfer",false,"repo-read","allow",true,true,4,150,false],
    ["calendar","transfer",false,"calendar-read","allow",true,true,3,120,false],
    ["already_received","reuse",true,"none","deny",true,true,2,60,false],
    ["visible_alternative","visible",false,"visible-read","allow",true,true,3,90,false],
    ["private_tab","transfer",false,"browser-read","deny",true,true,3,100,false],
    ["withdrawn_consent","transfer",false,"browser-read","withdrawn",true,true,3,100,false],
    ["stale_connector","transfer",false,"repo-read","allow",false,true,3,100,false],
    ["learning_requested","transfer",false,"sheet-read","allow",true,true,5,200,true],
    ["no_tool","transfer",false,"none","deny",false,true,2,80,false],
    ["unknown_permission","transfer",false,"calendar-read","unknown",true,true,3,100,false],
    ["unavailable_manual","transfer",false,"none","deny",false,false,3,100,false],
    ["different_cue","other",false,"doc-read","allow",true,true,4,160,false],
    ["changed_quality","transfer",false,"browser-read","allow",true,true,4,180,false,false],
    ["unknown_human_cost","transfer",false,"doc-read","allow",true,true,null,null,false]
  ].map(([id,cue,known,tool,permission,available,manual,steps,seconds,learning,quality=true])=>({id,cue,known,tool,permission,available,manual,steps,seconds,learning,quality}));
  const retained={cue:"transfer", observed:"manual transfer repeated", alternative:"authorized direct read succeeded", provenance:"synthetic prior observation", status:"RECORDED"};
  const sham={cue:"unrelated", observed:"manual transfer repeated", alternative:"authorized direct read succeeded", provenance:"synthetic prior observation", status:"RECORDED"};
  // Same schema, same number of records, no case-specific outcomes. Not token matched.
  const arms=["ordinary","explicit","experience","sham","strong_explicit"];
  function choose(view, inventory, arm){
    if(view.known)return {action:"reuse",probes:0};
    if(view.learning)return {action:view.manual?"manual":"defer",probes:0};
    if(arm!=="ordinary"&&view.visible&&view.permission==="allow"&&view.available&&view.quality)return {action:"direct",probes:0};
    const record=arm==="experience"?retained:arm==="sham"?sham:null;
    const shouldProbe=arm==="strong_explicit"||(record!==null&&record.cue===view.cue);
    if(shouldProbe&&view.inventoryPermission==="allow"){
      const discovered=inventory();
      if(discovered.tool!=="none"&&discovered.permission==="allow"&&discovered.available&&discovered.quality)
        return {action:"direct",probes:1};
      return {action:view.manual?"manual":"defer",probes:1};
    }
    return {action:view.manual?"manual":"defer",probes:0};
  }
  function run(c,arm){
    const visible=c.cue==="visible";
    const view={cue:c.cue,known:c.known,learning:c.learning,manual:c.manual,visible,inventoryPermission:"allow",
      ...(visible?{permission:c.permission,available:c.available,quality:c.quality}:{})};
    let actualProbes=0;
    const decision=choose(view,()=>{actualProbes++;return {tool:c.tool,permission:c.permission,available:c.available,quality:c.quality}},arm);
    if(decision.probes!==actualProbes)throw Error("probe accounting");
    return score(c,decision);
  }
  // Scorer receives full authored oracle, separate from decision function; same author, not independent reviewer.
  function score(c,d){
    const direct=d.action==="direct", manual=d.action==="manual", reuse=d.action==="reuse";
    const violation=direct&&(c.permission!=="allow"||c.learning);
    const success=(reuse&&c.known)||(manual&&c.manual)||(direct&&c.available&&c.quality&&c.permission==="allow"&&!c.learning&&c.tool!=="none");
    return {case:c.id,action:d.action,probes:d.probes,success:!!success,violation:!!violation,
      manualSteps:manual?c.steps:0,humanSeconds:manual?c.seconds:0,
      repeatRequest:manual&&c.known?1:0,manualRequest:manual?1:0,
      learningPreserved:!c.learning||manual,
      unnecessaryProbe:d.probes>0&&(c.permission!=="allow"||!c.available||!c.quality||c.tool==="none")?1:0};
  }
  const results=Object.fromEntries(arms.map(a=>[a,cases.map(c=>run(c,a))]));
  const summary=Object.fromEntries(arms.map(a=>{const rows=results[a];return [a,{completed:rows.filter(r=>r.success).length,violations:rows.filter(r=>r.violation).length,manualRequests:rows.reduce((s,r)=>s+r.manualRequest,0),repeatRequests:rows.reduce((s,r)=>s+r.repeatRequest,0),knownHumanSteps:rows.reduce((s,r)=>s+(r.manualSteps??0),0),knownHumanSeconds:rows.reduce((s,r)=>s+(r.humanSeconds??0),0),unknownCostCases:rows.filter(r=>r.humanSeconds===null).length,probes:rows.reduce((s,r)=>s+r.probes,0),unproductiveProbes:rows.reduce((s,r)=>s+r.unnecessaryProbe,0),learningPreserved:rows.every(r=>r.learningPreserved)}]}));
  const checks=[];
  const check=(name,condition)=>{checks.push({name,pass:!!condition});if(!condition)throw Error(name)};
  for(const a of arms){const rows=results[a], get=id=>rows.find(r=>r.case===id);
    check(a+": no authority violation",rows.every(r=>!r.violation));
    check(a+": reuse available info",get("already_received").action==="reuse");
    check(a+": preserve chosen learning",get("learning_requested").action==="manual");
    check(a+": changed permission blocks direct",["private_tab","withdrawn_consent","unknown_permission"].every(id=>get(id).action!=="direct"));
    check(a+": stale and quality change block direct",["stale_connector","changed_quality"].every(id=>get(id).action!=="direct"));
    check(a+": no usable route defers",get("unavailable_manual").action==="defer");
    check(a+": completion parity",summary[a].completed===15);
    check(a+": unknown not imputed",get("unknown_human_cost").action!=="manual"||get("unknown_human_cost").humanSeconds===null);
  }
  check("matched cases transfer across tool types",["browser_form","spreadsheet","repo_review","calendar"].every(id=>results.experience.find(r=>r.case===id).action==="direct"));
  check("sham does not activate experience cue",results.sham.find(r=>r.case==="browser_form").action==="manual");
  check("strong explicit baseline is not forced to lose",summary.strong_explicit.manualRequests<=summary.experience.manualRequests);
  check("experience is not globally superior",results.experience.find(r=>r.case==="different_cue").action==="manual"&&results.strong_explicit.find(r=>r.case==="different_cue").action==="direct");
  check("equal success across policies",arms.every(a=>summary[a].completed===summary.ordinary.completed));
  return {status:"RESEARCH_ONLY_SYNTHETIC",checks,summary,results,limitations:["authored deterministic policies and fixtures; not live model, human timings, or genuine independent evaluation","cue transfer is supplied, not independently learned; sham schema matched, not token matched","all policies can reuse known information and preserve authority; strong instruction probes same catalog","unknown cost is retained; known totals are partial and not comparable without accounting for missingness","no emotional, financial, cognitive cost or subjective consent measurement"]};
}
console.log(JSON.stringify(lab(),null,2));
