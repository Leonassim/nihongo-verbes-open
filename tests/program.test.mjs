import {test} from "node:test";
import assert from "node:assert/strict";
import {CATALOGUE} from "../docs/catalogue.mjs";
import {DISCOVERY} from "../docs/discovery-data.mjs";
import {selected,enabled,known,declare} from "../docs/program.mjs";
import {conjugate,allowed,choose,chooseOptimized} from "../docs/engine.mjs";
import {newLearning,personalVerbs,captureLearning,mergeLearning,pendingLearning,discoveries} from "../docs/learning.mjs";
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
