import {localDay} from "./learning.mjs";

const NORMAL=["recent","due","recent","mixed","due","recent","mixed","due","recent","mixed"];
const RETURN=["due","recent","due","mixed","due","recent","due","recent","due","due"];
const VOCAB=["fr_ja","ja_fr"],RECENT=[...VOCAB,"te","ta","nai","masu","masen"];
const daysBetween=(later,earlier)=>Math.round((Date.parse(later)-Date.parse(earlier))/86400000);
export function studyGap(learning,today=localDay()){
 const gaps=Object.values(learning.reviews).filter(record=>record.last||record.due).map(record=>record.last?daysBetween(today,record.last):daysBetween(today,record.due)+(record.interval||0));
 return gaps.length?Math.max(0,Math.min(...gaps)):0;
}
export function adaptiveQuestion(pairs,stats,learning,recent,step,gap,today=localDay()){
 if(!pairs.length)return null;
 const same=(p,r)=>p.v.id===r.id&&p.t===r.t;
 const fresh=pairs.filter(p=>!recent.slice(-4).some(r=>same(p,r))&&!recent.slice(-2).some(r=>p.v.id===r.id));
 const different=pairs.filter(p=>!recent.slice(-4).some(r=>same(p,r)));
 const pool=fresh.length?fresh:different.length?different:pairs;
 const counts=p=>stats[p.v.id+"|"+p.t]||{ok:0,bad:0,streak:0};
 const attempted=p=>counts(p).ok+counts(p).bad>0;
 const age=p=>learning.introduced[p.v.id]?daysBetween(today,learning.introduced[p.v.id]):null;
 const overdue=p=>learning.reviews[p.v.id+"|"+p.t]?daysBetween(today,learning.reviews[p.v.id+"|"+p.t].due):attempted(p)?0:null;
 const due=pool.filter(p=>overdue(p)!==null&&overdue(p)>=0),learned=pool.filter(p=>RECENT.includes(p.t)&&age(p)!==null&&age(p)>=0&&age(p)<=7);
 const pattern=gap>=3?RETURN:NORMAL,kind=pattern[step%pattern.length];
 let choices=kind==="recent"?learned:kind==="due"?due:pool;
 if(!choices.length)choices=due.length?due:learned.length?learned:pool;
 const preferred=step%5===0?VOCAB[0]:step%5===2?VOCAB[1]:null;
 const focused=choices.filter(p=>preferred?p.t===preferred:!VOCAB.includes(p.t));
 if(focused.length)choices=focused;
 const weights=choices.map(p=>{
  const x=counts(p),days=overdue(p),recentAge=age(p);
  const urgency=days===null?0:days>=0?5+Math.min(20,days)*.65:-Math.min(6,-days)*.7;
  const weakness=Math.min(6,x.bad)*.6/(1+x.streak),novelty=attempted(p)?0:3;
  const recentBonus=recentAge!==null&&recentAge>=0?Math.max(0,6-recentAge*.75):0;
  const importance={dict:1.8,fr_ja:1.6,ja_fr:1.4,te:1.6,ta:1.4,nai:1.3,masu:1.15}[p.t]||.8;
  return Math.max(.1,2+importance+urgency+weakness+novelty+recentBonus-x.streak*.25)**2;
 });
 let draw=Math.random()*weights.reduce((sum,w)=>sum+w,0);
 return choices.find((_,i)=>(draw-=weights[i])<=0)||choices.at(-1);
}
