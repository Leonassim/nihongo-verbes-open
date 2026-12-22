import assert from "node:assert/strict";
import {CATALOGUE} from "../docs/catalogue.mjs";
import {chromium} from "playwright";
const browser=await chromium.launch({headless:true});
const app="http://127.0.0.1:8765/";
const configKey="nihongo-open:/:connection";
const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:"block"});
const errors=[];
const page=await ctx.newPage();page.on("pageerror",e=>errors.push(e.message));
let remote=null,writes=0;
async function mockApi(context,privateRepo=true,delay=0){
 await context.route("https://api.github.com/**",async route=>{
  const request=route.request(),url=new URL(request.url()),method=request.method();
  const headers={"access-control-allow-origin":"*","access-control-allow-methods":"GET,PUT,OPTIONS","access-control-allow-headers":"authorization,accept,x-github-api-version,content-type","content-type":"application/json"};
  const reply=(status,data)=>route.fulfill({status,headers,body:JSON.stringify(data)});
  if(method==="OPTIONS")return reply(200,{});
  if(!url.pathname.includes("/contents/"))return reply(200,{private:privateRepo});
  if(method==="PUT"){writes++;remote=JSON.parse(Buffer.from(request.postDataJSON().content,"base64").toString("utf8"));return reply(200,{})}
  if(delay)await new Promise(r=>setTimeout(r,delay));
  if(remote===null)return reply(404,{message:"Not Found"});
  return reply(200,{sha:"fake",content:Buffer.from(JSON.stringify(remote)).toString("base64")});
 });
}
try{
 await mockApi(ctx);
 await page.goto(app);
 await page.locator("#sync").click();
 await page.locator("#connection-wizard").waitFor({state:"visible"});
 assert.equal(await page.evaluate(()=>document.querySelector("#progress").children[1].id),"connection-panel");
 assert.equal(await page.locator("#connection-token-link").getAttribute("aria-disabled"),"true");
 await page.locator("#connection-owner").fill("Akiko");
 assert.match(await page.locator("#connection-token-link").getAttribute("href"),/target_name=Akiko/);
 await page.locator("#device-label").fill("github_pat_example");
 await page.locator("#pair").click();
 await page.waitForFunction(()=>document.getElementById("pair-result").textContent.includes("Dépôt relié."));
 assert.equal(await page.evaluate(k=>localStorage.getItem(k),configKey),"Akiko/nihongo-progress:github_pat_example");
 assert.ok(writes>=1);
 assert.equal(await page.evaluate(()=>document.querySelector("#progress").lastElementChild.id),"connection-panel");
 await page.reload();
 await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 await page.locator('button[data-view="progress"]').click();
 assert.equal(await page.evaluate(()=>document.querySelector("#progress").lastElementChild.id),"connection-panel");
 assert.equal(await page.locator("#form-chart").locator(".form-chart-row").count(),0);
 await page.locator("#memory-level").selectOption("N4");
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).progressLevel),"N4");
 await page.reload();
 await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 await page.locator('button[data-view="progress"]').click();
 assert.equal(await page.locator("#memory-level").inputValue(),"N4");
 await page.locator("#advanced-stats > summary").click();
 await page.waitForFunction(()=>document.querySelector("#form-chart").children.length>0);
 await page.locator("#advanced-stats > summary").click();
 await page.locator("#connection-open").click();
 assert.equal(await page.locator("#connection-owner").inputValue(),"Akiko");
 assert.equal(await page.locator("#connection-owner").getAttribute("readonly"),"");
 assert.equal(await page.locator("#device-label").inputValue(),"");
 assert.equal(await page.locator("#connection-create").isVisible(),false);
 await page.locator("#connection-close").click();
 // Configure a personal programme and declare a known level without fabricating answers.
 await page.locator('button[data-view="learning"]').click();
 await page.locator("#program-open").click();
 await page.locator("#program-preset").selectOption("jlpt");
 await page.locator('#program-levels input[value="N5"]').check();
 await page.locator("#program-all").click();
 await page.locator("#program-form button[type=submit]").click();
 await page.waitForFunction(()=>document.getElementById("program-summary").textContent.includes("compétences"));
 await page.locator("#program-open").click();
 await page.locator(".program-bulk summary").click();
 await page.locator('#master-levels input[value="N5"]').check();
 await page.locator("#master-apply").click();
 await page.waitForFunction(()=>document.getElementById("program-status").textContent.includes("déclarées"));
 await page.locator("#program-close").click();
 await page.waitForFunction(()=>{const l=JSON.parse(localStorage.getItem("nihongo-open:/")).learning;return l.program.preset==="jlpt"&&l.mastery["suru|te"]===true});
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).history.length),0);
 await page.reload();await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.mastery["suru|te"]),true);
 // Add two N4 verbs to the N5 programme, retaining selection through searches.
 await page.locator('button[data-view="bank"]').click();
 await page.locator("#bank-catalogue").click();
 await page.locator("#search").fill("hiraku");
 await page.locator('input[data-verb="hiraku"]').check();
 await page.locator("#search").fill("sasou");
 await page.locator('input[data-verb="sasou"]').check();
 assert.match(await page.locator("#bank-add-selected").textContent(),/2/);
 await page.locator("#bank-add-selected").click();
 await page.waitForFunction(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.added?.hiraku===true);
 await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 assert.ok(remote.learning.some(e=>e.key==="added|hiraku"&&e.value===true));
 assert.ok(remote.learning.some(e=>e.key==="added|sasou"&&e.value===true));
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).history.length),0);
 await page.reload();await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 await page.locator('button[data-view="bank"]').click();
 await page.locator("#search").fill("hiraku");assert.match(await page.locator("#verb-list").textContent(),/Hiraku/);
 await page.locator("#search").fill("sasou");assert.match(await page.locator("#verb-list").textContent(),/Sasou/);
 // Bulk mastery: select an existing word and a new word across filtered searches.
 await page.locator("#bank-catalogue").click();
 await page.locator("#bank-level").selectOption("N4");
 await page.locator("#search").fill("hiraku");
 await page.locator('input[data-verb="hiraku"]').check();
 await page.locator("#search").fill("construire");
 await page.locator('input[data-verb="tateru_build"]').check();
 await page.locator("#bank-mastery-selected").click();
 assert.match(await page.locator("#bulk-title").textContent(),/2 verbes/);
 await page.locator("#bulk-none").click();
 for(const t of ["dict","masu","te","fr_ja","ja_fr"])await page.locator('#bulk-forms input[value="'+t+'"]').check();
 assert.equal(await page.locator("#bulk-count").textContent(),"10 compétence(s) à modifier");
 await page.locator("#bulk-apply").click();
 await page.waitForFunction(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.mastery["tateru_build|te"]===true);
 await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 assert.ok(remote.learning.some(e=>e.key==="added|tateru_build"&&e.value===true));
 assert.ok(remote.learning.some(e=>e.key==="mastery|hiraku|masu"&&e.value===true));
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).history.length),0);
 assert.equal(await page.evaluate(()=>Object.keys(JSON.parse(localStorage.getItem("nihongo-open:/")).learning.introduced).length),0);
 await page.locator("#bank-personal").click();
 await page.locator('input[data-verb="tateru_build"]').check();
 await page.locator("#bank-mastery-selected").click();
 assert.equal(await page.locator('#bulk-forms input[value="te"]').isChecked(),true);
 await page.locator('#bulk-forms input[value="te"]').uncheck();
 await page.locator("#bulk-apply").click();
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.mastery["tateru_build|te"]),false);
 assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.mastery["tateru_build|masu"]),true);
 // Editing a mixed selection must preserve untouched differences.
 await page.locator('input[data-verb="tateru_build"]').check();
 await page.locator("#search").fill("hiraku");
 await page.locator('input[data-verb="hiraku"]').check();
 await page.locator("#bank-mastery-selected").click();
 assert.equal(await page.locator('#bulk-forms input[value="te"]').evaluate(el=>el.indeterminate),true);
 assert.equal(await page.locator('#bulk-forms input[value="masu"]').isChecked(),true);
 await page.locator('#bulk-forms input[value="nai"]').check();
 await page.locator("#bulk-apply").click();
 const mastery=await page.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.mastery);
 assert.equal(mastery["hiraku|te"],true);assert.equal(mastery["tateru_build|te"],false);
 assert.equal(mastery["hiraku|nai"],true);assert.equal(mastery["tateru_build|nai"],true);
 // All N5 results in one click, no mutation until saving.
 await page.locator("#bank-catalogue").click();
 await page.locator("#search").fill("");
 await page.locator("#bank-level").selectOption("N5");
 const n5count=await page.locator("#verb-list .bank-item").count();assert.ok(n5count>20);
 await page.locator("#bank-select-all").click();
 assert.equal(await page.locator("#verb-list input:checked").count(),n5count);
 assert.equal(await page.locator("#bank-mastery-selected").textContent(),"Maîtrise ("+n5count+")");
 await page.locator("#bank-clear").click();
 // Display settings: no French hint except explicit French mode, and never for JP → FR.
 const displayContext=await browser.newContext({viewport:{width:390,height:844},serviceWorkers:"block"});
 const displayPage=await displayContext.newPage();displayPage.on("pageerror",e=>errors.push(e.message));
 await displayPage.goto(app);
 // Search the catalogue without introducing or reviewing a verb.
 await displayPage.locator('button[data-view="bank"]').click();
 await displayPage.locator("#bank-catalogue").click();
 for(const query of ["Tabemashita","食べた","タベナカッタ"]){
  await displayPage.locator("#search").fill(query);
  assert.match(await displayPage.locator("#verb-list .bank-item").first().textContent(),/Taberu/);
 }
 await displayPage.locator("#search").fill("imasu");
 assert.match(await displayPage.locator("#verb-list .bank-item").first().textContent(),/Iru/);
 await displayPage.locator("#search").fill("");
 await displayPage.locator("#bank-personal").click();
 assert.equal(await displayPage.locator("#verb-list .bank-item").count(),0);

 await displayPage.evaluate(()=>{const key="nihongo-open:/",d=JSON.parse(localStorage.getItem(key)||"{}");d.events=[{id:"example",verb:"taberu",form:"te",ok:1,bad:0,streak:1,rev:0,at:Date.now(),kind:"answer"}];localStorage.setItem(key,JSON.stringify(d))});
 await displayPage.reload();
 await displayPage.locator('button[data-view="train"]').click();
 await displayPage.locator("#toggle-settings").click();
 await displayPage.locator("#mode").selectOption("dict");
 await displayPage.locator("#deck").selectOption("all");
 await displayPage.locator("#vocab").selectOption("0");
 for(const input of await displayPage.locator("#forms input").all()){if(await input.getAttribute("value")==="te")await input.check();else await input.uncheck()}
 await displayPage.locator("#restart").click();
 await displayPage.locator("#writing").selectOption("furigana");
 assert.equal(await displayPage.locator("#gloss").textContent(),"");
 assert.equal(await displayPage.locator("#word .furigana").count(),1);
 await displayPage.locator("#writing").selectOption("kanji");
 assert.equal(await displayPage.locator("#word .furigana").count(),0);
 assert.equal(await displayPage.locator("#gloss").textContent(),"");
 await displayPage.locator("#writing").selectOption("furigana_fr");
 assert.match(await displayPage.locator("#gloss").textContent(),/Manger/i);
 await displayPage.locator('button[data-view="learning"]').click();
 await displayPage.locator("#learning-setup").click();
 await displayPage.locator("#review-direction").selectOption("ja_fr");
 // Conjugation-only historical progress must be sufficient for the personal vocabulary deck.
 assert.equal(await displayPage.locator("#app-version").textContent(),"Version 5.14.0");
 assert.equal(await displayPage.locator("#review-scope").inputValue(),"personal");
 assert.equal(await displayPage.locator("#learning-start-review").isEnabled(),true);
 await displayPage.locator("#learning-start-review").click();
 assert.equal(await displayPage.locator("#gloss").textContent(),"");
 assert.equal(await displayPage.locator("#review-length").inputValue(),"medium");
 for(const direction of ["JP → FR","FR → JP"]){
  assert.match(await displayPage.locator("#source").textContent(),new RegExp(direction));
  assert.match(await displayPage.locator("#counter").textContent(),/1 \/ 1/);
  await displayPage.locator("#skip").click();await displayPage.locator("#submit").click();
  assert.match(await displayPage.locator("#counter").textContent(),/2 \/ 2/);
  assert.match(await displayPage.locator("#source").textContent(),new RegExp(direction));
  await displayPage.locator("#skip").click();await displayPage.locator("#submit").click();
  assert.match(await displayPage.locator("#word").textContent(),/Série terminée/);
  await displayPage.locator("#again").click();
  if(direction==="JP → FR"){
   await displayPage.locator("#review-direction").selectOption("fr_ja");
   await displayPage.locator("#learning-start-review").click();
  }
 }
 // Even when both translation directions are already up to date, consolidation is available.
 await displayPage.evaluate(()=>{
  const key="nihongo-open:/",d=JSON.parse(localStorage.getItem(key));
  for(const t of ["fr_ja","ja_fr"])d.learning.reviews["taberu|"+t]={interval:8,due:"2099-01-01",last:"2026-12-22"};
  localStorage.setItem(key,JSON.stringify(d));
 });
 await displayPage.reload();await displayPage.locator("#learning-setup").click();
 assert.match(await displayPage.locator("#review-scope-info").textContent(),/0 rappels à échéance.*Complément de consolidation/);
 assert.equal(await displayPage.locator("#learning-start-review").isEnabled(),true);
 await displayPage.locator("#learning-start-review").click();
 assert.match(await displayPage.locator("#counter").textContent(),/1 \/ 1/);
 await displayPage.locator("#skip").click();await displayPage.locator("#submit").click();
 assert.match(await displayPage.locator("#counter").textContent(),/2 \/ 2/);
 await displayContext.close();
 // Daily discovery stops at the configured quota; free discovery adds exactly the selected number.
 const dailyContext=await browser.newContext({viewport:{width:390,height:844},serviceWorkers:"block"});
 const dailyPage=await dailyContext.newPage();dailyPage.on("pageerror",e=>errors.push(e.message));
 await dailyPage.goto(app);
 await dailyPage.evaluate(()=>{
  const key="nihongo-open:/",d=JSON.parse(localStorage.getItem(key)||"{}"),now=new Date(),day=now.getFullYear()+"-"+String(now.getMonth()+1).padStart(2,"0")+"-"+String(now.getDate()).padStart(2,"0");
  d.learning={limit:3,priority:[],introduced:{iru:day,aru:day,taberu:day},reviews:{},mastery:{},added:{}};
  for(const id of ["iru","aru","taberu"])for(const t of ["ja_fr","fr_ja"])d.learning.reviews[id+"|"+t]={last:day,due:day,interval:1};
  localStorage.setItem(key,JSON.stringify(d));
 });
 await dailyPage.reload();
 await dailyPage.locator('button[data-view="learning"]').click();
 assert.match(await dailyPage.locator("#home-daily").textContent(),/Objectif du jour atteint/);
 await dailyPage.locator("#learning-daily").click();
 assert.match(await dailyPage.locator("#discovery-card").textContent(),/Aucun nouveau verbe/);
 await dailyPage.locator("#learning-back").click();
 await dailyPage.locator("#learning-discover").click();
 await dailyPage.locator("#learning-extra-count").selectOption("1");
 await dailyPage.locator("#learning-extra-start").click();
 assert.match(await dailyPage.locator("#discovery-card").textContent(),/1 nouveau verbe restant/);
 const memoryCue=await dailyPage.locator("#discovery-card .memory-cue").textContent();
 assert.ok(memoryCue.length>=12);
 assert.ok(await dailyPage.locator("#discovery-card .memory-example").isVisible());
 await dailyPage.getByRole("button",{name:"Essayer sans regarder"}).click();
 assert.equal(await dailyPage.locator("#discovery-card .memory-tip").count(),0);
 await dailyPage.locator("#discovery-card").getByRole("button",{name:"Indice",exact:true}).click();
 assert.equal(await dailyPage.locator(".guided-feedback").textContent(),"Indice : "+memoryCue);
 await dailyPage.getByLabel("Réponse japonaise",{exact:true}).fill("zzzz");
 await dailyPage.locator("#discovery-card").getByRole("button",{name:"Vérifier",exact:true}).click();
 assert.equal(await dailyPage.locator(".guided-feedback .memory-cue").textContent(),memoryCue);
 await dailyPage.getByRole("button",{name:"Réessayer sans aide"}).click();
 assert.equal(await dailyPage.locator(".guided-feedback").textContent(),"");
 await dailyPage.getByRole("button",{name:"À revoir plus tard"}).click();
 assert.match(await dailyPage.locator("#discovery-card").textContent(),/Découverte terminée/);
 assert.equal(await dailyPage.evaluate(()=>Object.keys(JSON.parse(localStorage.getItem("nihongo-open:/")).learning.introduced).length),4);
 assert.equal(await dailyPage.evaluate(()=>JSON.parse(localStorage.getItem("nihongo-open:/")).learning.limit),3);
 await dailyContext.close();
 // A second paired device may have a stale local quota. Never open fresh cards before its cloud fetch returns.
 await ctx.close();
 const quotaContext=await browser.newContext({viewport:{width:390,height:844},serviceWorkers:"block"});
 await mockApi(quotaContext,true,900);
 const now=new Date(),day=now.getFullYear()+"-"+String(now.getMonth()+1).padStart(2,"0")+"-"+String(now.getDate()).padStart(2,"0");
 const words=["harau","kariru","kasu"];
 remote={schema:1,events:[],learning:[{key:"limit",value:3,changed:1},...words.flatMap(id=>[
  {key:"introduced|"+id,value:day,changed:1},
  ...["fr_ja","ja_fr"].map(t=>({key:"review|"+id+"|"+t,value:{last:day,due:day,interval:1},changed:1}))
 ])],custom:[],settings:null,changed:0};
 await quotaContext.addInitScript(k=>{localStorage.setItem(k,"Akiko/nihongo-progress:github_pat_example")},configKey);
 const quotaPage=await quotaContext.newPage();quotaPage.on("pageerror",e=>errors.push(e.message));
 await quotaPage.goto(app);
 await quotaPage.locator("#learning-daily").click();
 await quotaPage.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 await quotaPage.waitForFunction(()=>!document.getElementById("discovery-card").hidden);
 assert.match(await quotaPage.locator("#discovery-card").textContent(),/Aucun nouveau verbe/);
 await quotaPage.locator("#learning-back").click();
 assert.equal(await quotaPage.locator("#home-today .today-word").count(),3);
 assert.match(await quotaPage.locator("#home-today").textContent(),/Harau/);
 assert.match(await quotaPage.locator("#home-today").textContent(),/Kariru/);
 assert.match(await quotaPage.locator("#home-today").textContent(),/Kasu/);
 assert.equal(await quotaPage.evaluate(()=>Object.keys(JSON.parse(localStorage.getItem("nihongo-open:/")).learning.introduced).length),3);
 await quotaContext.close();
 // Do not permit public repositories and do not store an unverified credential.
 const second=await browser.newContext({viewport:{width:390,height:844},serviceWorkers:"block"});
 await mockApi(second,false);const other=await second.newPage();other.on("pageerror",e=>errors.push(e.message));
 await other.goto(app);await other.locator("#sync").click();
 await other.locator("#connection-owner").fill("Other");
 await other.locator("#device-label").fill("github_pat_example");
 const prior=writes;await other.locator("#pair").click();
 await other.waitForFunction(()=>document.getElementById("pair-result").textContent==="Le dépôt de progression doit être privé.");
 assert.equal(await other.evaluate(k=>localStorage.getItem(k),configKey),null);
 assert.equal(writes,prior);await second.close();
 // Optimized duration is independent of the manual series length.
 const smartContext=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:"block"});
 await smartContext.addInitScript(ids=>{
  const now=new Date(),day=now.getFullYear()+"-"+String(now.getMonth()+1).padStart(2,"0")+"-"+String(now.getDate()).padStart(2,"0");
  localStorage.setItem("nihongo-open:/",JSON.stringify({learning:{limit:3,priority:[],reviews:{},introduced:Object.fromEntries(ids.map(id=>[id,day])),program:{preset:"all",levels:[],forms:["fr_ja","ja_fr","te"]}}}));
 },CATALOGUE.slice(0,15).map(v=>v.id));
 const smartPage=await smartContext.newPage();smartPage.on("pageerror",e=>errors.push(e.message));
 await smartPage.goto(app);
 await smartPage.locator('button[data-view="train"]').click();
 assert.match(await smartPage.locator('#smart-duration option[value="short"]').textContent(),/12 questions/);
 assert.match(await smartPage.locator('#smart-duration option[value="medium"]').textContent(),/24 questions/);
 assert.match(await smartPage.locator('#smart-duration option[value="optimal"]').textContent(),/40 questions/);
 await smartPage.locator("#smart-duration").selectOption("short");
 await smartPage.locator("#smart-start").click();
 assert.match(await smartPage.locator("#counter").textContent(),/1 \/ 12/);
 assert.equal(await smartPage.locator("#length").inputValue(),"10");
 await smartPage.locator("#skip").click();
 await smartPage.locator("#submit").click();
 assert.match(await smartPage.locator("#counter").textContent(),/2 \/ 13/);
 // Every initially missed question gets one extra recall, including the last.
 for(let i=1;i<24;i++){
  await smartPage.locator("#skip").click();
  await smartPage.locator("#submit").click();
 }
 assert.match(await smartPage.locator("#counter").textContent(),/24 \/ 24/);
 assert.match(await smartPage.locator("#word").textContent(),/Série terminée/);
 assert.equal(await smartPage.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+5),true);
 await smartContext.close();
 assert.deepEqual(errors,[]);
 console.log("Mobile pairing, persistence, renewal, public repository rejection: OK");
}finally{await browser.close()}
