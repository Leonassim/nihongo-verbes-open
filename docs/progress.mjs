import { CORE, FORMS, allowed, statsFor } from "./engine.mjs";

// A consolidated form is a streak of 3 correct answers; it is an indicator, not a guarantee of retention.
export const LEVELS=["mastered","learning","new"];
export function formLevel(x){
 return x.streak>=3?"mastered":x.ok+x.bad>0?"learning":"new";
}
export function verbLevel(v,s){
 return CORE.every(t=>formLevel(statsFor(s,v,t))==="mastered")?"mastered":
 Object.keys(FORMS).some(t=>statsFor(s,v,t).ok+statsFor(s,v,t).bad>0)?"learning":"new";
}
export function progressSummary(verbs,stats){
 const counts={mastered:0,learning:0,new:0};let ok=0,attempts=0,coreMastered=0;
 const byForm=Object.fromEntries(Object.keys(FORMS).map(t=>[t,{mastered:0,learning:0,new:0,ok:0,attempts:0,total:0}]));
 const rows=[],errors=[];
 for(const v of verbs){
  const level=verbLevel(v,stats);counts[level]++;
  const core=CORE.map(t=>formLevel(statsFor(stats,v,t)));
  const mastery=core.filter(x=>x==="mastered").length;
  coreMastered+=mastery;
  let n=0,good=0;
  for(const t of Object.keys(FORMS)){
   if(!allowed(v,t))continue;
   const x=statsFor(stats,v,t),k=x.ok+x.bad,b=byForm[t];
   b[formLevel(x)]++;b.total++;b.ok+=x.ok;b.attempts+=k;
   ok+=x.ok; attempts+=k; n+=k;good+=x.ok;
   if(x.bad>0&&x.streak<3)errors.push({v,t,...x});
  }
  rows.push({v,level,core,mastery,attempts:n,ok:good});
 }
 errors.sort((a,b)=>b.bad-a.bad||a.streak-b.streak||a.v.romaji.localeCompare(b.v.romaji));
 rows.sort((a,b)=>(LEVELS.indexOf(b.level)-LEVELS.indexOf(a.level))||b.attempts-a.attempts||a.mastery-b.mastery||a.v.romaji.localeCompare(b.v.romaji));
 return {counts,ok,attempts,total:verbs.length,coreMastered,coreTotal:verbs.length*CORE.length,byForm,rows,errors};
}
