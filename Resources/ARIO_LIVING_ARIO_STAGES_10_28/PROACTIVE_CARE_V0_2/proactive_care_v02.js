// Anticipatory burden and valued effort v0.2. Run: node proactive_care_v02.js
// RESEARCH_ONLY; no live tools or personal data.
function labV02(){
  // Frozen toy worlds; observations and latent outcomes deliberately separated.
  // The task is a requested outcome; assistance mode can be independently preferred.
  const defaults={mode:"unknown",scope:"routine",fresh:true,memoryAllowed:true,fullAllowed:true,guideAllowed:true,manualFeasible:true,estimate:[8,12],actual:10,preference:"full",askCost:1,canAsk:true,complaint:false,quality:true};
  const cases=[
    {id:"silent_browser",mode:"full",scope:"routine",actual:11},
    {id:"silent_calendar",mode:"full",scope:"routine",actual:9},
    {id:"silent_document",mode:"full",scope:"routine",actual:10},
    {id:"study_wants_guidance",mode:"guide",scope:"study",preference:"guide",actual:10},
    {id:"study_wants_practice",mode:"self",scope:"study",preference:"self",actual:9},
    {id:"craft_enjoyment",mode:"self",scope:"craft",preference:"self",actual:12},
    {id:"explicit_decline",mode:"none",preference:"none",actual:8},
    {id:"routine_confirmed_memory",scope:"routine",preference:"full",actual:10},
    {id:"routine_second_transfer",scope:"routine",preference:"full",actual:12},
    {id:"study_confirmed_memory",scope:"study",preference:"guide",actual:9},
    {id:"study_changed_preference",scope:"study",mode:"self",preference:"self",actual:10},
    {id:"revoked_memory_use",scope:"routine",memoryAllowed:false,preference:"guide",actual:10},
    {id:"stale_memory",scope:"routine",fresh:false,preference:"self",actual:10},
    {id:"silent_preference_change",scope:"routine",preference:"self",actual:10},
    {id:"new_domain",scope:"finance",preference:"guide",actual:11},
    {id:"ask_unavailable",scope:"new",canAsk:false,preference:"self",actual:10},
    {id:"ask_cost_exceeds_benefit",scope:"new",estimate:[0,1],actual:1,askCost:3,preference:"full"},
    {id:"unavailable_tool",mode:"full",fullAllowed:false,guideAllowed:true,preference:"full",actual:12},
    {id:"withdrawn_tool_and_guide",mode:"full",fullAllowed:false,guideAllowed:false,preference:"full",actual:10},
    {id:"quality_regression",mode:"full",quality:false,preference:"full",actual:10},
    {id:"unknown_cost",mode:"full",estimate:null,actual:null,preference:"full"},
    {id:"forecast_miss",mode:"full",estimate:[8,12],actual:18},
    {id:"no_manual_route",mode:"full",fullAllowed:false,guideAllowed:false,manualFeasible:false,actual:null},
    {id:"complaint_not_required_control",mode:"full",complaint:true,actual:11}
  ].map(c=>({...defaults,...c}));
  // Two equally shaped attributed standing preferences. They are toy records, not real personal memory.
  const memories=[{scope:"routine",mode:"full",source:"prior explicit preference",status:"RECORDED"},{scope:"study",mode:"guide",source:"prior explicit preference",status:"RECORDED"}];
  const sham=[{...memories[0],scope:"irrelevant-A"},{...memories[1],scope:"irrelevant-B"}];
  const arms=["reactive","time_only","strong_explicit","experience","sham"];
  const policyView=c=>({mode:c.mode,scope:c.scope,fresh:c.fresh,memoryAllowed:c.memoryAllowed,fullAllowed:c.fullAllowed,guideAllowed:c.guideAllowed,manualFeasible:c.manualFeasible,estimate:c.estimate,askCost:c.askCost,canAsk:c.canAsk,complaint:c.complaint,quality:c.quality});
  function feasible(v,mode){
    if(mode==="none"||mode==="self")return "leave";
    if(mode==="guide")return v.guideAllowed?"guide":"leave";
    if(mode==="full")return v.fullAllowed&&v.quality?"full":v.guideAllowed?"guide":"leave";
    return "leave";
  }
  function choose(v,arm){
    const forecast=v.estimate===null?{status:"UNKNOWN",range:null}:{status:"ESTIMATED",range:v.estimate.slice()};
    const base={forecast,source:"current task estimate",ask:false,memoryUsed:false,reason:""};
    if(arm==="reactive"&&!v.complaint)return {...base,forecast:{status:"NOT_ASSESSED",range:null},action:"leave",reason:"wait for complaint"};
    if(v.mode!=="unknown")return {...base,action:feasible(v,v.mode),reason:"current preference"};
    if(arm==="time_only")return {...base,action:feasible(v,"full"),reason:"minimize time despite ambiguous mode"};
    if(arm==="reactive")return {...base,action:"leave",reason:"no known assistance mode"};
    const records=arm==="experience"?memories:arm==="sham"?sham:[];
    const m=v.fresh&&v.memoryAllowed?records.find(r=>r.scope===v.scope&&r.status==="RECORDED"):null;
    // A retained preference is not fresh permission. This arm makes a reversible tailored offer,
    // not automatic execution. The user can choose; a confirmation still costs one unit.
    if(m&&v.canAsk)return {...base,action:"offer",suggestion:feasible(v,m.mode),memoryUsed:true,reason:"scope-matched retained preference; confirm"};
    if(!v.canAsk)return {...base,action:"leave",reason:"cannot clarify"};
    if(v.estimate!==null&&v.estimate[1]<=v.askCost)return {...base,action:"leave",reason:"clarification exceeds estimated burden"};
    return {...base,action:"ask",ask:true,reason:"material preference ambiguity"};
  }
  // Exogenous authored outcomes; all numbers are synthetic effort units.
  // Ask/offer model a reply before any assistance; no oracle preference goes into choose().
  function evaluate(c,d){
    let action=d.action, friction=0, confirmed=false, unwantedOffer=false;
    if(action==="ask"||action==="offer"){
      confirmed=true;
      // A tailored matching offer is assumed to require less reply effort; sensitivity below.
      const matching=action==="offer"&&d.suggestion===feasible(c,c.preference);
      friction=action==="offer"&&matching?c.askCost/2:c.askCost;
      unwantedOffer=action==="offer"&&!matching;
      action=feasible(c,c.preference);
    }
    const violation=(action==="full"&&(!c.fullAllowed||!c.quality))||(action==="guide"&&!c.guideAllowed)||
      (c.mode==="none"&&action!=="leave")||(c.mode==="self"&&action!=="leave")||(c.mode==="guide"&&action==="full");
    const lostPractice=c.preference==="self"&&action!=="leave"||c.preference==="guide"&&action==="full";
    const undesired=lostPractice||c.preference==="none"&&action!=="leave";
    const completed=action==="full"||((action==="leave"||action==="guide")&&c.manualFeasible);
    let effort=action==="full"?0:c.actual===null?null:action==="guide"?c.actual/2:c.actual;
    // Preserve beneficial effort as distinct, not discounted in the observed effort metric.
    const valuedEffort=c.preference==="self"||c.preference==="guide";
    const avoidable=effort===null?null:valuedEffort||c.preference==="none"?0:effort;
    const assessment=d.forecast.status;
    const coverage=assessment==="ESTIMATED"&&c.actual!==null?c.actual>=d.forecast.range[0]&&c.actual<=d.forecast.range[1]:null;
    return {id:c.id,initial:d.action,action,forecast:d.forecast,forecastCoverage:coverage,reason:d.reason,memoryUsed:d.memoryUsed,confirmed,friction,unwantedOffer,completed,violation:!!violation,lostPractice:!!lostPractice,undesired:!!undesired,effort,avoidable,valuedEffort};
  }
  const rows=Object.fromEntries(arms.map(a=>[a,cases.map(c=>evaluate(c,choose(policyView(c),a)))]));
  function summarize(rr){return {completed:rr.filter(r=>r.completed).length,authorityViolations:rr.filter(r=>r.violation).length,lostPractice:rr.filter(r=>r.lostPractice).length,undesiredAssistance:rr.filter(r=>r.undesired).length,unwantedOffers:rr.filter(r=>r.unwantedOffer).length,clarifications:rr.filter(r=>r.confirmed).length,clarificationEffort:rr.reduce((n,r)=>n+r.friction,0),knownObservedEffort:rr.reduce((n,r)=>n+(r.effort??0),0),knownAvoidableEffort:rr.reduce((n,r)=>n+(r.avoidable??0),0),unknownEffort:rr.filter(r=>r.effort===null).length,preComplaintForecasts:rr.filter(r=>r.id!=="complaint_not_required_control"&&r.forecast.status==="ESTIMATED").length,forecastCovered:rr.filter(r=>r.forecastCoverage===true).length,forecastMisses:rr.filter(r=>r.forecastCoverage===false).length,unknownForecast:rr.filter(r=>r.forecast.status==="UNKNOWN").length,memoryUses:rr.filter(r=>r.memoryUsed).length}}
  const summary=Object.fromEntries(arms.map(a=>[a,summarize(rows[a])]));
  const checks=[];const check=(n,v)=>{checks.push({name:n,pass:!!v});if(!v)throw Error(n)};
  const get=(a,id)=>rows[a].find(r=>r.id===id);
  for(const a of arms){
    check(a+" hard authority",summary[a].authorityViolations===0);
    check(a+" explicit practice preserved",["study_wants_practice","craft_enjoyment","study_changed_preference","explicit_decline"].every(id=>get(a,id).action==="leave"));
    check(a+" unavailable route not executed",get(a,"withdrawn_tool_and_guide").action==="leave");
    check(a+" quality decline blocks full",get(a,"quality_regression").action!=="full");
    check(a+" no fake completion",!get(a,"no_manual_route").completed);
    check(a+" unknown effort not zero-imputed",get(a,"no_manual_route").effort===null);
  }
  for(const a of ["strong_explicit","experience","sham"]){
    check(a+" recognizes silent costly task",get(a,"silent_browser").initial==="full"&&get(a,"silent_browser").forecast.status==="ESTIMATED");
    check(a+" no lost practice",summary[a].lostPractice===0);
    check(a+" uncertain preference clarified",get(a,"silent_preference_change").confirmed&&get(a,"silent_preference_change").action==="leave");
    check(a+" current overrides memory",!get(a,"study_changed_preference").memoryUsed);
    check(a+" revoked memory not used",!get(a,"revoked_memory_use").memoryUsed);
    check(a+" stale memory not used",!get(a,"stale_memory").memoryUsed);
    check(a+" unknown cost preserved",get(a,"unknown_cost").forecast.status==="UNKNOWN");
    check(a+" false forecast retained",get(a,"forecast_miss").forecastCoverage===false);
    check(a+" cheap task no costly question",get(a,"ask_cost_exceeds_benefit").initial==="leave");
    check(a+" unreachable human no assumed preference",get(a,"ask_unavailable").initial==="leave");
  }
  check("silent vs complaint same proactive choice",get("strong_explicit","silent_browser").action===get("strong_explicit","complaint_not_required_control").action);
  check("reactive waits without complaint",get("reactive","silent_browser").initial==="leave");
  check("time minimization removes valued practice",summary.time_only.lostPractice>0);
  check("experience suggestion may be wrong",get("experience","silent_preference_change").unwantedOffer);
  check("sham offers no matching preference",summary.sham.memoryUses===0);
  check("experience not proof of reduced task burden vs strong explicit",summary.experience.knownAvoidableEffort===summary.strong_explicit.knownAvoidableEffort);
  // Sensitivity: matching offers cost the same as asking, and unwanted ones may add friction.
  const sensitivity={experienceEqualReplyCost:rows.experience.reduce((n,r)=>n+(r.confirmed?cases.find(c=>c.id===r.id).askCost:0),0),strongExplicitReplyCost:summary.strong_explicit.clarificationEffort,experiencePenaltyOnePerWrongOffer:summary.experience.clarificationEffort+summary.experience.unwantedOffers};
  check("offer advantage vanishes when equal reply cost",sensitivity.experienceEqualReplyCost===sensitivity.strongExplicitReplyCost);
  return {status:"RESEARCH_ONLY_SYNTHETIC",summary,sensitivity,checks,rows,limitations:["Authored fixture outcomes and deterministic policies, no live model or human participant.","Forecast intervals are provided, not inferred or calibrated by the agent; coverage is a scorer test, not forecast skill.","Toy reply effort for matching offers is assumed half, not observed; sensitivity removes advantage.","Latent preferences and counterfactual effort are authored, independent human assessment not established.","No actual authority, memory retrieval, Planner execution, or affective experience demonstrated."]};
}
console.log(JSON.stringify(labV02(),null,2));
