export class RecallCoach {
 constructor(){this.reset()}
 reset(){this.hints=0;this.revealed=false}
 hint(romaji,cue=""){this.hints++;if(this.hints===1&&cue)return cue;const length=Math.min(Math.max(1,romaji.length-1),cue||this.hints===1?2:4);if(this.hints>=3||romaji.length<=1){this.revealed=true;return romaji}return romaji.slice(0,length)+"…"}
 check(correct){if(correct&&!this.hints&&!this.revealed)return "independent";this.revealed=true;return correct?"assisted":"retry"}
}
export function mixedQuestions(today,older,difficult=new Set(),limit=2){
 const newWords=[...new Map(today.map(v=>[v.id,v])).values()],ids=new Set(newWords.map(v=>v.id));
 const familiar=[...new Map(older.map(v=>[v.id,v])).values()].filter(v=>!ids.has(v.id)).slice(0,limit),mixed=[];
 newWords.forEach((v,i)=>{mixed.push(v);if(familiar[i])mixed.push(familiar[i])});
 const question=(v,t)=>({v,t,s:t==="fr_ja"?"fr":"dict"});
 return ["ja_fr","fr_ja"].flatMap(t=>mixed.map(v=>question(v,t))).concat(newWords.filter(v=>difficult.has(v.id)).map(v=>question(v,"fr_ja")));
}
