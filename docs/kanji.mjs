import {KANJI} from "./kanji-data.mjs";

let popup=null,active=null;

export function closeKanji(){
 if(active)active.setAttribute("aria-expanded","false");
 popup?.remove();popup=null;active=null;
}

function openKanji(button,character){
 if(active===button){closeKanji();return}
 closeKanji();
 const [meaning,on,onRoman,kun,kunRoman]=KANJI[character]||["Fiche à compléter","","","",""];
 popup=document.createElement("section");popup.className="kanji-popup";
 popup.setAttribute("role","region");popup.setAttribute("aria-label","Informations sur "+character);
 const title=document.createElement("strong");title.textContent=character+" · "+meaning;
 const close=document.createElement("button");close.type="button";close.className="kanji-close";close.textContent="×";close.setAttribute("aria-label","Fermer");close.onclick=closeKanji;
 popup.append(title,close);
 for(const [name,reading,roman] of [["On",on,onRoman],[character==="亻"?"Nom du radical":"Kun",kun,kunRoman]]){
  if(!reading)continue;
  const line=document.createElement("div");line.className="kanji-reading";line.textContent=name+" : "+reading;
  const small=document.createElement("small");small.textContent=roman;line.append(small);popup.append(line);
 }
 (button.closest("dialog")||document.body).append(popup);active=button;button.setAttribute("aria-expanded","true");
 const rect=button.getBoundingClientRect(),width=popup.offsetWidth,height=popup.offsetHeight;
 const viewport=window.visualViewport;
 const leftEdge=viewport?.offsetLeft||0,topEdge=viewport?.offsetTop||0;
 const viewportWidth=viewport?.width||window.innerWidth,viewportHeight=viewport?.height||window.innerHeight;
 popup.style.left=Math.max(leftEdge+8,Math.min(rect.left,leftEdge+viewportWidth-width-8))+"px";
 popup.style.top=Math.max(topEdge+8,rect.bottom+height+8<=topEdge+viewportHeight?rect.bottom+8:rect.top-height-8)+"px";
}

export function renderKanji(element,text,enabled=true){
 if(active&&element.contains(active))closeKanji();
 if(!enabled){element.textContent=text;return}
 const fragment=document.createDocumentFragment();
 for(const char of text){
  if(!/\p{Script=Han}/u.test(char)){fragment.append(document.createTextNode(char));continue}
  const button=document.createElement("button");button.type="button";button.className="kanji-tap";button.textContent=char;
  button.setAttribute("aria-label","Kanji "+char);button.setAttribute("aria-expanded","false");
  button.addEventListener("click",event=>{event.stopPropagation();openKanji(button,char)});fragment.append(button);
 }
 element.replaceChildren(fragment);
}

document.addEventListener("click",event=>{if(popup&&!popup.contains(event.target)&&!active?.contains(event.target))closeKanji()});
document.addEventListener("keydown",event=>{if(event.key==="Escape"&&popup){event.preventDefault();event.stopPropagation();closeKanji()}},true);
document.addEventListener("scroll",closeKanji,true);
window.addEventListener("resize",closeKanji);
