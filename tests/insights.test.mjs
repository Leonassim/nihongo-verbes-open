import {test} from "node:test";
import assert from "node:assert/strict";
import {bankInsights,levelCoverage,forecast} from "../docs/insights.mjs";
test("known words, selected forms, measured weakness and manual mastery",()=>{
 const [a,b,c]=[{id:"a",groupe:1},{id:"b",groupe:2},{id:"c",groupe:1}];
 const stats={"a|te":{ok:3,streak:3},"a|ta":{ok:1,bad:3},"b|ta":{bad:1},"c|te":{bad:2}};
 const learning={mastery:{"a|fr_ja":true,"a|ja_fr":true},introduced:{b:"2026-12-01"}};
 const r=bankInsights([a,b,c],[a,b],["te","ta"],stats,learning,()=>true);
 assert.equal(r.remaining,1);assert.equal(r.percent,50);assert.deepEqual(r.weak,{form:"ta",group:1,bad:3,total:4});
 const empty=bankInsights([a,b,c],[a,b],["te","ta"],{},{},()=>true);assert.equal(empty.percent,null);assert.equal(empty.weak,null);
 learning.mastery["a|ta"]=true;assert.equal(bankInsights([a,b,c],[a,b],["te","ta"],stats,learning,()=>true).percent,100);
});
test("coverage and bounded forecast",()=>{
 const vs=["a","b","c"].map(id=>({id})),meta={a:{difficulte:"N5"},b:{difficulte:"N5"},c:{difficulte:"N4"}},stats={"a|ja_fr":{ok:1},"b|fr_ja":{ok:1}};
 assert.deepEqual(levelCoverage(vs,meta,"N5",stats,{"a|fr_ja":true}),{known:1,total:2,percent:50});
 assert.equal(levelCoverage(vs,meta,"N1",stats,{}).percent,null);
 assert.equal(forecast([{count:2},{count:7}],10,true),10);
 assert.equal(forecast([{count:2},{count:7}],10,false),null);
});
