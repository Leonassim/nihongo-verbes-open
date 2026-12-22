import test from "node:test";
import assert from "node:assert/strict";
import {adaptiveQuestion,sessionOptions} from "../docs/adaptive.mjs";
import {newLearning,schedule} from "../docs/learning.mjs";
import {CATALOGUE} from "../docs/catalogue.mjs";
import {chooseOptimized,optimizedPairs} from "../docs/engine.mjs";
const today="2026-12-22";
test("adaptive workload and balanced nonrepeating sessions",()=>{
 const old=CATALOGUE.slice(0,60),young=CATALOGUE.slice(60,63),future=CATALOGUE.slice(63,68),learning=newLearning(),stats={};
 for(const v of old){learning.reviews[v.id+"|te"]={interval:4,due:"2026-12-14",last:"2026-12-10"};stats[v.id+"|te"]={ok:3,bad:0,streak:3}}
 for(const v of young)learning.introduced[v.id]=today;
 for(const v of future){learning.reviews[v.id+"|te"]={interval:8,due:"2026-12-29",last:"2026-12-21"};stats[v.id+"|te"]={ok:4,bad:0,streak:4}}
 const pairs=[...old,...future].map(v=>({v,t:"te"})).concat(young.flatMap(v=>["fr_ja","ja_fr","te","masu"].map(t=>({v,t}))));
 const plan=sessionOptions(pairs,stats,learning,today);assert.deepEqual(plan,{due:60,new:12,recent:12,pending:72,short:14,medium:33,optimal:72});
 const asked=[];
 for(let n=0;n<plan.pending;n++){const p=adaptiveQuestion(pairs,stats,learning,asked.slice(-5),n,4,today,asked);assert.ok(p);asked.push({id:p.v.id,t:p.t})}
 assert.equal(new Set(asked.map(r=>r.id+"|"+r.t)).size,72);
 assert.ok(asked.slice(0,14).filter(r=>old.some(v=>v.id===r.id)).length>=6);
 assert.ok(asked.slice(0,14).filter(r=>young.some(v=>v.id===r.id)).length>=2);
 assert.ok(asked.slice(0,14).some(r=>r.t==="fr_ja"));assert.ok(asked.slice(0,14).some(r=>r.t==="ja_fr"));
 assert.ok(!asked.some(r=>future.some(v=>v.id===r.id)));
 assert.equal(adaptiveQuestion(pairs,stats,learning,asked.slice(-5),72,4,today,asked),null);
});
test("scheduled success waits until its next due day",()=>{
 const learning=newLearning(),v=CATALOGUE[0],pairs=[{v,t:"fr_ja"}];
 assert.equal(sessionOptions(pairs,{},learning,today).short,1);
 schedule(learning,v,"fr_ja",true,new Date(2026,11,22,12));
 assert.equal(sessionOptions(pairs,{},learning,today).pending,0);
 assert.equal(sessionOptions(pairs,{},learning,"2026-12-23").due,1);
});
test("program exclusions, old advanced forms, and cap on retries",()=>{
 const learning=newLearning(),v=CATALOGUE[0],bank=CATALOGUE.slice(0,5),stats={};
 stats[v.id+"|pot"]={ok:1,bad:0,streak:1};
 assert.ok(optimizedPairs(bank,stats,learning).some(p=>p.v===v&&p.t==="pot"));
 learning.program={preset:"all",forms:["fr_ja","ja_fr","te"]};learning.mastery[v.id+"|te"]=true;
 assert.equal(optimizedPairs(bank,stats,learning).length,14);
 const asked=[],due=[],counts=new Map();
 for(let i=0;i<40;i++){
  const p=chooseOptimized(bank,stats,asked.slice(-5),due,i,{learning,asked,gap:0,today});if(!p)break;
  const key=p.v.id+"|"+p.t;counts.set(key,(counts.get(key)||0)+1);asked.push({id:p.v.id,t:p.t});
  for(let j=due.length-1;j>=0;j--)if(due[j].id===p.v.id&&due[j].t===p.t)due.splice(j,1);
  due.push({id:p.v.id,t:p.t,step:i+4});schedule(learning,p.v,p.t,false,new Date(2026,11,22,12));
 }
 assert.equal(counts.size,14);assert.ok(Math.max(...counts.values())<=2);assert.ok(asked.length>14);
});

test("error replays extend the first-pass budget, including the final miss",async()=>{
 const {ErrorReplay}=await import("../docs/adaptive.mjs");
 const learning=newLearning(),bank=CATALOGUE.slice(0,12);
 learning.program={preset:"all",forms:["te"]};
 const pairs=bank.map(v=>({v,t:"te"})),stats={},r=new ErrorReplay(8,()=>0);
 const history=[],missed=[];
 for(let i=0;i<17;i++){
  const p=r.choose(pairs,stats,learning,history.slice(-5),0,today);if(!p)break;
  const k=p.v.id+"|"+p.t,correct=r.first.has(k)||![0,7].includes(r.first.size);
  if(!correct)missed.push(k);
  schedule(learning,p.v,p.t,correct,new Date(2026,11,22,12));r.answer(p.v,p.t,correct);history.push({id:p.v.id,t:p.t});
 }
 const keys=history.map(p=>p.id+"|"+p.t);
 assert.equal(r.first.size,8);assert.equal(r.goal,10);assert.equal(keys.length,10);
 assert.equal(keys.at(-1),missed.at(-1));
 assert.deepEqual([...r.replayed].sort(),[...missed].sort());
 assert.ok(keys.indexOf(keys[0],1)>=3);

});
test("all wrong is finite, and accepting a synonym cancels the extra question",async()=>{
 const {ErrorReplay}=await import("../docs/adaptive.mjs");
 const learning=newLearning(),pairs=CATALOGUE.slice(0,4).map(v=>({v,t:"te"})),r=new ErrorReplay(4),stats={},history=[];
 for(let i=0;i<9;i++){
  const p=r.choose(pairs,stats,learning,history.slice(-5),0,today);if(!p)break;
  schedule(learning,p.v,p.t,false,new Date(2026,11,22,12));r.answer(p.v,p.t,false);history.push({id:p.v.id,t:p.t});
 }
 assert.equal(r.goal,8);assert.equal(history.length,8);assert.equal(r.replayed.size,4);
 assert.equal(sessionOptions(pairs,stats,learning,today).due,4);
 const single=new ErrorReplay(1);single.answer(pairs[0].v,"te",false);assert.equal(single.goal,2);
 single.accept(pairs[0].v,"te");assert.equal(single.goal,1);
});
