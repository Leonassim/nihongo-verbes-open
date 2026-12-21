// All periods are rolling durations. Discoveries have calendar dates only.
export const PERIODS={"24h":[1,6],"7j":[7,7],"30j":[30,10],"6m":[183,12],"1a":[365,12]};
const DAY=86400000;
const CATEGORY_ORDER=["te_family","fr_ja","ja_fr"];
const TE_FAMILY=new Set(["te","ta","tari","tara"]);
export function mergeHistory(...sources){
 const map=new Map();
 for(const source of sources)for(const e of source||[]){
  if(e?.kind!=="answer"||!e.id||!Number.isFinite(e.at)||e.at<=0||e.ok+e.bad!==1)continue;
  if(!map.has(e.id)||(e.rev||0)>=(map.get(e.id).rev||0))map.set(e.id,e);
 }
 return [...map.values()];
}
function dayString(date){return [date.getFullYear(),String(date.getMonth()+1).padStart(2,"0"),String(date.getDate()).padStart(2,"0")].join("-")}
export function dashboard(history,introduced,period="24h",now=Date.now()){
 const [days,count]=PERIODS[period]||PERIODS["24h"],start=now-days*DAY,span=(now-start)/count;
 const bins=Array.from({length:count},(_,i)=>({start:start+i*span,end:start+(i+1)*span,ok:0,bad:0}));
 const errors=new Map(),forms=new Map(),categories=new Map(CATEGORY_ORDER.map(form=>[form,{form,ok:0,bad:0}])),verbs=new Set();let ok=0,bad=0,vocab=0;
 for(const e of mergeHistory(history)){
  if(e.at<start||e.at>now)continue;
  const bin=bins[Math.min(count-1,Math.floor((e.at-start)/span))];bin.ok+=e.ok;bin.bad+=e.bad;
  ok+=e.ok;bad+=e.bad;verbs.add(e.verb);if(["fr_ja","ja_fr"].includes(e.form))vocab++;
  const category=categories.get(TE_FAMILY.has(e.form)?"te_family":e.form);if(category){category.ok+=e.ok;category.bad+=e.bad}
  if(e.bad){const key=e.verb+"|"+e.form;const row=errors.get(key)||{verb:e.verb,form:e.form,bad:0};row.bad+=e.bad;errors.set(key,row);forms.set(e.form,(forms.get(e.form)||0)+e.bad)}
 }
 const today=new Date(now),first=new Date(now);first.setDate(first.getDate()-days+1);
 const discovered=Object.values(introduced||{}).filter(d=>d>=dayString(first)&&d<=dayString(today)).length;
 const sort=(a,b)=>b.bad-a.bad||a.form.localeCompare(b.form)||String(a.verb||"").localeCompare(String(b.verb||""));
 return {start,now,bins,ok,bad,total:ok+bad,distinct:verbs.size,discovered,vocab,conj:ok+bad-vocab,rate:ok+bad?Math.round(100*ok/(ok+bad)):null,
 categories:CATEGORY_ORDER.map(k=>{const c=categories.get(k);return {...c,rate:c.ok+c.bad?Math.round(100*c.ok/(c.ok+c.bad)):null}}),
 errors:[...errors.values()].sort(sort),forms:[...forms].map(([form,bad])=>({form,bad})).sort(sort)};
}
