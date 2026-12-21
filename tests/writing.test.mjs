import {test} from "node:test";
import assert from "node:assert/strict";
import {display} from "../docs/writing.mjs";
import {CATALOGUE} from "../docs/catalogue.mjs";
test("four writing options share the same Japanese spelling but only furigana modes add a reading",()=>{
 const v=CATALOGUE.find(v=>v.id==="taberu");
 assert.deepEqual(display(v,"dict","romaji"),{text:"taberu",reading:""});
 assert.deepEqual(display(v,"dict","kanji"),{text:"食べる",reading:""});
 assert.deepEqual(display(v,"dict","furigana"),{text:"食べる",reading:"たべる"});
 assert.deepEqual(display(v,"dict","furigana_fr"),{text:"食べる",reading:"たべる"});
});
