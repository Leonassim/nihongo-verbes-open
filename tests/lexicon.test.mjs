import test from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {loadLexicon,matching,common} from "../docs/lexicon.mjs";
test("reference dictionary imports all validated parts, searchable without changes to study catalogue",async()=>{
 const {rows,manifest}=await loadLexicon(async path=>new Response(await readFile(new URL("../docs/"+path.slice(2),import.meta.url))));
 assert.equal(rows.length,manifest.entries);assert.ok(rows.length>20000);
 assert.equal(new Set(rows.map(r=>r[0])).size,rows.length);
 assert.equal(matching(rows,"","common").length,manifest.common);
 assert.ok(matching(rows,"akeru","all").some(r=>r[1].includes("開ける")));
 assert.ok(matching(rows,"ouvrir","ready").some(r=>r[5].includes("akeru")));
 assert.ok(matching(rows,"","common").every(common));
});
