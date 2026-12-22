import {enabled,known} from "./program.mjs";
import {FORMS} from "./engine.mjs";
export const localDay=(day=new Date())=>`${day.getFullYear()}-${String(day.getMonth()+1).padStart(2,"0")}-${String(day.getDate()).padStart(2,"0")}`;
export const newLearning=()=>({limit:3,introduced:{},priority:[],reviews:{},mastery:{},added:{}});
export const seen=(learning,stats,v)=>Object.hasOwn(learning.introduced,v.id)||Boolean(learning.added?.[v.id])||Object.keys(stats).some(key=>key.startsWith(v.id+"|")&&stats[key].ok+stats[key].bad>0);
export function personalVerbs(learning,stats,verbs,customIds=[]){
 const ids=new Set([...Object.keys(learning.introduced),...Object.entries(learning.added||{}).filter(([,v])=>v).map(([id])=>id),...customIds,...Object.entries(learning.mastery||{}).filter(([,v])=>v).map(([key])=>key.split("|")[0]),...Object.entries(stats).filter(([,v])=>v.ok+v.bad>0).map(([key])=>key.split("|")[0])]);
 return verbs.filter(v=>ids.has(v.id));
}
export const vocabularyConfirmed=(stats,v)=>["fr_ja","ja_fr"].some(t=>(stats[v.id+"|"+t]?.ok||0)>0);
export const vocabularyLearned=(learning,stats,v)=>Object.hasOwn(learning.introduced,v.id)||Boolean(learning.added?.[v.id])||vocabularyConfirmed(stats,v)||known(learning,v);
export function addCatalogue(learning,verbs,ids,personalIds=[],programIds=[]){
 const eligible=new Set(verbs.map(v=>v.id)),personal=new Set(personalIds),program=new Set(programIds);
 const added=[...new Set(ids)].filter(id=>eligible.has(id)&&!(personal.has(id)&&program.has(id)));
 learning.added??={};for(const id of added)learning.added[id]=true;
 learning.priority=learning.priority.filter(id=>!added.includes(id));return added.length;
}
export function masteryStates(learning,verbs,ids,allowed){
 const picked=new Set(ids),words=verbs.filter(v=>picked.has(v.id)),result={};
 for(const t of Object.keys(FORMS).filter(t=>t!=="group")){
  const values=new Set(words.filter(v=>allowed(v,t)).map(v=>Boolean(learning.mastery?.[v.id+"|"+t])));
  if(values.size)result[t]=values.size===1?[...values][0]:null;
 }
 return result;
}
export function editMastery(learning,verbs,ids,changes,allowed){
 const picked=new Set(ids),skills=Object.entries(changes).filter(([t,v])=>t!=="group"&&Object.hasOwn(FORMS,t)&&typeof v==="boolean"),words=verbs.filter(v=>picked.has(v.id)&&skills.some(([t])=>allowed(v,t)));
 if(!words.length)return {words:0,changed:0};
 const selected=new Set(words.filter(v=>skills.some(([t,value])=>value&&allowed(v,t))).map(v=>v.id));
 if(selected.size){
  learning.added??={};for(const id of selected)learning.added[id]=true;
  learning.priority=learning.priority.filter(id=>!selected.has(id));
 }
 learning.mastery??={};let changed=0;
 for(const v of words)for(const [t,value] of skills){
  const key=v.id+"|"+t;
  if(allowed(v,t)&&Boolean(learning.mastery[key])!==value){learning.mastery[key]=value;changed++}
 }
 return {words:words.length,changed};
}
export function bulkMastery(learning,verbs,ids,targets,value,allowed){
 return editMastery(learning,verbs,ids,Object.fromEntries(targets.map(t=>[t,Boolean(value)])),allowed);
}
export const todayVerbs=(learning,verbs,day=localDay())=>Object.keys(learning.introduced).filter(id=>learning.introduced[id]===day).map(id=>verbs.find(v=>v.id===id)).filter(Boolean);
export function discoveries(learning,verbs,stats,metadata,day=localDay(),limit=learning.limit){
 const remaining=Math.max(0,limit-Object.values(learning.introduced).filter(d=>d===day).length);
 const priority=id=>{const index=learning.priority.indexOf(id);return index<0?learning.priority.length:index};
 return verbs.filter(v=>!vocabularyLearned(learning,stats,v)&&(!learning.program||learning.program.forms.some(t=>enabled(learning,v,t)))).sort((a,b)=>priority(a.id)-priority(b.id)||(metadata[a.id]?.frequence||3)-(metadata[b.id]?.frequence||3)||b.essentiel-a.essentiel||a.lecon-b.lecon).slice(0,remaining);
}
export function introduce(learning,v,day=localDay()){
 if(Object.hasOwn(learning.introduced,v.id))return false;
 learning.introduced[v.id]=day;learning.priority=learning.priority.filter(id=>id!==v.id);return true;
}
export const reviewQuestions=verbs=>["ja_fr","fr_ja","te"].flatMap(t=>verbs.map(v=>({v,t,s:t==="fr_ja"?"fr":"dict"})));
export const dueQuestions=(learning,verbs,stats,day=localDay())=>reviewQuestions(verbs.filter(v=>vocabularyLearned(learning,stats,v))).filter(({v,t})=>enabled(learning,v,t)).filter(({v,t})=>(learning.reviews[v.id+"|"+t]?.due||"")<=day);
export function vocabularyQuestions(learning,verbs,stats,direction,scope="confirmed",limit=20,day=localDay(),rng=Math.random,customIds=[]){
 if(!["fr_ja","ja_fr","both"].includes(direction))throw Error("Sens de traduction invalide");
 if(!["confirmed","learned","due","all","personal"].includes(scope))throw Error("Sélection de vocabulaire invalide");
 const personal=scope==="personal"?new Set(personalVerbs(learning,stats,verbs,customIds).map(v=>v.id)):null;
 const one=target=>{
  const due=v=>learning.reviews[v.id+"|"+target]?.due||"";
  const counts=v=>stats[v.id+"|"+target]||{ok:0,bad:0,streak:0};
  const candidates=verbs.filter(v=>(scope==="personal"?personal.has(v.id):scope==="confirmed"?vocabularyConfirmed(stats,v):vocabularyLearned(learning,stats,v))).filter(v=>enabled(learning,v,target)).filter(v=>scope!=="due"||due(v)<=day);
  for(let i=candidates.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[candidates[i],candidates[j]]=[candidates[j],candidates[i]]}
  candidates.sort((a,b)=>Number(due(a)>day)-Number(due(b)>day)||(due(a)||day).localeCompare(due(b)||day)||counts(a).streak-counts(b).streak||counts(b).bad-counts(a).bad);
  return candidates.map(v=>({v,t:target,s:target==="fr_ja"?"fr":"dict"}));
 };
 const queues=direction==="both"?[one("fr_ja"),one("ja_fr")]:[one(direction)];
 const result=[];for(let i=0;i<Math.max(...queues.map(q=>q.length));i++)for(const q of queues)if(q[i])result.push(q[i]);
 return limit===null?result:result.slice(0,limit);
}
export function schedule(learning,v,target,correct,date=new Date()){
 const key=v.id+"|"+target,previous=learning.reviews[key],day=localDay(date);
 if(correct&&previous?.due>day){learning.reviews[key]={...previous,last:day};return}
 const interval=correct?Math.min(90,Math.max(1,(previous?.interval||0)*2)):0;
 const due=new Date(date);due.setDate(due.getDate()+interval);learning.reviews[key]={interval,due:localDay(due),last:day};
}
function values(learning){return {limit:learning.limit,priority:learning.priority,...(learning.program?{program:learning.program}:{}),...Object.fromEntries(Object.entries(learning.added||{}).map(([key,value])=>["added|"+key,value])),...Object.fromEntries(Object.entries(learning.mastery||{}).map(([key,value])=>["mastery|"+key,value])),...Object.fromEntries(Object.entries(learning.introduced).map(([id,value])=>["introduced|"+id,value])),...Object.fromEntries(Object.entries(learning.reviews).map(([key,value])=>["review|"+key,value]))}}
const serial=v=>JSON.stringify(v,(_,x)=>x&&typeof x==="object"&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x);
const equal=(a,b)=>serial(a)===serial(b);
export function captureLearning(learning,records,now=Date.now()){
 for(const [key,value] of Object.entries(values(learning))){const old=records[key];if(!old||!equal(old.value,value))records[key]={key,value:structuredClone(value),changed:old?Math.max(now,old.changed+1):now,pending:true}}
}
export function mergeLearning(learning,records,incoming){
 for(const server of incoming){const local=records[server.key],introduced=server.key.startsWith("introduced|");const wins=!local||(introduced?server.value<=local.value:server.changed>local.changed||(server.changed===local.changed&&serial(server.value)>=serial(local.value)));if(wins)records[server.key]={...server,pending:false};}
 for(const {key,value} of Object.values(records)){if(key==="limit"||key==="priority"||key==="program")learning[key]=structuredClone(value);else if(key.startsWith("added|"))(learning.added??={})[key.slice(6)]=value;else if(key.startsWith("mastery|"))(learning.mastery??={})[key.slice(8)]=value;else if(key.startsWith("introduced|"))learning.introduced[key.slice(11)]=value;else if(key.startsWith("review|"))learning.reviews[key.slice(7)]=structuredClone(value)}
}
export const pendingLearning=records=>Object.values(records).filter(x=>x.pending).slice(0,400).map(({key,value,changed})=>({key,value,changed}));
