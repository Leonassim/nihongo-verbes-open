import {test} from "node:test";
import {dailyQuestions} from "../docs/retention.mjs";
import assert from "node:assert/strict";
import {CATALOGUE} from "../docs/catalogue.mjs";
import {DISCOVERY} from "../docs/discovery-data.mjs";
import {selected,inProgram,enabled,known,declare} from "../docs/program.mjs";
import {conjugate,allowed,choose,chooseOptimized} from "../docs/engine.mjs";
import {newLearning,personalVerbs,introduce,addCatalogue,bulkMastery,masteryStates,editMastery,vocabularyQuestions,todayVerbs,captureLearning,mergeLearning,pendingLearning,discoveries} from "../docs/learning.mjs";
test("selection and mastery remain independent of answer history",()=>{
 const learning=newLearning(),v=CATALOGUE.find(v=>v.id==="hataraku");
 assert.equal(selected(CATALOGUE,DISCOVERY,"beginner").length,100);
 assert.ok(selected(CATALOGUE,DISCOVERY,"jlpt",["N5"]).includes(v));
 learning.program={preset:"jlpt",levels:["N5"],forms:["te","fr_ja","ja_fr"]};
 declare(learning,[v],["te"],true,allowed);
 assert.equal(choose([v],{},["te"],"dict",[],[],0,false,learning),null);
 assert.ok(["fr_ja","ja_fr"].includes(chooseOptimized([v],{},[],[],0,{learning,gap:0}).t));
 declare(learning,[v],["fr_ja","ja_fr"],true,allowed);
 assert.equal(known(learning,v),true);
 assert.equal(chooseOptimized([v],{},[],[],0,{learning,gap:0}),null);
 assert.deepEqual(personalVerbs(learning,{},CATALOGUE),[v]);
 assert.ok(!discoveries(learning,[v],{},DISCOVERY).length);
 declare(learning,[v],["te"],false,allowed);
 assert.equal(chooseOptimized([v],{},[],[],0,{learning,gap:0}).t,"te");
});
test("mastery is synced per skill, including explicit reactivation",()=>{
 const a=newLearning(),b=newLearning(),x={},y={};a.mastery={"a|te":true};a.program={preset:"all",forms:["te"],levels:[]};
 captureLearning(a,x,10);mergeLearning(b,y,pendingLearning(x));assert.deepEqual(a.program,b.program);
 b.mastery["a|te"]=false;b.mastery["b|te"]=true;captureLearning(b,y,20);mergeLearning(a,x,pendingLearning(y));assert.deepEqual(a.mastery,{"a|te":false,"b|te":true});
});
test("potential, passive, causative-passive and conditional",()=>{
 for(const [id,expected] of Object.entries({iku:["ikeru","ikareru","ikaserareru","ikeba"],taberu:["taberareru","taberareru","tabesaserareru","tabereba"],suru:["dekiru","sareru","saserareru","sureba"],kuru:["korareru","korareru","kosaserareru","kureba"],kau:["kaeru","kawareru","kawaserareru","kaeba"]})){
  const f=conjugate(CATALOGUE.find(v=>v.id===id));assert.deepEqual(["pot","pass","causpass","ba"].map(t=>f[t]),expected);
 }
});

test("manual selection joins programme and syncs without using daily quota",()=>{
 const a=newLearning(),b=newLearning(),records={},other={};
 a.program={preset:"jlpt",levels:["N5"],forms:["fr_ja","ja_fr","te"]};
 const scope=()=>inProgram(a,CATALOGUE,DISCOVERY);
 const before=discoveries(a,scope(),{},DISCOVERY).map(v=>v.id);
 assert.equal(addCatalogue(a,CATALOGUE,["hiraku","sasou","hiraku","unknown"],[],scope().map(v=>v.id)),2);
 assert.equal(addCatalogue(a,CATALOGUE,["hiraku"],personalVerbs(a,{},CATALOGUE).map(v=>v.id),scope().map(v=>v.id)),0);
 assert.deepEqual(discoveries(a,scope(),{},DISCOVERY).map(v=>v.id),before);
 assert.deepEqual(todayVerbs(a,CATALOGUE),[]);
 assert.deepEqual(personalVerbs(a,{},CATALOGUE).map(v=>v.id).sort(),["hiraku","sasou"]);
 assert.deepEqual(vocabularyQuestions(a,scope(),{},"fr_ja","due",null).map(q=>q.v.id).sort(),["hiraku","sasou"]);
 assert.deepEqual(vocabularyQuestions(a,scope(),{},"fr_ja","confirmed",null),[]);
 captureLearning(a,records,10);mergeLearning(b,other,pendingLearning(records));
 assert.deepEqual(b.added,{hiraku:true,sasou:true});assert.deepEqual(b.introduced,{});
 assert.deepEqual(personalVerbs(b,{},CATALOGUE).map(v=>v.id).sort(),["hiraku","sasou"]);
});

