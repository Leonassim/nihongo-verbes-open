import {enabled} from "./program.mjs";
import {extraSenses} from "./senses.mjs";
import {adaptiveQuestion} from "./adaptive.mjs";
export const FORMS={dict:"Dictionnaire",te:"TE",masu:"MASU",nai:"NAI",masen:"MASEN",ta:"TA",mashita:"MASHITA",masendeshita:"MASEN DESHITA",nakatta:"NAKATTA",vol:"Volitif",caus:"Causatif",imp:"Impératif",tara:"TARA",tari:"TARI",pot:"Potentiel",pass:"Passif",causpass:"Causatif-passif",ba:"Conditionnel BA",group:"Groupe",fr_ja:"Français → japonais",ja_fr:"Japonais → français"};
export const CORE=["dict","te","masu","nai","masen","ta"];
const endings={tsu:["chi","ta","to","te","tte"],ru:["ri","ra","ro","re","tte"],ku:["ki","ka","ko","ke","ite"],gu:["gi","ga","go","ge","ide"],su:["shi","sa","so","se","shite"],nu:["ni","na","no","ne","nde"],bu:["bi","ba","bo","be","nde"],mu:["mi","ma","mo","me","nde"],u:["i","wa","o","e","tte"]};
export function conjugate(v){
 const d=v.romaji, g=v.groupe;let stem,te,nai,vol,caus,imp,pot,pass,ba;
 if(g===3){if(d==="kuru"){[stem,te,nai,vol,caus,imp]=["ki","kite","konai","koyou","kosaseru","koi"]}else{const p=d.slice(0,-4);[stem,te,nai,vol,caus,imp]=["shi","shite","shinai","shiyou","saseru","shiro"].map(s=>p+s)}}
 else if(g===2){const p=d.slice(0,-2);[stem,te,nai,vol,caus,imp]=[p,p+"te",p+"nai",p+"you",p+"saseru",p+"ro"]}
 else{const end=Object.keys(endings).find(e=>d.endsWith(e));if(!end)throw Error("Verbe invalide");const p=d.slice(0,-end.length),[i,a,o,e,t]=endings[end];[stem,te,nai,vol,caus,imp]=[p+i,p+t,p+a+"nai",p+o+"u",p+a+"seru",p+e];if(d==="iku")te="itte";if(d==="aru")nai="nai";}
 if(g===1){const end=Object.keys(endings).find(e=>d.endsWith(e)),p=d.slice(0,-end.length),[,a,,e]=endings[end];[pot,pass,ba]=[p+e+"ru",p+a+"reru",p+e+"ba"];if(["irassharu","ossharu","kudasaru","nasaru","gozaru"].includes(d)){stem=d.slice(0,-2)+"i";if(d!=="gozaru")imp=stem}}
 else if(g===2){const p=d.slice(0,-2);pot=pass=p+"rareru";ba=p+"reba"}
 else if(d==="kuru"){pot=pass="korareru";ba="kureba"}
 else{const p=d.slice(0,-4);pot=p+"dekiru";pass=p+"sareru";ba=p+"sureba"}
 if(d==="kureru")imp="kure";
 const ta=te.slice(0,-1)+"a";
 return {dict:d,te,masu:stem+"masu",nai,masen:stem+"masen",ta,mashita:stem+"mashita",masendeshita:stem+"masen deshita",nakatta:nai.slice(0,-3)+"nakatta",vol,caus,imp,tara:ta+"ra",tari:ta+"ri",pot,pass,causpass:caus.slice(0,-2)+"rareru",ba,group:String(g),fr_ja:d,ja_fr:v.francais};
}
export const allowed=(v,t)=>!((["pot","pass","causpass"].includes(t)&&["aru","dekiru","wakaru","mieru","kikoeru"].includes(v.romaji))||(["vol","caus","imp","causpass"].includes(t)&&["aru","dekiru","wakaru","nakunaru","shinu","umareru","kowareru","mieru"].includes(v.romaji)))
const longs={ā:"aa",ī:"ii",ū:"uu",ē:"ee",ō:"ou",â:"aa",î:"ii",û:"uu",ê:"ee",ô:"ou"};
export function romaji(s){return s.normalize("NFKC").toLowerCase().replace(/[āīūēōâîûêô]/g,c=>longs[c]).replace(/[\s\-‐‑–’']/g,"")}
export function french(s){return s.toLowerCase().normalize("NFKD").replace(/\p{M}/gu,"").replace(/œ/g,"oe").replace(/æ/g,"ae").replace(/[^a-z0-9]+/g," ").trim()}
export function matches(input,v,t){if(!input.trim())return false;const n=romaji(input), f=conjugate(v);if(t==="group")return [f.group,"g"+f.group,"groupe"+f.group].includes(n);
 if(t==="ja_fr"){const plain=v.francais.replace(/\([^)]*\)/g,"");return [v.francais,plain,...plain.split(/[/;]/),...v.francais.split(/\s*\/\s*(?![^()]*\))/),...(extraSenses(v)?.sens.split(" / ")||[])].map(french).includes(french(input))}
 if(t==="fr_ja"&&v.japonais.split("/").some(x=>x.trim()&&romaji(x)===n))return true;const e=romaji(f[t]);return n===e||n===e.replace(/shi/g,"si").replace(/chi/g,"ti").replace(/tsu/g,"tu").replace(/fu/g,"hu")||(t==="imp"&&v.romaji.endsWith("suru")&&n===romaji(v.romaji.slice(0,-4)+"seyo"));}
export function rule(v,t){const f=conjugate(v);if(t==="fr_ja"||t==="ja_fr")return v.romaji+" · "+v.japonais+" · "+v.francais;
 if(t==="dict")return f.dict+" ↔ "+f.masu+" · groupe "+v.groupe;
 if(t==="ta")return "TE : "+f.te+" → TA : "+f.ta+" (te → ta, de → da).";
 if(t==="tara"||t==="tari")return "TA ("+f.ta+") + "+(t==="tara"?"ra":"ri")+".";
 if(t==="masen"||t==="mashita"||t==="masendeshita")return f.masu+" → "+f[t]+" : remplace -masu.";
 if(t==="nakatta")return f.nai+" → "+f.nakatta+" : remplace -nai par -nakatta.";
 if(v.romaji==="iku"&&t==="te")return "Exception : iku → itte.";
 if(v.romaji==="kureru"&&t==="imp")return "Exception : kureru → kure (くれ).";
 if(v.romaji==="aru"&&t==="nai")return "Exception : aru → nai.";
 return "Groupe "+v.groupe+" : "+v.romaji+" → "+f[t]+(v.groupe===1&&/(iru|eru)$/.test(v.romaji)?" (attention aux exceptions en -iru/-eru).":".");
}
export function familyRule(v,t){
 const f=conjugate(v);
 if(v.romaji==="kureru"&&t==="imp")return "Exception : kureru → kure (くれ).";
 if(t==="fr_ja"||t==="ja_fr")return rule(v,t);
 if(t==="group")return "Repère général\nGroupe 1 : terminaison en -u (attention : certains -iru / -eru).\nGroupe 2 : souvent -iru / -eru ; on enlève -ru.\nGroupe 3 : suru et kuru.\nIci : "+v.romaji+" est du groupe "+v.groupe+".";
 if(t==="dict")return "La forme dictionnaire est la base du verbe. Apprends le duo dictionnaire ↔ MASU.\nIci : "+f.dict+" ↔ "+f.masu+" (groupe "+v.groupe+").";
 if(["tara","tari"].includes(t))return "Construis d’abord la forme TA, puis ajoute "+(t==="tara"?"-ra":"-ri")+".\nIci : "+f.ta+" → "+f[t]+".";
 if(t==="nakatta")return "Construis d’abord la forme NAI, puis remplace -nai par -nakatta.\nIci : "+f.nai+" → "+f.nakatta+".";
 if(["te","ta"].includes(t)&&v.groupe===1){
  const end=Object.keys(endings).find(e=>v.romaji.endsWith(e));
  const families="う・つ・る → って / った\nむ・ぶ・ぬ → んで / んだ\nく → いて / いた\nぐ → いで / いだ\nす → して / した";
  const current=end==="u"?"う":end==="tsu"?"つ":end==="ru"?"る":end==="mu"?"む":end==="bu"?"ぶ":end==="nu"?"ぬ":end==="ku"?"く":end==="gu"?"ぐ":"す";
  return "Familles TE / TA — groupe 1\n"+families+"\nIci : "+current+" → "+f.te+" / "+f.ta+(v.romaji==="iku"?" (exception : いく → いって / いった)":"");
 }
 if(["te","ta"].includes(t))return v.groupe===2?"Groupe 2 : retirer る / -ru, puis ajouter て / -te ou た / -ta.\nIci : "+v.romaji+" → "+f.te+" / "+f.ta:"Groupe 3 : forme irrégulière à retenir.\n"+v.romaji+" → "+f.te+" / "+f.ta;
 const polite={masu:"-masu",masen:"-masen",mashita:"-mashita",masendeshita:"-masen deshita"};
 if(t in polite){
  if(v.groupe===1)return "Formes polies · groupe 1\nPasse la dernière syllabe de la ligne U à la ligne I :\nu→i · ku→ki · gu→gi · su→shi · tsu→chi\nnu→ni · bu→bi · mu→mi · ru→ri\nPuis ajoute "+polite[t]+".\nIci : "+v.romaji+" → "+f[t]+".";
  if(v.groupe===2)return "Formes polies · groupe 2\nEnlève -ru, puis ajoute "+polite[t]+".\nIci : "+v.romaji+" → "+f[t]+".";
  return "Formes polies · groupe 3\nsuru → shi-… · kuru → ki-…\nIci : "+v.romaji+" → "+f[t]+".";
 }
 if(t==="nai"){
  if(v.romaji==="aru")return "Exception : aru → nai.";
  if(v.groupe===1)return "Forme NAI · groupe 1\nPasse la dernière syllabe de la ligne U à la ligne A :\nku→ka · gu→ga · su→sa · tsu→ta · nu→na\nbu→ba · mu→ma · ru→ra · u→wa\nPuis ajoute -nai.\nIci : "+v.romaji+" → "+f.nai+".";
  if(v.groupe===2)return "Forme NAI · groupe 2\nEnlève -ru, puis ajoute -nai.\nIci : "+v.romaji+" → "+f.nai+".";
  return "Forme NAI · groupe 3\nsuru → shinai · kuru → konai.\nIci : "+v.romaji+" → "+f.nai+".";
 }
 if(["pot","pass","causpass","ba"].includes(t)){const rules={pot:["U → E + ru","-ru → -rareru","suru → dekiru, kuru → korareru"],pass:["U → A + reru","-ru → -rareru","suru → sareru, kuru → korareru"],causpass:Array(3).fill("forme causative : -ru → -rareru"),ba:["U → E + ba","-ru → -reba","suru → sureba, kuru → kureba"]};return FORMS[t]+" · "+rules[t][v.groupe-1]+".\nIci : "+v.romaji+" → "+f[t]}
 if(t==="vol")return v.groupe===1?"Volitif · groupe 1\nPasse la dernière syllabe de la ligne U à la ligne O, puis ajoute -u.\nIci : "+v.romaji+" → "+f.vol+".":v.groupe===2?"Volitif · groupe 2\nEnlève -ru, puis ajoute -you.\nIci : "+v.romaji+" → "+f.vol+".":"Volitif · groupe 3\nsuru → shiyou · kuru → koyou.\nIci : "+v.romaji+" → "+f.vol+".";
 if(t==="caus")return v.groupe===1?"Causatif · groupe 1\nPasse la dernière syllabe à la ligne A, puis ajoute -seru (u → wa).\nIci : "+v.romaji+" → "+f.caus+".":v.groupe===2?"Causatif · groupe 2\nEnlève -ru, puis ajoute -saseru.\nIci : "+v.romaji+" → "+f.caus+".":"Causatif · groupe 3\nsuru → saseru · kuru → kosaseru.\nIci : "+v.romaji+" → "+f.caus+".";
 if(t==="imp")return v.groupe===1?"Impératif · groupe 1\nPasse la dernière syllabe de la ligne U à la ligne E.\nIci : "+v.romaji+" → "+f.imp+".":v.groupe===2?"Impératif · groupe 2\nEnlève -ru, puis ajoute -ro.\nIci : "+v.romaji+" → "+f.imp+".":"Impératif · groupe 3\nsuru → shiro · kuru → koi.\nIci : "+v.romaji+" → "+f.imp+".";
 return rule(v,t);
}
export const statsFor=(stats,v,t)=>stats[v.id+"|"+t]||{ok:0,bad:0,streak:0};
export function addEvents(base,events){const result=structuredClone(base);for(const e of events){const k=e.verb+"|"+e.form,s=result[k]??={ok:0,bad:0,streak:0};s.ok+=e.ok;s.bad+=e.bad;s.streak=e.kind==="import"?(e.bad?e.streak:s.streak+e.streak):e.ok?s.streak+1:0;}return result}
export function scheduledTargets(total,rate,forms,reverse=false){if(!forms.length&&rate)rate=100;const b=Math.floor(total*rate/100),a=Math.floor((total+1)*rate/100);return a>b?[(reverse?["ja_fr","fr_ja"]:["fr_ja","ja_fr"])[b%2]]:forms}
export function choose(bank,stats,targets,mode,recent=[],due=[],step=0,errors=false,learning={}){
 let pairs=bank.flatMap(v=>targets.filter(t=>allowed(v,t)&&enabled(learning,v,t)).map(t=>({v,t})));if(errors)pairs=pairs.filter(({v,t})=>statsFor(stats,v,t).bad&&statsFor(stats,v,t).streak<3);if(!pairs.length)return null;
 let p;for(const q of due){if(q.step<=step){p=pairs.find(({v,t})=>v.id===q.id&&t===q.t);if(p)break}}
 if(!p){const fresh=pairs.filter(({v,t})=>!recent.slice(-4).some(x=>x.id===v.id&&x.t===t)&&!recent.slice(-2).some(x=>x.id===v.id));const choices=fresh.length?fresh:pairs;const weights=choices.map(({v,t})=>Math.max(.2,(1+Math.min(statsFor(stats,v,t).bad,6)*.8)/(1+statsFor(stats,v,t).streak*1.1)));let n=Math.random()*weights.reduce((a,b)=>a+b,0);p=choices.find((_,i)=>(n-=weights[i])<=0)||choices.at(-1)}
 const {v,t}=p;let sources=t==="fr_ja"?["fr"]:t==="ja_fr"?["dict"]:mode==="mix"?["dict","masu"]:mode==="all"?["dict","masu","te","nai","masen","ta","mashita","vol"]:mode==="fr"?(t==="group"?["dict"]:["fr"]):[mode];
 sources=sources.filter(s=>s!==t&&allowed(v,s));if(!sources.length)sources=[t==="dict"?"masu":"dict"];
 return {v,t,s:sources[Math.floor(Math.random()*sources.length)]};
}
const OPT_BASE=["dict","group","te","ta","nai","masu","masen"];
const OPT_INTERMEDIATE=["mashita","nakatta","masendeshita","vol","tara","tari"];
const OPT_ADVANCED=["caus","imp"];
const OPT_TARGETS=[...OPT_BASE,...OPT_INTERMEDIATE,...OPT_ADVANCED];
const OPT_PATTERN=["weak","learning","weak","new","learning","review","weak","vocab","learning","review"];
function optimizedWins(bank,stats){return [bank.reduce((n,x)=>n+OPT_BASE.filter(t=>statsFor(stats,x,t).ok>0).length,0),bank.reduce((n,x)=>n+OPT_INTERMEDIATE.filter(t=>statsFor(stats,x,t).ok>0).length,0)]}
export function optimizedTargets(bank,stats,v,wins=optimizedWins(bank,stats)){
 const [baseWins,intermediateWins]=wins;
 const advancedBase=Math.min(14,bank.length*OPT_BASE.length),advancedIntermediate=Math.min(3,bank.length*OPT_INTERMEDIATE.length);
 return OPT_TARGETS.filter(t=>allowed(v,t)&&(OPT_BASE.includes(t)||statsFor(stats,v,t).ok+statsFor(stats,v,t).bad>0||(OPT_INTERMEDIATE.includes(t)&&baseWins>=6)||(OPT_ADVANCED.includes(t)&&baseWins>=advancedBase&&intermediateWins>=advancedIntermediate)));
}
export function optimizedPairs(bank,stats,learning){
 const wins=optimizedWins(bank,stats);
 return bank.flatMap(v=>{
  const attempted=t=>{const x=statsFor(stats,v,t);return x.ok+x.bad>0||Boolean(learning.reviews?.[v.id+"|"+t])};
  const has=t=>statsFor(stats,v,t).ok>0||Boolean(learning.mastery?.[v.id+"|"+t]);
  const base=OPT_BASE.filter(has).length,middle=OPT_INTERMEDIATE.filter(has).length;
  const ready=t=>OPT_BASE.includes(t)||["fr_ja","ja_fr"].includes(t)||attempted(t)||(OPT_INTERMEDIATE.includes(t)?base>=2:base>=4&&middle>=2);
  const targets=learning.program?.forms||[...new Set([...optimizedTargets(bank,stats,v,wins),"fr_ja","ja_fr",...Object.keys(FORMS).filter(t=>t!=="group"&&attempted(t))])].filter(ready);
  return targets.filter(t=>allowed(v,t)&&enabled(learning,v,t)).map(t=>({v,t}));
 });
}
export function chooseOptimized(bank,stats,recent=[],due=[],step=0,context=null){
 if(!bank.length)return null;
 if(context){
  const pairs=optimizedPairs(bank,stats,context.learning),asked=context.asked??recent;
  if(context.replay){
   const p=context.replay.choose(pairs,stats,context.learning,recent,context.gap,context.today);
   return p?{...p,s:p.t==="fr_ja"?"fr":p.t==="dict"?"masu":"dict"}:null;
  }
  const retry=due.filter(q=>q.step<=step+1&&asked.filter(r=>r.id===q.id&&r.t===q.t).length<2).map(q=>pairs.find(p=>p.v.id===q.id&&p.t===q.t)).find(Boolean);
  const index=asked.length;
  const candidate=adaptiveQuestion(pairs,stats,context.learning,recent,index,context.gap,context.today,asked);
  const p=retry&&((index+1)%4===0||index===0||!candidate)?retry:candidate;
  return p?{...p,s:p.t==="fr_ja"?"fr":p.t==="dict"?"masu":"dict"}:null;
 }
 const vocab=OPT_PATTERN[step%OPT_PATTERN.length]==="vocab";
 if(vocab){
  const t=Math.floor(step/OPT_PATTERN.length)%2?"ja_fr":"fr_ja";
  return choose(bank,stats,[t],t==="ja_fr"?"dict":"fr",recent,due,step,false);
 }
 const wins=optimizedWins(bank,stats),unlocked=new Map(bank.map(v=>[v.id,optimizedTargets(bank,stats,v,wins)]));
 let pairs=bank.flatMap(v=>unlocked.get(v.id).map(t=>({v,t,x:statsFor(stats,v,t)})));
 for(const q of due){if(q.step<=step){const p=pairs.find(({v,t})=>v.id===q.id&&t===q.t);if(p)return {v:p.v,t:p.t,s:p.t==="dict"?"fr":"dict"}}}
 const fresh=pairs.filter(({v,t})=>!recent.slice(-4).some(x=>x.id===v.id&&x.t===t)&&!recent.slice(-2).some(x=>x.id===v.id));
 if(fresh.length)pairs=fresh;
 const kind=OPT_PATTERN[step%OPT_PATTERN.length];
 const weak=pairs.filter(({x})=>x.bad>0&&x.streak<3);
 const learning=pairs.filter(({x})=>x.ok+x.bad>0&&x.streak<3);
 const review=pairs.filter(({x})=>x.streak>=3);
 const next=[];
 for(const v of bank){
  const order=unlocked.get(v.id);
  const t=order.find(k=>statsFor(stats,v,k).streak<1);
  if(t){const p=pairs.find(q=>q.v.id===v.id&&q.t===t);if(p)next.push(p)}
 }
 let choices=kind==="weak"?weak:kind==="learning"?learning:kind==="review"?review:next;
 choices=choices.length?choices:(weak.length?weak:learning.length?learning:next.length?next:review.length?review:pairs);
 if(!choices.length)return null;
 const weights=choices.map(({t,x})=>{
  const importance={dict:1.8,group:1.35,te:1.6,ta:1.4,nai:1.4,masu:1.15,masen:1,mashita:.8,nakatta:.9,masendeshita:.65,vol:.8,tara:.9,tari:.9,caus:.55,imp:.45}[t]||1;
  return importance*(1+Math.min(x.bad,5)*.8)/(1+Math.max(0,x.streak-1)*.5);
 });
 let n=Math.random()*weights.reduce((a,b)=>a+b,0),p=choices.find((_,i)=>(n-=weights[i])<=0)||choices.at(-1);
 let s=p.t==="dict"?(statsFor(stats,p.v,"masu").ok?"masu":"fr"):"dict";
 return {v:p.v,t:p.t,s};
}
