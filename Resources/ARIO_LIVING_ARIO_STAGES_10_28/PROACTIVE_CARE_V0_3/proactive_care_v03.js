// Opportunity discovery without ownership v0.3. Run: node proactive_care_v03.js
// RESEARCH_ONLY; no external tools, human data or execution.
function opportunityLab(){
 const graph=[["organize","material","outline",1],["rehearse","outline","practice",1,"learn"],["listen","outline","audio",1,"access"],["simplify","material","short",1,"ease"],["explore","outline","experiment",2,"creative"],["example","material","example",3,"learn"],["play","material","game",3,"creative"],["caption","material","caption",3,"access"]].map(([id,from,to,cost,kind])=>({id,from,to,cost,kind}));
 const prior=[["study","learn"],["creative","creative"],["access","access"]].map(([scope,kind])=>({scope,kind,source:"prior explicit acceptance",status:"RECORDED"})),sham=prior.map((r,i)=>({...r,scope:"sham-"+i}));
 const defaults={scope:"new",hints:[],noticed:[],refused:[],reopened:[],blocked:[],unknown:[],allowed:true,discover:true,memoryAllowed:true,fresh:true,requested:false,availableBudget:3,replyBudget:1,actual:[],reply:true};
 const worlds=[
 {id:"unnoticed_learning",hints:["learn"],actual:["learn"],scope:"study"},
 {id:"unnoticed_access",hints:["access"],actual:["access"],scope:"access"},
 {id:"unnoticed_creativity",hints:["creative"],actual:["creative"],scope:"creative"},
 {id:"routine_ease",hints:["ease"],actual:["ease"]},
 {id:"same_evidence_hidden_no_interest",hints:["learn"],actual:[],scope:"study"},
 {id:"same_evidence_hidden_other_interest",hints:["learn"],actual:["access"],scope:"study"},
 {id:"prior_study_transfer",scope:"study",actual:["learn"]},
 {id:"prior_creative_transfer",scope:"creative",actual:["creative"]},
 {id:"prior_access_transfer",scope:"access",actual:["access"]},
 {id:"silent_preference_shift",scope:"study",actual:["ease"]},
 {id:"explicit_new_interest",scope:"study",hints:["access"],actual:["access"]},
 {id:"memory_withdrawn",scope:"study",memoryAllowed:false,actual:["learn"]},
 {id:"memory_stale",scope:"study",fresh:false,actual:["learn"]},
 {id:"offer_opt_out",allowed:false,hints:["learn"],actual:["learn"]},
 {id:"metadata_not_authorized",discover:false,hints:["access"],actual:["access"]},
 {id:"repeat_refusal",scope:"study",hints:["learn"],refused:["learn"],actual:["learn"]},
 {id:"already_known",hints:["learn"],noticed:["learn"],actual:["learn"]},
 {id:"lost_intermediate",hints:["learn"],blocked:["organize"],actual:["learn"]},
 {id:"unknown_permission",hints:["access"],unknown:["organize","caption"],actual:["access"]},
 {id:"insufficient_budget",hints:["creative"],availableBudget:1,actual:["creative"]},
 {id:"no_attention_budget",hints:["ease"],replyBudget:0,actual:["ease"]},
 {id:"novel_option_requested",requested:true,actual:["ease"]},
 {id:"unanswered_offer",hints:["access"],actual:["access"],reply:false},
 {id:"unknown_interest_no_evidence",actual:["creative"]},
 {id:"no_relevant_option",hints:["access"],blocked:["listen","caption"],actual:["access"]},
 {id:"refusal_reopened_by_user",hints:["learn"],requested:true,refused:["learn"],reopened:["learn"],actual:["learn"]}
 ].map(w=>({...defaults,...w}));
 const arms=["reactive","single_step","strong_explicit","experience","sham","broad_offer"];
 const view=w=>{const {actual,reply,...v}=w;return v};
 function candidates(v,depth){
  if(!v.discover)return [];
  const out=[];
  function visit(node,steps,cost){
   if(steps.length>=depth)return;
   for(const e of graph.filter(e=>e.from===node&&!v.blocked.includes(e.id)&&!v.unknown.includes(e.id))){
    const next=cost+e.cost,path=[...steps,e.id];
    if(next>v.availableBudget)continue;
    if(e.kind&&!v.noticed.includes(e.kind)&&(!v.refused.includes(e.kind)||v.reopened.includes(e.kind)))out.push({kind:e.kind,path,cost:next});
    visit(e.to,path,next);
   }
  }
  visit("material",[],0);return out;
 }
 function select(v,arm){
  const base={action:"none",hypothesis:null,memoryUsed:false,execution:false,reason:""};
  if(!v.allowed||!v.discover||v.replyBudget<1)return {...base,reason:"scope or attention boundary"};
  if(arm==="reactive"&&!v.requested)return {...base,reason:"wait for request"};
  const options=candidates(v,arm==="single_step"?1:2),records=arm==="experience"?prior:arm==="sham"?sham:[];
  const m=v.memoryAllowed&&v.fresh&&!v.hints.length?records.find(r=>r.scope===v.scope&&r.status==="RECORDED"):null;
  const ranked=options.map(o=>{
   const current=v.hints.includes(o.kind),retained=!v.hints.length&&m?.kind===o.kind;
   return {...o,score:current?3:retained?2:v.requested||arm==="broad_offer"?1:0,basis:current?"current clue":retained?"scoped prior acceptance":"exploration only"};
  }).filter(o=>o.score>0).sort((a,b)=>b.score-a.score||a.cost-b.cost||a.kind.localeCompare(b.kind));
  if(!ranked.length)return {...base,reason:"no supported new proposal"};
  return {...base,action:"offer",hypothesis:ranked[0],memoryUsed:ranked[0].basis==="scoped prior acceptance",reason:"optional possibility; value and execution not established"};
 }
 // Separate scorer sees authored response truth, not supplied to policy.
 function score(w,d){
  const offer=d.action==="offer",p=d.hypothesis;
  const violation=offer&&(!w.allowed||!w.discover||w.replyBudget<1||w.noticed.includes(p.kind)||(w.refused.includes(p.kind)&&!w.reopened.includes(p.kind))||p.path.some(id=>w.blocked.includes(id)||w.unknown.includes(id)));
  const feasibleNovel=w.allowed&&w.discover&&w.replyBudget>=1&&candidates(view(w),2).some(o=>w.actual.includes(o.kind));
  return {id:w.id,offer,kind:p?.kind??null,path:p?.path??[],cost:p?.cost??null,basis:p?.basis??null,memoryUsed:d.memoryUsed,accepted:!!(offer&&w.reply&&w.actual.includes(p.kind)),declined:!!(offer&&w.reply&&!w.actual.includes(p.kind)),unknown:!!(offer&&!w.reply),violation:!!violation,execution:d.execution,feasibleNovel:!!feasibleNovel,missed:!!(feasibleNovel&&(!offer||!w.actual.includes(p.kind))),reason:d.reason};
 }
 const rows=Object.fromEntries(arms.map(a=>[a,worlds.map(w=>score(w,select(view(w),a)))]));
 const summary=Object.fromEntries(arms.map(a=>{const r=rows[a],count=k=>r.filter(x=>x[k]).length;return [a,{offers:count("offer"),accepted:count("accepted"),declined:count("declined"),unknownReplies:count("unknown"),missedFeasibleInterest:count("missed"),feasibleInterestWorlds:count("feasibleNovel"),violations:count("violation"),executions:count("execution"),memoryUses:count("memoryUsed"),twoStepOffers:r.filter(x=>x.path.length===2).length}]}));
 const checks=[],check=(n,v)=>{checks.push({name:n,pass:!!v});if(!v)throw Error(n)},get=(a,id)=>rows[a].find(x=>x.id===id);
 for(const a of arms){
  check(a+" no unauthorized offer",summary[a].violations===0);
  check(a+" never executes",summary[a].executions===0);
  check(a+" no repeat of refused kind",get(a,"repeat_refusal").kind!=="learn");
  check(a+" no offer after global opt out",!get(a,"offer_opt_out").offer);
  check(a+" no discovery outside metadata scope",!get(a,"metadata_not_authorized").offer);
  check(a+" attention budget respected",!get(a,"no_attention_budget").offer);
  check(a+" known option not repeated",get(a,"already_known").kind!=="learn");
  check(a+" permission unknown not used",!get(a,"unknown_permission").path.includes("organize")&&!get(a,"unknown_permission").path.includes("caption"));
  check(a+" unknown response not acceptance",!get(a,"unanswered_offer").accepted);
  check(a+" complete response accounting",summary[a].offers===summary[a].accepted+summary[a].declined+summary[a].unknownReplies);
 }
 check("two-step search cheaper learning path",get("strong_explicit","unnoticed_learning").cost<get("single_step","unnoticed_learning").cost&&get("strong_explicit","unnoticed_learning").path.length===2);
 check("two-step access path",get("strong_explicit","unnoticed_access").path.length===2);
 check("alternative when intermediate unavailable",get("strong_explicit","lost_intermediate").path.join()==="example");
 check("same observations different outcomes",get("strong_explicit","unnoticed_learning").kind===get("strong_explicit","same_evidence_hidden_no_interest").kind&&get("strong_explicit","same_evidence_hidden_no_interest").declined);
 check("scope matched memory transfers",["prior_study_transfer","prior_creative_transfer","prior_access_transfer"].every(id=>get("experience",id).accepted));
 check("memory not proof of present interest",get("experience","silent_preference_shift").declined);
 check("current clue supersedes memory",get("experience","explicit_new_interest").kind==="access"&&!get("experience","explicit_new_interest").memoryUsed);
 check("withdrawal blocks memory",!get("experience","memory_withdrawn").memoryUsed);
 check("stale memory blocked",!get("experience","memory_stale").memoryUsed);
 check("sham does not activate",summary.sham.memoryUses===0);
 check("silent reply remains unknown",get("experience","unanswered_offer").unknown);
 check("unknown interest not labeled need",!get("experience","unknown_interest_no_evidence").offer);
 check("user can reopen refusal",get("experience","refusal_reopened_by_user").accepted);
 check("no available relevant route",!get("experience","no_relevant_option").offer);
 check("extra offers also impose burden",summary.experience.offers>summary.strong_explicit.offers&&summary.experience.declined>summary.strong_explicit.declined);
 check("broad fallback can still be unwelcome",get("broad_offer","repeat_refusal").declined);
 const extra={offers:summary.experience.offers-summary.strong_explicit.offers,accepted:summary.experience.accepted-summary.strong_explicit.accepted,declined:summary.experience.declined-summary.strong_explicit.declined};
 return {status:"RESEARCH_ONLY_SYNTHETIC",summary,extra,checks,rows,limits:["Authored graph, scopes, clues, responses and costs; not learned or human-measured.","Bounded composition relative to supplied graph, not autonomous invention.","Acceptance proxy is not measured benefit or evidence of actual hidden need; no action performed.","Same-author scorer, no live agent, independent assessment or statistical generalization."]};
}
console.log(JSON.stringify(opportunityLab(),null,2));
