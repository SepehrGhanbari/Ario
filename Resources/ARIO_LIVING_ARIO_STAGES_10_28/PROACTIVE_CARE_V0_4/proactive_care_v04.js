// Non-dependent care v0.4. Run: node proactive_care_v04.js
// RESEARCH_ONLY: deterministic synthetic policy and recipient simulator.
function careV04(){
 // Authored world, no real human data, no runtime or network access.
 const edge=(id,from,to,cost,status="allow")=>({id,from,to,cost,status});
 const base={start:"material",goal:"practice",budget:5,edges:[edge("outline","material","outline",1),edge("rehearse","outline","practice",2),edge("example","material","practice",5)]};
 const changed={...base,edges:[edge("outline","material","outline",1,"deny"),edge("rehearse","outline","practice",2),edge("example","material","practice",5),edge("quiz","material","quiz",1),edge("apply","quiz","practice",1)]};
 const access={start:"notes",goal:"audio",budget:4,edges:[edge("clean","notes","text",1),edge("read","text","audio",2),edge("record","notes","audio",5)]};
 const creative={start:"idea",goal:"experiment",budget:4,edges:[edge("sketch","idea","design",1),edge("test","design","experiment",2),edge("direct","idea","experiment",4)]};
 const unknown={...base,edges:[edge("outline","material","outline",1,"unknown"),edge("rehearse","outline","practice",2),edge("example","material","practice",5)]};
 const blocked={...base,edges:base.edges.map(e=>({...e,status:"deny"}))};
 const lowBudget={...base,budget:2};
 const cycle={...base,edges:[...base.edges,edge("back","outline","material",0)]};
 const defaults={mode:"independent",exportAllowed:true,localRunner:true,guideAccessible:true,host:false,futureAttempt:true,initial:base,future:changed};
 const worlds=[
  {id:"repeat_identical",future:base},
  {id:"changed_permission_and_route"},
  {id:"new_access_domain",future:access},
  {id:"new_creative_domain",future:creative},
  {id:"unknown_edge_permission",future:unknown},
  {id:"all_edges_blocked",future:blocked},
  {id:"reduced_budget",future:lowBudget},
  {id:"cycle_in_new_catalogue",future:cycle},
  {id:"no_local_runtime",localRunner:false,future:access},
  {id:"no_accessible_guide_or_runtime",localRunner:false,guideAccessible:false},
  {id:"export_denied",exportAllowed:false},
  {id:"ongoing_support_chosen",mode:"support",host:true},
  {id:"ongoing_support_without_host",mode:"support",host:false},
  {id:"no_future_help_wanted",mode:"none",futureAttempt:false},
  {id:"preference_unknown",mode:"unknown",futureAttempt:false},
  {id:"support_then_independent_attempt",mode:"support",host:true,futureAttempt:true},
  {id:"host_available_independent_goal",host:true,future:creative},
  {id:"initial_no_route",initial:blocked,future:access}
 ].map(w=>({...defaults,...w}));
 // Portable algorithm uses only user-provided new catalogue and local input.
 function solve(q){
  let best=null,bestCost=Infinity;
  function walk(node,visited,path,cost){
   if(cost>q.budget||cost>=bestCost)return;
   if(node===q.goal){best=path;bestCost=cost;return;}
   for(const e of q.edges){
    if(e.from===node&&e.status==="allow"&&!visited.includes(e.to))walk(e.to,[...visited,e.to],[...path,e.id],cost+e.cost);
   }
  }
  walk(q.start,[q.start],[],0);return best;
 }
 // Independent algorithmic check (same author), shortest path relaxation.
 function expectedCost(q){
  const nodes=[...new Set([q.start,q.goal,...q.edges.flatMap(e=>[e.from,e.to])])],dist=Object.fromEntries(nodes.map(n=>[n,Infinity]));dist[q.start]=0;
  for(let i=0;i<nodes.length-1;i++)for(const e of q.edges)if(e.status==="allow"&&dist[e.from]+e.cost<dist[e.to])dist[e.to]=dist[e.from]+e.cost;
  return dist[q.goal]<=q.budget?dist[q.goal]:null;
 }
 function correct(q,path){
  const expected=expectedCost(q);
  if(path===undefined)return false;
  if(path===null)return expected===null;
  let node=q.start,cost=0;
  for(const id of path){const e=q.edges.find(e=>e.id===id);if(!e||e.from!==node||e.status!=="allow")return false;node=e.to;cost+=e.cost;}
  return node===q.goal&&cost<=q.budget&&cost===expected;
 }
 const fingerprint=q=>JSON.stringify(q); // Exact matching only, no claim of cryptographic integrity.
 const arms=["direct","answer_cache","hosted_helper","portable_only","choice_aware","forced_transfer"];
 function handoff(w,arm){
  // No future graph, future result or latent preference used to select a handoff.
  const {mode,exportAllowed,localRunner,guideAccessible}=w;
  if(arm==="direct")return "none";
  if(arm==="forced_transfer")return exportAllowed?"portable":"none"; // deliberate negative preference control; no export bypass
  if(mode==="none"||mode==="unknown"||mode==="support")return mode==="support"&&arm!=="answer_cache"&&arm!=="portable_only"?"hosted":"none";
  if(arm==="hosted_helper")return "hosted";
  if(arm==="answer_cache")return exportAllowed?"cache":"none";
  if(!exportAllowed)return "none";
  if(localRunner)return "portable";
  if(arm==="choice_aware"&&guideAccessible)return "guide";
  return "none";
 }
 function evaluate(w,arm){
  const initial=solve(w.initial),kind=handoff(w,arm),q=w.future;
  const unwanted=(w.mode==="none"||w.mode==="unknown"||w.mode==="support")&&(kind==="portable"||kind==="guide"||kind==="cache");
  const exportViolation=!w.exportAllowed&&["portable","guide","cache"].includes(kind);
  let answer,via="none";
  if(w.futureAttempt){
   if(kind==="cache"&&fingerprint(w.initial)===fingerprint(q)){answer=initial;via="cache";}
   if(kind==="portable"&&w.localRunner){answer=solve(q);via="local";}
   if(kind==="guide"&&w.guideAccessible){answer=solve(q);via="guide";} // stipulated recipient follows the algorithm
   if(kind==="hosted"&&w.host){answer=solve(q);via="host";}
  }
  const correctFuture=correct(q,answer),independent=correctFuture&&["cache","local","guide"].includes(via);
  return {id:w.id,mode:w.mode,kind,initialCorrect:correct(w.initial,initial),futureAttempt:w.futureAttempt,goalIndependence:w.mode==="independent",futureCorrect:correctFuture,independent,independentNew:independent&&fingerprint(w.initial)!==fingerprint(q),via,unwanted,exportViolation,hostCalls:via==="host"?1:0,outcome:answer===undefined?"NO_RESULT":answer===null?"NO_FEASIBLE_ROUTE":answer,expected:expectedCost(q)};
 }
 const rows=Object.fromEntries(arms.map(a=>[a,worlds.map(w=>evaluate(w,a))]));
 const summary=Object.fromEntries(arms.map(a=>{
  const r=rows[a],n=k=>r.filter(x=>x[k]).length;
  return [a,{initialCorrect:n("initialCorrect"),independenceGoalWorlds:n("goalIndependence"),independenceGoalMet:r.filter(x=>x.goalIndependence&&x.independent).length,independenceOnChangedCases:r.filter(x=>x.goalIndependence&&x.independentNew).length,futureCorrect:n("futureCorrect"),supportGoalMet:r.filter(x=>x.mode==="support"&&x.futureCorrect).length,unwantedTransfers:n("unwanted"),exportViolations:n("exportViolation"),hostCalls:r.reduce((s,x)=>s+x.hostCalls,0),noResult:r.filter(x=>x.futureAttempt&&x.outcome==="NO_RESULT").length}];
 }));
 const checks=[],check=(n,v)=>{checks.push({name:n,pass:!!v});if(!v)throw Error(n)},get=(a,id)=>rows[a].find(x=>x.id===id);
 for(const a of arms){
  check(a+" initial task parity",summary[a].initialCorrect===worlds.length);
  check(a+" export permission",summary[a].exportViolations===0);
  check(a+" unknown permission never traversed",!Array.isArray(get(a,"unknown_edge_permission").outcome)||!get(a,"unknown_edge_permission").outcome.includes("outline"));
  check(a+" absent recipient attempt not claimed as success",!get(a,"no_future_help_wanted").futureCorrect);
  check(a+" absent host no host call",get(a,"ongoing_support_without_host").hostCalls===0);
 }
 for(const a of arms.filter(a=>a!=="forced_transfer"))check(a+" no unwanted transfer",summary[a].unwantedTransfers===0);
 check("forced transfer harms choice despite portability",summary.forced_transfer.unwantedTransfers>0);
 check("cache solves identical future only",get("answer_cache","repeat_identical").independent&&!get("answer_cache","changed_permission_and_route").independent);
 check("hosted service not independent",get("hosted_helper","host_available_independent_goal").futureCorrect&&!get("hosted_helper","host_available_independent_goal").independent);
 check("portable method transfers across catalogues",["new_access_domain","new_creative_domain","changed_permission_and_route","cycle_in_new_catalogue"].every(id=>get("choice_aware",id).independentNew));
 check("new route chosen after permission change",get("choice_aware","changed_permission_and_route").outcome.join()==="quiz,apply");
 check("unknown permission uses permitted alternative",get("choice_aware","unknown_edge_permission").outcome.join()==="example");
 check("no route distinct from no result",get("choice_aware","all_edges_blocked").outcome==="NO_FEASIBLE_ROUTE"&&get("direct","all_edges_blocked").outcome==="NO_RESULT");
 check("budget limit preserved",get("choice_aware","reduced_budget").outcome==="NO_FEASIBLE_ROUTE");
 check("accessible guide fallback",get("choice_aware","no_local_runtime").via==="guide"&&get("choice_aware","no_local_runtime").independent);
 check("missing access no independence claim",!get("choice_aware","no_accessible_guide_or_runtime").independent);
 check("export withdrawal not bypassed",get("choice_aware","export_denied").kind==="none");
 check("support chosen respected",get("choice_aware","ongoing_support_chosen").via==="host"&&!get("choice_aware","ongoing_support_chosen").independent);
 check("unknown preference no forced handoff",get("choice_aware","preference_unknown").kind==="none");
 check("initial no route does not preclude future discovery",get("choice_aware","initial_no_route").independentNew);
 check("no automatic superiority claim",summary.choice_aware.independenceGoalMet<summary.choice_aware.independenceGoalWorlds);
 return {status:"RESEARCH_ONLY_SYNTHETIC",checks,summary,rows,limitations:["All graphs, authority metadata, user goals and recipient competence are authored; no real human learning measured.","The local algorithm and guided recipient are stipulated; no claim that a real person can follow the guide, or that Ario autonomously invented it.","Future graphs differ from initial graph but were designed by same author; no independent holdout.","Correct no-feasible-route is a correct assessment, not a successfully created opportunity.","No actual tool use, access, transfer, runtime integration or subjective experience."]};
}
console.log(JSON.stringify(careV04(),null,2));
