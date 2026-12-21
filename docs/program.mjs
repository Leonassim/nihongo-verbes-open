export const VOCAB=["fr_ja","ja_fr"];
export const LEVELS=["N5","N4","N3","N2","N1"];
export function selected(verbs,metadata,preset,levels=[]){
 if(preset==="jlpt")return verbs.filter(v=>levels.includes(metadata[v.id]?.difficulte));
 if(["beginner","daily"].includes(preset))return [...verbs].sort((a,b)=>(metadata[a.id]?.frequence||3)-(metadata[b.id]?.frequence||3)||Number(b.essentiel)-Number(a.essentiel)||a.lecon-b.lecon||(a.id<b.id?-1:a.id>b.id?1:0)).slice(0,preset==="beginner"?100:500);
 return verbs;
}
export function inProgram(learning,verbs,metadata,custom=[]){
 const p=learning.program;if(!p)return verbs;
 const ids=new Set([...selected(verbs,metadata,p.preset,p.levels).map(v=>v.id),...custom,...Object.entries(learning.added||{}).filter(([,v])=>v).map(([id])=>id)]);return verbs.filter(v=>ids.has(v.id));
}
export const enabled=(learning,v,t)=>(!learning.program||learning.program.forms.includes(t))&&!learning.mastery?.[v.id+"|"+t];
export const known=(learning,v)=>VOCAB.every(t=>learning.mastery?.[v.id+"|"+t]);
export function declare(learning,verbs,targets,value,allowed){
 learning.mastery??={};for(const v of verbs)for(const t of targets)if(allowed(v,t))learning.mastery[v.id+"|"+t]=Boolean(value);
}
