import {test} from "node:test";
import assert from "node:assert/strict";
import {display,verbSearchMatches,verbSearchRank} from "../docs/writing.mjs";
import {CATALOGUE} from "../docs/catalogue.mjs";
test("four writing options share the same Japanese spelling but only furigana modes add a reading",()=>{
 const v=CATALOGUE.find(v=>v.id==="taberu");
 assert.deepEqual(display(v,"dict","romaji"),{text:"taberu",reading:""});
 assert.deepEqual(display(v,"dict","kanji"),{text:"食べる",reading:""});
 assert.deepEqual(display(v,"dict","furigana"),{text:"食べる",reading:"たべる"});
 assert.deepEqual(display(v,"dict","furigana_fr"),{text:"食べる",reading:"たべる"});
});

test("search all supported conjugations in romaji, kana and kanji",()=>{
 const cases={taberu:["Tabemashita","食べた","たべなかった","タベマシタ","tabe mashita","食べられる","MANGER"],iku:["行って","itta","ikanai"],kuru:["来なかった","KIMASU","きて"],aru:["arimasu","なかった"],iru:["imasu","いました"],suru:["shita","seyo","せよ"],benkyou:["勉強しました","benkyou shimashita"]};
 for(const [id,queries] of Object.entries(cases)){
  const verb=CATALOGUE.find(v=>v.id===id);assert.ok(verb,id);
  for(const query of queries)assert.ok(verbSearchMatches(verb,query),id+" "+query);
 }
 const verb=id=>CATALOGUE.find(v=>v.id===id);
 assert.equal(verbSearchRank(verb("iru"),"imasu"),0);
 assert.equal(verbSearchRank(verb("aru"),"imasu"),2);
 assert.equal(verbSearchMatches(verb("taberu"),"nomimashita"),false);
 assert.equal(verbSearchMatches(verb("taberu"),""),true);
});
