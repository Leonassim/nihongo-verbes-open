import test from "node:test";
import assert from "node:assert/strict";
import {CATALOGUE} from "../docs/catalogue.mjs";
import {RecallCoach} from "../docs/guided.mjs";
import {MNEMOS,memoryTip,errorMemoryTip,recallCue,frenchPrompt,recallContext} from "../docs/mnemos.mjs";

test("a hint prompts recall before showing the full explanation",()=>{
 for(const v of CATALOGUE){
  const cue=recallCue(v),coach=new RecallCoach();
  assert.ok(cue.length>=12);
  assert.ok(!cue.toLowerCase().includes(v.romaji));
  assert.equal(coach.hint(v.romaji,cue),cue);
  assert.equal(coach.revealed,false);
  assert.ok(!coach.hint(v.romaji,cue).includes(v.romaji));
  assert.equal(coach.hint(v.romaji,cue),v.romaji);
  assert.equal(coach.revealed,true);
  assert.equal(coach.check(true),"assisted");
  coach.reset();
  assert.equal(coach.check(true),"independent");
  assert.equal(memoryTip(v).example,MNEMOS[v.id].amorce+" "+v.romaji+" — "+MNEMOS[v.id].traduction);
  for(const t of ["fr_ja","ja_fr"]){
   assert.equal(errorMemoryTip(v,t,false).cue,cue);
   assert.equal(errorMemoryTip(v,t,true),null);
  }
  assert.equal(errorMemoryTip(v,"te",false),null);
 }
});
test("ambiguous glosses and homophones have distinct question contexts",()=>{
 assert.equal(new Set(CATALOGUE.map(frenchPrompt)).size,CATALOGUE.length);
 for(const [script,key] of [["romaji","romaji"],["kanji","japonais"]]){
  assert.equal(new Set(CATALOGUE.map(v=>recallContext(v,script)+v[key])).size,CATALOGUE.length);
 }
 const custom={id:"akeru",japonais:"別",francais:"Autre sens"};
 assert.equal(recallCue(custom),"");
 assert.equal(frenchPrompt(custom),custom.francais);
 assert.equal(memoryTip(custom),null);
});
