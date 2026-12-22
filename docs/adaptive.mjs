import {localDay} from "./learning.mjs";
const NORMAL=["recent","due","recent","due","weak","due","new","due","vocab","due"];
const RETURN=["due","recent","due","due","weak","due","recent","due","vocab","due"];
const VOCAB=["fr_ja","ja_fr"],RECENT=[...VOCAB,"te","ta","nai","masu","masen","dict"];
const IMPORTANCE={fr_ja:5,ja_fr:4.8,te:3.8,masu:3.5,nai:3.2,ta:3.0,masen:2.9,dict:2.8};
const daysBetween=(later,earlier)=>Math.round((Date.parse(later)-Date.parse(earlier))/86400000);
const key=p=>p.v.id+"|"+p.t;
export function studyGap(learning,today=localDay()){
 const gaps=Object.values(learning.reviews).filter(record=>record.last||record.due).map(record=>record.last?daysBetween(today,record.last):daysBetween(today,record.due)+(record.interval||0));
 return gaps.length?Math.max(0,Math.min(...gaps)):0;
}
function info(p,stats,learning,today){
 const x=stats[key(p)]||{ok:0,bad:0,streak:0},record=learning.reviews?.[key(p)]||{},introduced=learning.introduced?.[p.v.id];
 const age=introduced?daysBetween(today,introduced):null,attempted=x.ok+x.bad>0;
 const days=record.due?daysBetween(today,record.due):attempted?0:null,due=days!==null&&days>=0,novel=days===null,recent=age!==null&&age>=0&&age<=7;
 return {p,x,days,due,novel,recent,age,interval:record.interval||0,active:due||novel};
}
export function sessionOptions(pairs,stats,learning,today=localDay()){
 const rows=pairs.map(p=>info(p,stats,learning,today)),due=rows.filter(r=>r.due).length,novel=rows.filter(r=>r.novel).length,recent=rows.filter(r=>r.recent&&r.active).length,pending=due+novel;
 return {due,new:novel,recent,pending,short:Math.min(pending,24,Math.max(12,Math.ceil(due*.12)+Math.min(6,recent))),medium:Math.min(pending,48,Math.max(24,Math.ceil(due*.35)+Math.min(12,recent))),optimal:Math.min(pending,90,Math.max(40,due+Math.min(12,novel)))};
}
export function vocabularySessionOptions(pairs,stats,learning,today=localDay(),allowEarly=true){
 const plan=sessionOptions(pairs,stats,learning,today);
 if(allowEarly)for(const [k,n] of [["short",12],["medium",24],["optimal",40]])plan[k]=Math.min(pairs.length,Math.max(plan[k],n));
 return plan;
}
export function adaptiveQuestion(pairs,stats,learning,recent,step,gap,today=localDay(),asked=null,rng=Math.random,allowEarly=false){
 const previously=new Set((asked??recent).map(r=>r.id+"|"+r.t));
 const all=pairs.filter(p=>!previously.has(key(p))).map(p=>info(p,stats,learning,today));
 const rows=all.filter(r=>r.active);
 if(!rows.length&&allowEarly&&all.length){
  const lastIds=new Set(recent.slice(-2).map(r=>r.id)),fresh=all.filter(r=>!lastIds.has(r.p.v.id)),choices=fresh.length?fresh:all;
  const score=r=>r.days/Math.max(1,r.interval)+Math.min(8,r.x.bad)/(1+r.x.streak);
  const best=Math.max(...choices.map(score)),top=choices.filter(r=>score(r)>=best-1.5);
  return top[Math.floor(rng()*top.length)].p;
 }
 if(!rows.length)return null;
 const lastIds=new Set(recent.slice(-2).map(r=>r.id));
 const due=rows.filter(r=>r.due),oldDue=due.filter(r=>!r.recent),novel=rows.filter(r=>r.novel),young=rows.filter(r=>r.recent&&RECENT.includes(r.p.t)),weak=due.filter(r=>r.x.bad&&r.x.streak<3),vocab=rows.filter(r=>VOCAB.includes(r.p.t));
 const pattern=gap>=3||oldDue.length>Math.max(30,young.length*3)?RETURN:NORMAL,kind=pattern[step%pattern.length];
 const pools={recent:young,due:oldDue.length?oldDue:due,weak,new:novel,vocab};
 let choices=pools[kind];if(!choices.length)choices=due.length?due:young.length?young:novel;
 const fresh=choices.filter(r=>!lastIds.has(r.p.v.id));if(fresh.length)choices=fresh;
 const preferred=[0,1,8].includes(step%10)?"fr_ja":[2,6,9].includes(step%10)?"ja_fr":null;
 if(kind==="recent"||kind==="vocab"||!due.length){const focus=choices.filter(r=>r.p.t===preferred);if(focus.length)choices=focus}
 function score(r){const importance=IMPORTANCE[r.p.t]??1,difficulty=Math.min(8,r.x.bad)/(1+r.x.streak);
  return r.due?20+Math.min(365,r.days)*.4+Math.min(30,r.days/Math.max(1,r.interval))*2+difficulty+importance*.2:importance+2+(r.recent?Math.max(0,7-r.age)*.15:0);
 }
 const points=choices.map(score),best=Math.max(...points),window=rows.every(r=>VOCAB.includes(r.p.t))?2.5:.15,top=choices.filter((r,i)=>points[i]>=best-window);
 return top[Math.floor(rng()*top.length)].p;
}

// First-pass workload plus one extra recall per initially missed skill.
export class ErrorReplay{
 constructor(base,rng=Math.random,allowEarly=false){this.base=base;this.rng=rng;this.allowEarly=allowEarly;this.first=new Set();this.pending=new Map();this.replayed=new Set()}
 get extra(){return this.pending.size+this.replayed.size}
 get goal(){return this.base+this.extra}
 answer(v,t,correct){
  const k=v.id+"|"+t;
  if(this.first.has(k)){this.pending.delete(k);this.replayed.add(k)}
  else{this.first.add(k);if(!correct)this.pending.set(k,this.first.size+this.replayed.size+3+Math.floor(this.rng()*4))}
 }
 accept(v,t){this.pending.delete(v.id+"|"+t)}
 choose(pairs,stats,learning,recent,gap,today=localDay()){
  const eligible=new Map(pairs.map(p=>[key(p),p]));
  for(const k of this.pending.keys())if(!eligible.has(k)||!info(eligible.get(k),stats,learning,today).due)this.pending.delete(k);
  const step=this.first.size+this.replayed.size, ready=[...this.pending].filter(([,at])=>at<=step+1).map(([k])=>k);
  const pick=keys=>eligible.get(keys[Math.floor(this.rng()*keys.length)]);
  if(ready.length){
   const lastIds=new Set(recent.slice(-2).map(r=>r.id)),fresh=ready.filter(k=>!lastIds.has(eligible.get(k).v.id));
   return pick(fresh.length?fresh:ready);
  }
  if(this.first.size<this.base){
   const asked=[...this.first].map(k=>{const p=eligible.get(k);return p?{id:p.v.id,t:p.t}:null}).filter(Boolean);
   const candidate=adaptiveQuestion(pairs,stats,learning,recent,this.first.size,gap,today,asked,this.rng,this.allowEarly);
   if(candidate)return candidate;
  }
  if(this.pending.size){
   const earliest=Math.min(...this.pending.values());
   return pick([...this.pending].filter(([,at])=>at===earliest).map(([k])=>k));
  }
  return null;
 }
}
