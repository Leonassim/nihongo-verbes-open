import {VOCAB,known} from "./program.mjs";
export const knownVocabulary=(v,stats,mastery)=>VOCAB.every(t=>mastery?.[v.id+"|"+t]||(stats[v.id+"|"+t]?.ok||0)>0);
export function bankInsights(verbs,personal,forms,stats,learning,allowed){
 const mastery=learning.mastery||{},introduced=learning.introduced||{},scope=new Set(verbs.map(v=>v.id));
 const remaining=verbs.filter(v=>!(Object.hasOwn(introduced,v.id)||learning.added?.[v.id]||known(learning,v)||VOCAB.some(t=>(stats[v.id+"|"+t]?.ok||0)>0))).length;
 let done=0,total=0;const weaknesses=new Map();
 for(const v of personal){if(!scope.has(v.id))continue;for(const t of forms){
  if(!allowed(v,t))continue;const key=v.id+"|"+t,x=stats[key]||{},mastered=mastery[key]||(x.streak||0)>=3;
  if(knownVocabulary(v,stats,mastery)){total++;if(mastered)done++}
  if(mastered)continue
  const k=t+"|"+v.groupe,r=weaknesses.get(k)||{form:t,group:v.groupe,bad:0,total:0};r.bad+=x.bad||0;r.total+=(x.ok||0)+(x.bad||0);weaknesses.set(k,r);
 }}
 const candidates=[...weaknesses.values()].filter(r=>r.bad&&r.total),reliable=candidates.filter(r=>r.total>=3);
 const weak=(reliable.length?reliable:candidates).sort((a,b)=>b.bad/b.total-a.bad/a.total||b.bad-a.bad||b.total-a.total||(a.form<b.form?1:a.form>b.form?-1:0)||a.group-b.group)[0]||null;
 return {remaining,done,total,weak,percent:total?Math.round(100*done/total):null};
}
export function levelCoverage(verbs,metadata,level,stats,mastery){
 const words=verbs.filter(v=>metadata[v.id]?.difficulte===level),n=words.filter(v=>knownVocabulary(v,stats,mastery)).length;
 return {known:n,total:words.length,percent:words.length?Math.round(100*n/words.length):null};
}
export const forecast=(points,total,hasHistory)=>hasHistory&&points.length>=2?Math.max(0,Math.min(total,2*points.at(-1).count-points[0].count)):null;
