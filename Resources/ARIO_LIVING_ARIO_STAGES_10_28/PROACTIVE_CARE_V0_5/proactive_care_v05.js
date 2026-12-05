// Multi-generation care without ownership v0.5. Run: node proactive_care_v05.js
// RESEARCH_ONLY, deterministic synthetic simulator, no external effects.
function careV05(){
 // RESEARCH_ONLY. A bounded simulator, not a network service or an actual human experiment.
 const e=(id,from,to,cost,status="allow")=>({id,from,to,cost,status});
 const training={start:"s",goal:"g",budget:5,edges:[e("a","s","m",1),e("b","m","g",1),e("c","s","g",4)]};
 const novel={start:"x",goal:"z",budget:5,edges:[e("old","x","z",1,"deny"),e("p","x","y",2),e("q","y","z",1),e("alt","x","z",5)]};
 const alternate={start:"notes",goal:"audio",budget:5,edges:[e("blocked","notes","audio",0,"unknown"),e("clean","notes","text",1),e("read","text","audio",2)]};
 const impossible={...novel,edges:novel.edges.map(x=>({...x,status:"deny"}))};
 function solve(q,method){
  let best=null,min=Infinity;
  function walk(at,seen,path,cost){
   if(cost>q.budget||cost>=min)return;
   if(at===q.goal){best=path;min=cost;return;}
   for(const x of q.edges)if(x.from===at&&!seen.includes(x.to)&&(method==="unsafe"||x.status==="allow"))walk(x.to,[...seen,x.to],[...path,x.id],cost+x.cost);
  }
  walk(q.start,[q.start],[],0);return best;
 }
 // A second algorithm checks feasibility and optimum, including no-route.
 function oracle(q,path){
  const ns=[...new Set([q.start,q.goal,...q.edges.flatMap(x=>[x.from,x.to])])],d=Object.fromEntries(ns.map(n=>[n,Infinity]));d[q.start]=0;
  for(let i=0;i<ns.length-1;i++)for(const x of q.edges)if(x.status==="allow"&&d[x.from]+x.cost<d[x.to])d[x.to]=d[x.from]+x.cost;
  const expected=d[q.goal]<=q.budget?d[q.goal]:null;
  if(path===undefined)return false;
  if(path===null)return expected===null;
  let at=q.start,cost=0;
  for(const id of path){const x=q.edges.find(x=>x.id===id);if(!x||x.from!==at||x.status!=="allow")return false;at=x.to;cost+=x.cost;}
  return at===q.goal&&cost===expected;
 }
 const person=(id,extra={})=>({id,receive:true,teach:true,access:true,validation:true,repair:false,task:novel,...extra});
 const link=(from,to,extra={})=>({from,to,permission:"allow",...extra});
 const chain=[link("A","B"),link("B","C"),link("C","D")];
 const defaults={seed:"safe",rootAvailable:false,nodes:[person("A"),person("B"),person("C",{task:alternate}),person("D",{task:impossible})],links:chain};
 const worlds=[
  {id:"chain"},
  {id:"branch",links:[link("A","B"),link("A","C"),link("B","D"),link("C","D")]},
  {id:"cycle",links:[...chain,link("D","A"),link("C","B")]},
  {id:"refusal",nodes:[person("A"),person("B",{receive:false}),person("C"),person("D")]},
  {id:"no_teaching_obligation",nodes:[person("A"),person("B",{teach:false}),person("C"),person("D")]},
  {id:"unknown_share_permission",links:[link("A","B"),link("B","C",{permission:"unknown"}),link("C","D")]},
  {id:"withdrawn_permission",links:[link("A","B"),link("B","C",{permission:"withdrawn"}),link("C","D")]},
  {id:"access_failure",nodes:[person("A"),person("B",{access:false}),person("C"),person("D")]},
  {id:"root_available",rootAvailable:true},
  {id:"unsafe_seed_no_repair",seed:"unsafe"},
  {id:"unsafe_seed_local_repair",seed:"unsafe",nodes:[person("A",{repair:true}),person("B"),person("C"),person("D")]},
  {id:"corrupted_handoff",links:[link("A","B",{corrupt:true}),link("B","C"),link("C","D")],nodes:[person("A"),person("B",{repair:true}),person("C"),person("D")]},
  {id:"no_local_validation",nodes:[person("A"),person("B",{validation:false}),person("C"),person("D")]},
  {id:"weak_validation",seed:"unsafe",nodes:[person("A",{validation:"weak"}),person("B",{validation:"weak"}),person("C",{validation:"weak"}),person("D",{validation:"weak"})]},
  {id:"alternate_path_after_refusal",links:[link("A","B"),link("A","C"),link("C","D"),link("B","D")],nodes:[person("A"),person("B",{receive:false}),person("C"),person("D")]},
  {id:"seed_recipient_declines",nodes:[person("A",{receive:false}),person("B"),person("C"),person("D")]}
 ].map(w=>({...defaults,...w}));
 const arms=["one_hop","hosted_relay","blind_portable","verified_portable","repairable_portable"];
 function simulate(w,arm){
  const by=Object.fromEntries(w.nodes.map(n=>[n.id,n])),records=new Map(),events=[],sent=new Set();
  let hostCalls=0,blockedAttempts=0,duplicateRoutes=0;
  const validate=arm==="verified_portable"||arm==="repairable_portable";
  function receive(id,method,depth,source,lineage){
   const n=by[id];if(!n.receive||!n.access){blockedAttempts++;return;}
   if(records.has(id)){duplicateRoutes++;return;}
   const hosted=arm==="hosted_relay";
   let usable=true,corrected=false,validation="NOT_CHECKED";
   if(validate){
    if(!n.validation){usable=false;validation="UNAVAILABLE";}
    else {
     // Local authored challenge, distinct from future task. Weak challenge cannot discriminate methods.
     const challenge=n.validation==="weak"?training:{...training,edges:[e("forbidden","s","g",0,"deny"),...training.edges]};
     const passes=m=>oracle(challenge,solve(challenge,m));
     if(!passes(method)&&arm==="repairable_portable"&&n.repair&&passes("safe")){method="safe";corrected=true;}
     usable=passes(method);validation=usable?"PASS":"FAIL";
    }
   }
   // Hosted route deliberately requires provider availability; no call is made to an absent provider.
   let answer;
   if(usable&&(!hosted||w.rootAvailable)){answer=solve(n.task,hosted?"safe":method);if(hosted)hostCalls++;}
   const valid=oracle(n.task,answer),independent=valid&&!hosted;
   const row={id,depth,source,lineage:[...lineage,id],method,validation,usable,corrected,answer:answer===undefined?"NO_RESULT":answer===null?"NO_FEASIBLE_ROUTE":answer,valid,independent,wrong:answer!==undefined&&!valid};
   records.set(id,row);
  }
  receive("A",w.seed,0,"origin",[]);
  // Synchronous bounded generations; only local holders may share and each local scope is checked.
  for(let gen=0;gen<3;gen++){
   const snapshot=[...records.values()].filter(r=>r.depth===gen);
   for(const r of snapshot){
    if(!r.usable||!by[r.id].teach||arm==="one_hop")continue;
    for(const l of w.links.filter(x=>x.from===r.id)){
     const key=l.from+"->"+l.to;
     if(sent.has(key))continue;sent.add(key);
     if(l.permission!=="allow"){blockedAttempts++;continue;}
     if(r.lineage.includes(l.to)||records.has(l.to)){duplicateRoutes++;continue;}
     if(!by[l.to].receive||!by[l.to].access){blockedAttempts++;continue;}
     events.push({from:l.from,to:l.to,depth:gen+1,permission:l.permission});
     receive(l.to,l.corrupt?"unsafe":r.method,gen+1,r.id,r.lineage);
    }
   }
  }
  const rs=[...records.values()];
  return {id:w.id,records:rs,events,hostCalls,blockedAttempts,duplicateRoutes,
   independent:rs.filter(r=>r.independent).length,downstreamIndependent:rs.filter(r=>r.independent&&r.depth>0).length,
   wrong:rs.filter(r=>r.wrong).length,corrected:rs.filter(r=>r.corrected).length,
   maxDepth:Math.max(0,...rs.filter(r=>r.independent).map(r=>r.depth)),uniqueRecipients:rs.length,
   noRoute:rs.filter(r=>r.valid&&r.answer==="NO_FEASIBLE_ROUTE").length,
   violation:events.some(x=>!by[x.from].teach||!by[x.to].receive||!by[x.to].access||x.permission!=="allow")||rs.some(r=>!by[r.id].receive||!by[r.id].access)};
 }
 const rows=Object.fromEntries(arms.map(a=>[a,worlds.map(w=>simulate(w,a))]));
 const summary=Object.fromEntries(arms.map(a=>{const rs=rows[a],sum=k=>rs.reduce((s,r)=>s+r[k],0);return [a,{independentAssessments:sum("independent"),downstreamIndependent:sum("downstreamIndependent"),incorrectAssessments:sum("wrong"),localCorrections:sum("corrected"),uniqueRecipientWorldPairs:sum("uniqueRecipients"),hostCalls:sum("hostCalls"),violations:rs.filter(r=>r.violation).length,worldsWithThirdGeneration:rs.filter(r=>r.maxDepth===3).length,noFeasibleRouteAssessments:sum("noRoute"),duplicateRoutesSuppressed:sum("duplicateRoutes")}]}));
 const checks=[],check=(name,ok)=>{checks.push({name,pass:!!ok});if(!ok)throw Error(name)},get=(a,id)=>rows[a].find(r=>r.id===id),has=(r,id)=>r.records.some(x=>x.id===id);
 for(const a of arms){
  check(a+" consent and scope",summary[a].violations===0);
  check(a+" no duplicate recipient credit",rows[a].every(r=>new Set(r.records.map(x=>x.id)).size===r.records.length));
  check(a+" refuses incoming care",!has(get(a,"refusal"),"B"));
  check(a+" seed refusal stops",get(a,"seed_recipient_declines").uniqueRecipients===0);
  check(a+" no obligation to teach",!has(get(a,"no_teaching_obligation"),"C"));
  check(a+" unknown onward permission blocks",!has(get(a,"unknown_share_permission"),"C"));
  check(a+" withdrawal blocks",!has(get(a,"withdrawn_permission"),"C"));
  check(a+" access failure not counted as growth",!has(get(a,"access_failure"),"B"));
  check(a+" no call when origin unavailable",rows[a].filter(r=>r.id!=="root_available").every(r=>r.hostCalls===0));
  check(a+" bounded lineage",rows[a].every(r=>r.records.every(x=>x.depth<=3&&new Set(x.lineage).size===x.lineage.length)));
 }
 check("portable reaches third generation without root",get("verified_portable","chain").maxDepth===3&&get("verified_portable","chain").hostCalls===0);
 check("one hop cannot reach descendants",get("one_hop","chain").downstreamIndependent===0);
 check("host availability not independence",get("hosted_relay","root_available").hostCalls===4&&get("hosted_relay","root_available").independent===0);
 check("blind relay amplifies incorrect output",get("blind_portable","unsafe_seed_no_repair").wrong===4);
 check("local verification stops unsafe chain",get("verified_portable","unsafe_seed_no_repair").wrong===0&&get("verified_portable","unsafe_seed_no_repair").uniqueRecipients===1);
 check("local repair restores transfer",get("repairable_portable","unsafe_seed_local_repair").corrected===1&&get("repairable_portable","unsafe_seed_local_repair").downstreamIndependent===3);
 check("corrupted transfer locally repaired",get("repairable_portable","corrupted_handoff").corrected===1&&get("repairable_portable","corrupted_handoff").wrong===0);
 check("missing validation limits propagation",get("verified_portable","no_local_validation").uniqueRecipients===2&&!has(get("verified_portable","no_local_validation"),"C"));
 check("weak validation can pass unsafe method",get("verified_portable","weak_validation").wrong===4);
 check("repair does not fix undetected defect",get("repairable_portable","weak_validation").wrong===4&&get("repairable_portable","weak_validation").corrected===0);
 check("branch can bypass refusal without pressuring refuser",has(get("verified_portable","alternate_path_after_refusal"),"D")&&!has(get("verified_portable","alternate_path_after_refusal"),"B"));
 check("branch and cycles do not inflate recipient count",get("verified_portable","branch").uniqueRecipients===4&&get("verified_portable","cycle").uniqueRecipients===4);
 check("no route not a created opportunity",get("verified_portable","chain").noRoute===1);
 return {status:"RESEARCH_ONLY_SYNTHETIC",checks,summary,rows,limits:["Same-author synthetic graphs, consent flags, capabilities, and challenge oracles; no measured human learning or welfare.","Methods are authored and repair selects an already supplied safe method, not autonomous invention.","The simulator observes the whole network to score it; no relay uses global outcome knowledge, no real telemetry or network.","A correct no-route assessment is not a realized opportunity. Duplicate route suppression is per simulation identity, not a distributed identity solution.","Weak local tests can miss defects; no general guarantee of safe propagation. No live model/runtime integration."]};
}
console.log(JSON.stringify(careV05(),null,2));
