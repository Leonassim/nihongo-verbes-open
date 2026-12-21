import {allowed,conjugate,matches,romaji,french} from "./engine.mjs";
import {extraSenses} from "./senses.mjs";

const kana=Object.fromEntries("a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo ya yu yo ra ri ru re ro wa wo ga gi gu ge go za ji zu ze zo da de do ba bi bu be bo pa pi pu pe po".split(" ").map((r,i)=>[r,"あ い う え お か き く け こ さ し す せ そ た ち つ て と な に ぬ ね の は ひ ふ へ ほ ま み む め も や ゆ よ ら り る れ ろ わ を が ぎ ぐ げ ご ざ じ ず ぜ ぞ だ で ど ば び ぶ べ ぼ ぱ ぴ ぷ ぺ ぽ".split(" ")[i]]));
for(const [r,k] of Object.entries({ky:"き",sh:"し",ch:"ち",ny:"に",hy:"ひ",my:"み",ry:"り",gy:"ぎ",j:"じ",by:"び",py:"ぴ"}))for(const [v,small] of Object.entries({a:"ゃ",u:"ゅ",o:"ょ"}))kana[r+v]=k+small;
export const toHiragana=text=>text.replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-96));
export const toKatakana=text=>text.replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96));
export function hiragana(text){
 let rest=romaji(text),out="";
 while(rest){
  if(rest.startsWith("tch")||/^([bcdfghjkpqrstvwxyz])\1/.test(rest)){out+="っ";rest=rest.slice(1);continue}
  if(/^n(?:$|[^aiueoy])/.test(rest)){out+="ん";rest=rest.slice(1);continue}
  const syllable=[3,2,1].map(n=>rest.slice(0,n)).find(s=>kana[s]);if(!syllable)return text;
  out+=kana[syllable];rest=rest.slice(syllable.length);
 }
 return out;
}
export function writtenForms(verb,target){
 const reading=hiragana(conjugate(verb)[target]),dictionary=hiragana(verb.romaji);
 if(target==="group"||target==="ja_fr")return [conjugate(verb)[target]];
 return [...new Set(verb.japonais.split("/").map(s=>s.trim()).filter(Boolean).map(spelling=>{
  if(target==="dict"||target==="fr_ja")return spelling;
  if(verb.romaji==="kuru"&&spelling==="来る")return "来"+reading.slice(1);
  const suffix=spelling.match(/[ぁ-ゖ]+$/)?.[0];
  if(suffix&&dictionary.endsWith(suffix)){
   const prefix=dictionary.slice(0,-suffix.length);if(reading.startsWith(prefix))return spelling.slice(0,-suffix.length)+reading.slice(prefix.length);
  }
  return reading;
 }).concat(reading))];
}
export function display(verb,target,script){
 const roman=conjugate(verb)[target],reading=hiragana(roman),written=writtenForms(verb,target)[0];
 if(target==="ja_fr"||target==="group")return {text:roman,reading:""};
 if(script==="hiragana")return {text:reading,reading:""};
 if(script==="katakana")return {text:toKatakana(reading),reading:""};
 if(script==="kanji"||script==="furigana"||script==="furigana_fr")return {text:written,reading:script!=="kanji"&&written!==reading?reading:""};
 return {text:roman,reading:""};
}
export function matchesWriting(input,verb,target,script="all"){
 if(target==="ja_fr"||target==="group")return matches(input,verb,target);
 const japanese=/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u.test(input);
 if((script==="japanese"&&!japanese)||(script==="romaji"&&japanese))return false;
 if(matches(input,verb,target))return true;
 const normalized=romaji(toHiragana(input));
 return writtenForms(verb,target).some(form=>romaji(toHiragana(form))===normalized);
}

const searchKey=text=>romaji(toHiragana(text.normalize("NFKC")));
const searchCache=new WeakMap();
function searchIndex(verb){
 if(searchCache.has(verb))return searchCache.get(verb);
 const values=[verb.romaji,verb.japonais,...verb.japonais.split("/")];
 for(const [target,roman] of Object.entries(conjugate(verb))){
  if(["group","fr_ja","ja_fr"].includes(target)||!allowed(verb,target))continue;
  values.push(roman,hiragana(roman),...writtenForms(verb,target),roman.replace(/shi/g,"si").replace(/chi/g,"ti").replace(/tsu/g,"tu").replace(/fu/g,"hu"));
 }
 if(verb.groupe===3&&verb.romaji.endsWith("suru")){
  const seyo=verb.romaji.slice(0,-4)+"seyo";
  values.push(seyo,hiragana(seyo),...writtenForms(verb,"imp").filter(x=>x.endsWith("しろ")).map(x=>x.slice(0,-2)+"せよ"));
 }
 const index={forms:[...new Set(values.map(searchKey))],gloss:french(verb.francais+" "+(extraSenses(verb)?.sens||""))};
 searchCache.set(verb,index);return index;
}
export function verbSearchRank(verb,query){
 if(!query.trim())return 0;
 const key=searchKey(query),meaning=french(query),index=searchIndex(verb);
 if(key&&index.forms.includes(key))return 0;
 if(key&&index.forms.some(form=>form.startsWith(key))||meaning&&index.gloss.includes(meaning))return 1;
 if(key&&index.forms.some(form=>form.includes(key)))return 2;
 return null;
}
export const verbSearchMatches=(verb,query)=>verbSearchRank(verb,query)!==null;
