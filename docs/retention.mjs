import {mergeHistory} from "./dashboard.mjs";
import {localDay} from "./learning.mjs";
import {enabled} from "./program.mjs";
const directions=["ja_fr","fr_ja"],DAY=86400000;
export function lastDiscovery(learning,verbs,today=localDay()){
 const groups=verbs.filter(v=>typeof learning.introduced[v.id]==="string"&&learning.introduced[v.id]<=today);
 const dates=groups.map(v=>learning.introduced[v.id]).sort();
 const day=dates.filter(d=>d<today).at(-1)||dates.at(-1)||null;
 return {day,verbs:groups.filter(v=>learning.introduced[v.id]===day)};
}
export function resumeVerbs(learning,verbs,stats,today=localDay(),limit=6){
 const done=v=>directions.every(t=>learning.reviews[v.id+"|"+t]?.last===today&&learning.reviews[v.id+"|"+t]?.interval>0),recent=lastDiscovery(learning,verbs,today).verbs.filter(v=>!done(v)),due=v=>directions.map(t=>learning.reviews[v.id+"|"+t]?.due||"").sort()[0],cmp=(a,b)=>due(a).localeCompare(due(b))||a.id.localeCompare(b.id);
 const known=verbs.filter(v=>!recent.includes(v)&&!done(v)&&(Object.hasOwn(learning.introduced,v.id)||learning.added?.[v.id]||directions.some(t=>stats[v.id+"|"+t]?.ok>0))&&due(v)<=today);
 return [...recent.sort(cmp),...known.sort(cmp)].slice(0,limit);
}
export const recallQuestions=verbs=>directions.flatMap(t=>verbs.map(v=>({v,t,s:t==="fr_ja"?"fr":"dict"})));
export function shuffleQuestions(questions,rng=Math.random){
 const result=[...questions];for(let i=result.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[result[i],result[j]]=[result[j],result[i]]}return result;
}
export function dailyQuestions(learning,verbs,stats,today=localDay(),rng=Math.random){
 const eligible=verbs.filter(v=>directions.some(t=>enabled(learning,v,t)));
 return shuffleQuestions(recallQuestions(resumeVerbs(learning,eligible,stats,today)).filter(({v,t})=>enabled(learning,v,t)),rng);
}
export function retention(history,introduced,verbs,stats,now=Date.now(),days=30){
 const ids=new Set(verbs.map(v=>v.id)),events=mergeHistory(history).filter(e=>ids.has(e.verb)&&directions.includes(e.form)&&e.at<=now).sort((a,b)=>a.at-b.at||a.id.localeCompare(b.id));
 const successes=new Map(),get=(id,t)=>successes.get(id+"|"+t)||new Set();
 const consolidated=id=>directions.every(t=>get(id,t).size>=2);
 const points=[];let ix=0;
 for(let step=0;step<=6;step++){
  const at=now-days*DAY+days*DAY*step/6;
  while(ix<events.length&&events[ix].at<=at){const e=events[ix++],key=e.verb+"|"+e.form,days=get(e.verb,e.form);if(e.bad)days.clear();else days.add(localDay(new Date(e.at)));successes.set(key,days)}
  points.push({at,count:[...ids].filter(consolidated).length});
 }
 const counts={new:0,learning:0,known:0,consolidated:0},levels={};
 for(const id of ids){const ok=t=>stats[id+"|"+t]?.ok>0;const level=consolidated(id)?"consolidated":directions.every(ok)?"known":Object.hasOwn(introduced,id)||directions.some(ok)?"learning":"new";counts[level]++;levels[id]=level}
 return {counts,levels,points};
}
