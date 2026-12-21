import {addEvents} from "./engine.mjs";
const cmp=(a,b)=>a===b?0:a<b?-1:1;
const canonical=v=>JSON.stringify(v,(_,x)=>x&&typeof x==="object"&&!Array.isArray(x)?Object.fromEntries(Object.keys(x).sort().map(k=>[k,x[k]])):x);
const pairCmp=(a,b,c,d)=>cmp(a,c)||cmp(canonical(b),canonical(d));
export const empty=()=>({schema:1,events:[],learning:[],custom:[],settings:null,changed:0});
export function merge(doc,payload){
 if(doc.schema!==1)throw Error("Version incompatible");
 const events=new Map(doc.events.map(e=>[e.id,e]));
 for(const e of payload.events||[]){const old=events.get(e.id);if(!old||pairCmp(e.rev||0,e,old.rev||0,old)>0)events.set(e.id,e)}
 const learning=new Map(doc.learning.map(e=>[e.key,e]));
 for(const e of payload.learning||[]){const old=learning.get(e.key);if(!old||(e.key.startsWith("introduced|")?e.value<old.value:pairCmp(e.changed,e.value,old.changed,old.value)>0))learning.set(e.key,e)}
 const custom=new Map(doc.custom.map(e=>[e.id,e]));
 for(const e of payload.custom||[]){const old=custom.get(e.id);if(!old||cmp(canonical(e),canonical(old))>0)custom.set(e.id,e)}
 let {settings,changed}=doc;
 if(payload.settings!=null&&pairCmp(payload.changed||0,payload.settings,changed,settings)>0){settings=payload.settings;changed=payload.changed}
 return {schema:1,events:[...events.values()].sort((a,b)=>a.at-b.at||cmp(a.id,b.id)),learning:[...learning.values()].sort((a,b)=>cmp(a.key,b.key)),custom:[...custom.values()].sort((a,b)=>cmp(a.id,b.id)),settings,changed};
}
export function snapshot(d){return {stats:addEvents({},d.events),history:d.events,learning:d.learning,custom:d.custom,verbs:[],settings:d.settings,changed:d.changed}}
export function parse(value){const i=value.indexOf(":"),repo=value.slice(0,i),token=value.slice(i+1);if(i<0||! /^[A-Za-z0-9_-]+\/[A-Za-z0-9_.-]+$/.test(repo)||! /^[A-Za-z0-9_]+$/.test(token))throw Error("Format : propriétaire/dépôt:jeton GitHub");return {repo,token}}
export class HTTPError extends Error{constructor(status){super("GitHub : HTTP "+status);this.status=status}}
async function api(token,path,body){const r=await fetch("https://api.github.com"+path,{method:body?"PUT":"GET",redirect:"error",cache:"no-store",headers:{Authorization:"Bearer "+token,Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28",...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});if(!r.ok)throw new HTTPError(r.status);return r.json()}
function encode(s){const bytes=new TextEncoder().encode(s);let bin="";for(let i=0;i<bytes.length;i+=8192)bin+=String.fromCharCode(...bytes.subarray(i,i+8192));return btoa(bin)}
function decode(s){return new TextDecoder().decode(Uint8Array.from(atob(s),x=>x.charCodeAt(0)))}
export async function syncGit(config,payload={},transport=api){
 const {repo,token}=parse(config),root="/repos/"+repo;
 if((await transport(token,root)).private!==true)throw Error("Le dépôt de progression doit être privé.");
 const path=root+"/contents/progress.json";
 for(let i=0;i<5;i++){
  let doc,sha;
  try{const r=await transport(token,path);doc=JSON.parse(decode(r.content));sha=r.sha}catch(e){if(e.status!==404)throw e;doc=empty()}
  const merged=merge(doc,payload);
  if(canonical(doc)===canonical(merged))return snapshot(doc);
  try{await transport(token,path,{message:"Synchroniser la progression",content:encode(canonical(merged)),...(sha?{sha}:{})});return snapshot(merged)}catch(e){if(![409,422].includes(e.status)||i===4)throw e;await new Promise(r=>setTimeout(r,150*(i+1)))}
 }
}