test("daily cap is strict and extra discovery uses a temporary absolute limit",()=>{
 const a=newLearning(),day="2026-12-21";
 const candidates=(limit=a.limit,verbs=CATALOGUE)=>discoveries(a,verbs,{},DISCOVERY,day,limit);
 const first=candidates();assert.equal(first.length,3);
 for(const v of first)introduce(a,v,day);
 assert.deepEqual(candidates(),[]);
 // Changing programme must not create extra daily slots.
 assert.deepEqual(candidates(3,CATALOGUE.filter(v=>!first.includes(v))),[]);
 const extra=candidates(5);assert.equal(extra.length,2);
 for(const v of extra)introduce(a,v,day);
 assert.deepEqual(candidates(5),[]);assert.deepEqual(candidates(),[]);
 assert.equal(a.limit,3);assert.equal(todayVerbs(a,CATALOGUE,day).length,5);
});

test("daily queue randomizes direction while respecting enabled skills",()=>{
 const a=newLearning(),day="2026-12-21",verbs=CATALOGUE.slice(0,3);
 for(const v of verbs)introduce(a,v,"2026-12-20");
 const one=dailyQuestions(a,verbs,{},day,()=>0),two=dailyQuestions(a,verbs,{},day,()=>0.999);
 const keys=q=>q.map(({v,t})=>v.id+"|"+t);
 assert.equal(one.length,6);assert.deepEqual(keys(one).sort(),keys(two).sort());assert.notDeepEqual(one,two);
 for(const v of verbs)for(const t of ["fr_ja","ja_fr"])a.reviews[v.id+"|"+t]={last:day,due:"2026-12-22",interval:1};
 assert.deepEqual(dailyQuestions(a,verbs,{},day),[]);
});

test("bulk mastery adds only selected verbs without fake history or discoveries",()=>{
 const a=newLearning(),b=newLearning(),records={},other={};
 a.program={preset:"jlpt",levels:["N5"],forms:["te","masu","nai","fr_ja","ja_fr"]};
 const ids=["hiraku","sasou","aru","hiraku","unknown"],targets=["te","masu","fr_ja","ja_fr","bogus"];
 assert.deepEqual(bulkMastery(a,CATALOGUE,ids,targets,true,allowed),{words:3,changed:12});
 assert.deepEqual(bulkMastery(a,CATALOGUE,ids,["te","masu"],true,allowed),{words:3,changed:0});
 assert.deepEqual(Object.keys(a.added).sort(),["aru","hiraku","sasou"]);
 assert.deepEqual(a.introduced,{});assert.deepEqual(a.reviews,{});
 for(const v of personalVerbs(a,{},CATALOGUE)){assert.equal(enabled(a,v,"te"),false);assert.equal(enabled(a,v,"nai"),true)}
 assert.deepEqual(bulkMastery(a,CATALOGUE,ids,["pot"],true,allowed),{words:2,changed:2});
 assert.equal(a.mastery["aru|pot"],undefined);
 captureLearning(a,records,10);mergeLearning(b,other,pendingLearning(records));assert.deepEqual(a.mastery,b.mastery);assert.deepEqual(a.added,b.added);
 assert.deepEqual(bulkMastery(a,CATALOGUE,ids,["te"],false,allowed),{words:3,changed:3});
 assert.equal(a.mastery["hiraku|te"],false);assert.equal(a.mastery["hiraku|masu"],true);assert.equal(a.added.hiraku,true);
});

test("mastery editor exposes mixed states and changes only edited skills",()=>{
 const a=newLearning(),ids=["hiraku","sasou"];
 bulkMastery(a,CATALOGUE,ids,["masu"],true,allowed);
 bulkMastery(a,CATALOGUE,["hiraku"],["te"],true,allowed);
 let states=masteryStates(a,CATALOGUE,ids,allowed);
 assert.equal(states.te,null);assert.equal(states.masu,true);assert.equal(states.nai,false);
 assert.equal(masteryStates(a,CATALOGUE,["aru"],allowed).pot,undefined);
 assert.deepEqual(editMastery(a,CATALOGUE,ids,{masu:false,nai:true,te:null},allowed),{words:2,changed:4});
 states=masteryStates(a,CATALOGUE,ids,allowed);assert.equal(states.te,null);assert.equal(states.masu,false);assert.equal(states.nai,true);
 assert.equal(a.mastery["hiraku|te"],true);assert.equal(a.mastery["sasou|te"],undefined);
 assert.deepEqual(a.introduced,{});assert.deepEqual(a.reviews,{});
 assert.deepEqual(Object.keys(a.added).sort(),ids);
});
