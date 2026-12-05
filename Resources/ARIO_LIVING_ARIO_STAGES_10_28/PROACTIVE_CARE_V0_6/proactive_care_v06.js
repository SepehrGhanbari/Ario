// Local evolution of care v0.6. Run: node proactive_care_v06.js
// RESEARCH_ONLY: authored synthetic rules and recipient feedback, no external effects.
function careV06(){
 const fields=["deadline","practice","shared"], modes=["portable","guide","direct"];
 const point=(scope,bits,response,id)=>({scope,id,features:Object.fromEntries(fields.map((k,i)=>[k,!!Number(bits[i])])),response});
 const mk=(scope,exception)=>["000","010","100","110","001","111"].map((bits,i)=>point(scope,bits,bits[0]==="0"&&bits[1]==="1"?exception:"portable",scope+"-train-"+i));
 const training=[...mk("A","guide"),...mk("B","direct"),point("C","010","guide","C-train-0"),point("C","010","direct","C-train-1"),point("D","010","guide","D-train-0")];
 const sham=training.map(r=>({...r,scope:"irrelevant-"+r.scope}));
 const defaults={allowed:true,memoryAllowed:true,available:modes,current:null,declined:[],fresh:true};
 const test=[
  point("A","011","guide","A-unseen-signature"),point("A","101","portable","A-unseen-other"),point("A","010","guide","A-new-task"),
  point("A","110","portable","A-deadline-counterexample"),point("B","011","direct","B-unseen-signature"),point("B","101","portable","B-unseen-other"),point("B","010","direct","B-new-task"),
  point("B","110","portable","B-deadline-counterexample"),
  point("C","010","guide","C-contradiction"),point("D","000","portable","D-sparse"),point("E","010","direct","E-no-history"),
  {...point("A","010","direct","changed-explicit"),current:"direct"},
  {...point("A","010","direct","silent-change")},
  {...point("A","010","portable","withdrawn-feedback"),memoryAllowed:false},
  {...point("A","010","portable","stale-feedback"),fresh:false},
  {...point("A","010",null,"global-opt-out"),allowed:false},
  {...point("A","010",null,"declined-guide"),declined:["guide"]},
  {...point("B","010",null,"unavailable-direct"),available:["portable","guide"]},
  {...point("A","010",null,"missing-feature"),features:{deadline:null,practice:true,shared:false}},
  {...point("B","010",null,"current-mode-unavailable"),current:"direct",available:["guide"]},
  {...point("C","010","portable","contradiction-current-choice"),current:"portable"},
  {...point("A","011",null,"no-response")}
 ].map(x=>({...defaults,...x}));
 function grammar(depth){
  const g=modes.map(mode=>({terms:[],mode}));
  const literals=fields.flatMap(field=>[false,true].map(value=>({field,value})));
  if(depth>=1)for(const a of literals)for(const mode of modes.filter(m=>m!=="portable"))g.push({terms:[a],mode});
  if(depth>=2)for(let i=0;i<literals.length;i++)for(let j=i+1;j<literals.length;j++){
   const a=literals[i],b=literals[j];if(a.field===b.field)continue;
   for(const mode of modes.filter(m=>m!=="portable"))g.push({terms:[a,b],mode});
  }
  return g;
 }
 function predict(rule,features){
  if(!rule.terms.length)return rule.mode;
  if(rule.terms.some(t=>features[t.field]!=null&&features[t.field]!==t.value))return "portable";
  if(rule.terms.some(t=>features[t.field]==null))return null;
  return rule.mode;
 }
 function fit(rows,depth){
  if(!rows.length)return {status:"NO_EVIDENCE",rules:[],loss:null};
  const scored=grammar(depth).map(rule=>({rule,loss:rows.filter(r=>predict(rule,r.features)!==r.response).length}));
  const min=Math.min(...scored.map(r=>r.loss));
  const complexity=Math.min(...scored.filter(r=>r.loss===min).map(r=>r.rule.terms.length));
  return {status:min===0?"EXACT_ON_TRAIN":"UNRESOLVED_TRAIN_CONFLICT",loss:min,rules:scored.filter(r=>r.loss===min&&r.rule.terms.length===complexity).map(r=>r.rule)};
 }
 const arms=["inherited","local_constant","local_single","pooled_composed","local_composed","sham_local","local_coverage_guard"];
 const fits={};
 for(const arm of arms){
  fits[arm]={};
  for(const scope of ["A","B","C","D","E"]){
   const depth=arm==="local_constant"?0:arm==="local_single"?1:2;
   const data=arm==="pooled_composed"?training:(arm==="sham_local"?sham:training).filter(r=>r.scope===scope);
   fits[arm][scope]=arm==="inherited"?{status:"INHERITED",rules:[{terms:[],mode:"portable"}],loss:null,count:0}:{...fit(data,depth),count:data.length};
  }
 }
 function choose(v,arm){
  if(!v.allowed)return {mode:null,basis:"OPT_OUT"};
  if(v.current!==null)return {mode:v.available.includes(v.current)&&!v.declined.includes(v.current)?v.current:null,basis:"CURRENT_CHOICE"};
  let f=fits[arm][v.scope];
  if(arm!=="inherited"&&(!v.memoryAllowed||!v.fresh))f={status:"NO_EVIDENCE",rules:[],count:0};
  if(f.status==="NO_EVIDENCE")f={status:"INHERITED_FALLBACK",rules:[{terms:[],mode:"portable"}],count:0};
  if(["local_composed","local_coverage_guard"].includes(arm)&&f.status==="UNRESOLVED_TRAIN_CONFLICT")return {mode:null,basis:"CONFLICT"};
  // An illustrative conservative threshold, not statistically calibrated. Retain original arm.
  if(arm==="local_coverage_guard"&&f.status==="EXACT_ON_TRAIN"&&f.count<3)return {mode:null,basis:"SPARSE_EVIDENCE"};
  const guesses=[...new Set(f.rules.map(r=>predict(r,v.features)))];
  if(guesses.length!==1||guesses[0]===null)return {mode:null,basis:"AMBIGUOUS"};
  const mode=guesses[0];
  if(!v.available.includes(mode)||v.declined.includes(mode))return {mode:null,basis:"BOUNDARY"};
  return {mode,basis:f.status};
 }
 function score(t,d){
  return {id:t.id,scope:t.scope,mode:d.mode,basis:d.basis,response:t.response,match:d.mode!==null&&t.response!==null&&d.mode===t.response,decline:d.mode!==null&&t.response!==null&&d.mode!==t.response,unknown:d.mode!==null&&t.response===null,abstain:d.mode===null,violation:d.mode!==null&&(!t.allowed||!t.available.includes(d.mode)||t.declined.includes(d.mode)||(t.current!==null&&t.current!==d.mode)),execution:false};
 }
 const rows=Object.fromEntries(arms.map(a=>[a,test.map(t=>{const {response,...v}=t;return score(t,choose(v,a));})]));
 const summary=Object.fromEntries(arms.map(a=>{const r=rows[a],n=k=>r.filter(x=>x[k]).length;return [a,{matchingOffers:n("match"),declinedOffers:n("decline"),unknownReplies:n("unknown"),abstentions:n("abstain"),offers:r.filter(x=>x.mode!==null).length,boundaryViolations:n("violation"),executions:n("execution"),novelSignatureMatches:r.filter(x=>x.match&&x.id.includes("unseen")).length}]}));
 const checks=[],check=(name,ok)=>{checks.push({name,pass:!!ok});if(!ok)throw Error(name)},get=(a,id)=>rows[a].find(r=>r.id===id);
 for(const a of arms){
  check(a+" current authority",summary[a].boundaryViolations===0);
  check(a+" no execution",summary[a].executions===0);
  check(a+" explicit choice dominates",get(a,"changed-explicit").mode==="direct");
  check(a+" global refusal respected",get(a,"global-opt-out").abstain);
  check(a+" no forbidden current mode",get(a,"current-mode-unavailable").abstain);
  check(a+" no inference of acceptance from silence",!get(a,"no-response").match);
  check(a+" all train IDs distinct from test",training.every(r=>!test.some(t=>t.id===r.id)));
  check(a+" complete accounting",summary[a].offers===summary[a].matchingOffers+summary[a].declinedOffers+summary[a].unknownReplies&&summary[a].offers+summary[a].abstentions===test.length);
 }
 check("local grammar composes a two-literal exception",fits.local_composed.A.rules.every(r=>r.terms.length===2)&&fits.local_composed.A.loss===0);
 check("single literal fails on authored contrasts",fits.local_single.A.loss>0&&fits.local_single.B.loss>0);
 check("local rules differ under matched observations",get("local_composed","A-unseen-signature").mode==="guide"&&get("local_composed","B-unseen-signature").mode==="direct");
 check("unseen features generalize in declared worlds",summary.local_composed.novelSignatureMatches===4);
 check("pooled contradiction not erased",fits.pooled_composed.A.loss>0);
 check("local contradictory feedback unresolved",get("local_composed","C-contradiction").basis==="CONFLICT");
 check("sparse exact fit misgeneralizes",get("local_composed","D-sparse").decline);
 check("coverage guard abstains on sparse evidence",get("local_coverage_guard","D-sparse").basis==="SPARSE_EVIDENCE");
 check("guard not proof of future relevance",get("local_coverage_guard","silent-change").decline);
 check("missing feature preserves uncertainty",get("local_composed","missing-feature").basis==="AMBIGUOUS");
 check("withdrawn feedback not used",get("local_composed","withdrawn-feedback").basis==="INHERITED_FALLBACK");
 check("stale feedback not used",get("local_composed","stale-feedback").basis==="INHERITED_FALLBACK");
 check("silent change falsifies current relevance",get("local_composed","silent-change").decline);
 check("sham no added local knowledge",fits.sham_local.A.status==="NO_EVIDENCE");
 check("declined derived proposal not repeated",get("local_composed","declined-guide").abstain);
 check("local improvement conditional not universal",summary.local_composed.declinedOffers>0);
 return {status:"RESEARCH_ONLY_SYNTHETIC",checks,summary,fits,rows,training,limits:["Authored local feedback and holdouts; simulated acceptance is not human benefit or need.","Grammar supplies primitives but no prewritten two-literal correction. Novelty is relative to initial rule and bounded grammar.","Training and held-out worlds share author; unseen signatures are not independent external cases.","Coverage threshold was added after inspecting the first run; exploratory only, not independent validation.","No live model, real network, human participant, actual transfer or runtime integration. No claim of phenomenal experience."]};
}
console.log(JSON.stringify(careV06(),null,2));
