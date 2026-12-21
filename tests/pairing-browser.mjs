import assert from "node:assert/strict";
import {chromium} from "playwright";
const browser=await chromium.launch({headless:true});
const app="http://127.0.0.1:8765/";
const configKey="nihongo-open:/:connection";
const ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,serviceWorkers:"block"});
const errors=[];
const page=await ctx.newPage();page.on("pageerror",e=>errors.push(e.message));
let remote=null,writes=0;
async function mockApi(context,privateRepo=true){
 await context.route("https://api.github.com/**",async route=>{
  const request=route.request(),url=new URL(request.url()),method=request.method();
  const headers={"access-control-allow-origin":"*","access-control-allow-methods":"GET,PUT,OPTIONS","access-control-allow-headers":"authorization,accept,x-github-api-version,content-type","content-type":"application/json"};
  const reply=(status,data)=>route.fulfill({status,headers,body:JSON.stringify(data)});
  if(method==="OPTIONS")return reply(200,{});
  if(!url.pathname.includes("/contents/"))return reply(200,{private:privateRepo});
  if(method==="PUT"){writes++;remote=JSON.parse(Buffer.from(request.postDataJSON().content,"base64").toString("utf8"));return reply(200,{})}
  if(remote===null)return reply(404,{message:"Not Found"});
  return reply(200,{sha:"fake",content:Buffer.from(JSON.stringify(remote)).toString("base64")});
 });
}
try{
 await mockApi(ctx);
 await page.goto(app);
 await page.locator("#sync").click();
 await page.locator("#connection-wizard").waitFor({state:"visible"});
 assert.equal(await page.locator("#connection-token-link").getAttribute("aria-disabled"),"true");
 await page.locator("#connection-owner").fill("Akiko");
 assert.match(await page.locator("#connection-token-link").getAttribute("href"),/target_name=Akiko/);
 await page.locator("#device-label").fill("github_pat_example");
 await page.locator("#pair").click();
 await page.waitForFunction(()=>document.getElementById("pair-result").textContent.includes("Dépôt relié."));
 assert.equal(await page.evaluate(k=>localStorage.getItem(k),configKey),"Akiko/nihongo-progress:github_pat_example");
 assert.ok(writes>=1);
 await page.reload();
 await page.waitForFunction(()=>document.getElementById("sync-status").textContent==="Synchronisé");
 await page.locator('button[data-view="progress"]').click();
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
 assert.deepEqual(errors,[]);
 console.log("Mobile pairing, persistence, renewal, public repository rejection: OK");
}finally{await browser.close()}
