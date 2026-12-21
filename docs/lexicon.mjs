import {CATALOGUE} from "./catalogue.mjs";
import {DISCOVERY} from "./discovery-data.mjs";
const COMMON=new Set(["news1","ichi1","spec1","spec2","gai1"]);
const french=new Map(CATALOGUE.map(v=>[v.id,v.francais]));
export const common=r=>r[4].some(p=>COMMON.has(p));
export const label=r=>(r[1].length?r[1]:[r[2][0][0]]).join(" / ");
export function matching(rows,query="",scope="common"){
 const q=query.trim().toLocaleLowerCase();
 return rows.filter(r=>(scope==="all"||scope==="common"&&common(r)||scope==="ready"&&r[5].length)&&
  (!q||[...r[1],...r[2].map(a=>a[0]),...r[6],...r[3].flatMap(s=>s[4]),...r[5].map(i=>french.get(i)||"")].some(x=>x.toLocaleLowerCase().includes(q))));
}
export async function loadLexicon(fetcher=fetch){
 const response=await fetcher("./lexicon-data/manifest.json");
 if(!response.ok)throw new Error("Manifest indisponible");
 const m=await response.json();
 if(m.schema!==1||!Array.isArray(m.parts)||!m.parts.every(x=>/^part-\d{3}\.txt$/.test(x)))throw new Error("Manifest invalide");
 const parts=[];
 // A bounded number of requests; data is not stored in localStorage.
 for(let i=0;i<m.parts.length;i+=6){
  const group=await Promise.all(m.parts.slice(i,i+6).map(async file=>{
   const r=await fetcher("./lexicon-data/"+file);if(!r.ok)throw new Error("Partie manquante");
   const bytes=Uint8Array.from(atob(await r.text()),c=>c.charCodeAt(0));
   return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).json();
  }));parts.push(...group);
 }
 const rows=parts.flat();if(rows.length!==m.entries)throw new Error("Lexique incomplet");
 return {manifest:m,rows};
}
if(typeof document!=="undefined"){
 const $=id=>document.getElementById(id),el=(tag,text)=>{const x=document.createElement(tag);if(text)x.textContent=text;return x};
 let rows=[],manifest,limit=100;
 function card(r){
  const d=el("details"),s=el("summary");
  s.append(el("strong",label(r)),el("small",r[2].map(x=>x[0]).join(" / ")),el("p",r[3][0][4].slice(0,4).join(" · ")));d.append(s);
  d.append(el("p","Romaji indicatif : "+r[6].join(" / ")),el("p","Lectures : "+r[2].map(x=>x[0]+(x[1].length?" ("+x[1].join(", ")+")":"")+(x[2]?" (kana seulement)":"")).join(" / ")),
   el("p","Priorité JMdict : "+(r[4].join(", ")||"non renseignée")));
  if(r[5].length)d.append(el("p","Fiches associées : "+r[5].map(i=>(french.get(i)||i)+(DISCOVERY[i]?.difficulte?" · "+DISCOVERY[i].difficulte:"")).join(" ; ")));
  else d.append(el("p","Fiche à préparer · JLPT non évalué"));
  for(const [pos,tags,forms,readings,gloss] of r[3]){
   const p=el("p");p.append(el("strong",gloss.join(" ; ")||"Sens anglais non renseigné"),el("span"," — "+[...pos,...tags].join(" · ")));if(forms.length||readings.length)p.append(el("small"," · Limité à : "+[...forms,...readings].join(", ")));d.append(p);
  }
  return d;
 }
 function render(){
  if(!manifest)return;const matches=matching(rows,$("query").value,$("scope").value);
  $("status").textContent=matches.length.toLocaleString("fr-FR")+" résultats · "+manifest.entries.toLocaleString("fr-FR")+" entrées · "+Math.min(matches.length,limit)+" affichés";
  $("results").replaceChildren(...matches.slice(0,limit).map(card));$("more").hidden=matches.length<=limit;
 }
 $("query").oninput=$("scope").onchange=()=>{limit=100;render()};$("more").onclick=()=>{limit+=100;render()};
 loadLexicon().then(x=>{({rows,manifest}=x);render()}).catch(()=>{$("status").textContent="Lexique indisponible. Vérifie ta connexion et recharge la page. La décompression gzip nécessite un navigateur récent."});
}
