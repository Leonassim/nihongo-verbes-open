import {bankInsights,levelCoverage,forecast} from "./insights.mjs";
import {selected,inProgram,enabled,known,declare,LEVELS,VOCAB} from "./program.mjs";
import {syncGit,parse,merge,empty} from "./git-progress.mjs";
import {DEFAULT_REPO,setupLinks,composeConnection,pairingError} from "./pairing.mjs";
import {CATALOGUE} from "./catalogue.mjs";
import {memoryTip,errorMemoryTip,recallCue,recallContext,frenchPrompt} from "./mnemos.mjs";
import {RecallCoach,mixedQuestions} from "./guided.mjs";
import {lastDiscovery,resumeVerbs,recallQuestions,dailyQuestions,shuffleQuestions,retention} from "./retention.mjs";
import {extraSenses} from "./senses.mjs";
import {dashboard,mergeHistory} from "./dashboard.mjs";
import {FORMS,CORE,allowed,conjugate,matches,rule,familyRule,statsFor,addEvents,scheduledTargets,choose,chooseOptimized,optimizedPairs} from "./engine.mjs";
import {progressSummary,verbLevel} from "./progress.mjs";
import {renderKanji,closeKanji} from "./kanji.mjs";
import {display,matchesWriting,hiragana,verbSearchRank} from "./writing.mjs";
import {newLearning,localDay,personalVerbs,addCatalogue,masteryStates,editMastery,discoveries,introduce,todayVerbs,seen,vocabularyConfirmed,vocabularyLearned,vocabularyQuestions,reviewQuestions,dueQuestions,schedule,captureLearning,mergeLearning,pendingLearning} from "./learning.mjs";
import {DISCOVERY} from "./discovery-data.mjs";
import {studyGap,sessionOptions,vocabularySessionOptions,ErrorReplay} from "./adaptive.mjs";
const APP_VERSION="5.14.0";
const $=id=>document.getElementById(id);
const KEY="nihongo-open:"+new URL("./",location.href).pathname;
let config="";try{config=localStorage.getItem(KEY+":connection")||""}catch{}
const defaults={selection:"Mes essentiels",source:"Mélange dictionnaire / MASU",length:"10",targets:[...CORE],vocab_rate:"20 %"};
const deckNames={essential:"Mes essentiels",all:"Tous les verbes",new:"Jamais révisés",learning:"En apprentissage",mastered:"Consolidés",1:"1 · Se présenter",2:"2 · Recherche",3:"3 · Projets",4:"4 · Problèmes",5:"5 · Permissions",6:"6 · Instructions",7:"Pratique personnelle",8:"Nouveaux verbes"};
const modes={mix:"Mélange dictionnaire / MASU",dict:"Dictionnaire",masu:"MASU",all:"Toutes les formes connues",fr:"Français (vocabulaire)"};
let data={base:{},verbs:[],events:[],custom:[],settings:{...defaults},changed:0,dirty:false,authenticated:false};

try{Object.assign(data,JSON.parse(localStorage.getItem(KEY)||"{}"))}catch{}
data.verbs=[...new Map([...(data.verbs||[]),...CATALOGUE,...data.custom].map(v=>[v.id,v])).values()];data.authenticated=true;
data.learning={...newLearning(),...data.learning};
data.learningRecords=data.learningRecords||{};captureLearning(data.learning,data.learningRecords,0);
data.writing=["hiragana","katakana"].includes(data.writing)?"furigana":["romaji","kanji","furigana","furigana_fr"].includes(data.writing)?data.writing:"romaji";
let pairingBusy=false,busy=false,lastSyncOk=false,current=null,answered=false,total=0,hits=0,latest=null,recent=[],due=[],active="train",reverse=false,started=false,session={forms:CORE,rate:20,length:"10",mode:"mix",deck:"essential",errors:false};
function persist(){if(!KEY)return false;try{captureLearning(data.learning,data.learningRecords);localStorage.setItem(KEY,JSON.stringify(data));return true}catch{$("sync-status").textContent="Stockage local indisponible";return false}}
let statsCache=null;
function stats(){
 const history=data.history,events=data.events;
 if(!statsCache||statsCache.history!==history||statsCache.events!==events||statsCache.length!==events.length){
  statsCache={history,events,length:events.length,value:addEvents({},merge({...empty(),events:history||[]},{events}).events)};
 }
 return statsCache.value;
}
function setStatus(s){$("sync-status").textContent=s}
function qSettings(){return {selection:deckNames[$("deck").value]||defaults.selection,source:modes[$("mode").value]||defaults.source,length:$("length").value,targets:[...document.querySelectorAll("#forms input:checked")].map(x=>x.value),vocab_rate:$("vocab").value+" %"}}
function controls(){const s={...defaults,...data.settings};$("deck").value=Object.keys(deckNames).find(k=>deckNames[k]===s.selection)||"essential";$("mode").value=Object.keys(modes).find(k=>modes[k]===s.source)||"mix";$("length").value=["5","10","20","Libre"].includes(s.length)?s.length:"10";$("vocab").value=["0","20","40","60","100"].includes(String(parseInt(s.vocab_rate)))?String(parseInt(s.vocab_rate)):"20";for(const el of document.querySelectorAll("#forms input"))el.checked=s.targets?.includes(el.value)}
async function sync(options={}){if(busy||(pairingBusy&&!options.fromPair))return false;if(!config){setStatus("Local · non relié");return false}busy=true;lastSyncOk=false;$("sync").disabled=true;setStatus("Synchronisation…");
 let synchronized=false;
 try{
 captureLearning(data.learning,data.learningRecords);const learning=pendingLearning(data.learningRecords),outgoing=data.events.slice(0,400), custom=[...data.custom], dirty=data.dirty, changed=data.changed, settings={...data.settings};
 const result=await syncGit(config,{events:outgoing,custom,settings:dirty?settings:null,changed,learning});
 synchronized=true;
 const ack=new Set(outgoing.map(e=>e.id+":"+(e.rev||0)));data.events=data.events.filter(e=>!ack.has(e.id+":"+(e.rev||0)));
 data.custom=data.custom.filter(v=>!custom.some(x=>JSON.stringify(x)===JSON.stringify(v)));
 data.base=result.stats;data.personalIds=(result.custom||[]).map(v=>v.id);if(Array.isArray(result.history))data.history=result.history;data.verbs=[...new Map([...CATALOGUE,...result.custom].map(v=>[v.id,v])).values()];if(Array.isArray(result.learning)){captureLearning(data.learning,data.learningRecords);mergeLearning(data.learning,data.learningRecords,result.learning)}
 if(!data.dirty||data.changed===changed){if(dirty)data.dirty=false;if(result.settings){data.settings={...defaults,...result.settings};data.changed=result.changed||0; if(!started)controls()}}
 for(const v of data.custom){const i=data.verbs.findIndex(x=>x.id===v.id);if(i>=0)data.verbs[i]=v;else data.verbs.push(v)}
 data.syncedRepository=parse(config).repo;const saved=persist();lastSyncOk=saved;if(saved)setStatus(data.events.length?data.events.length+" réponses en attente":"Synchronisé");$("bank-count").textContent=personal().length;
 if(active==="bank")renderBank();if(active==="learning"){refreshLearning();refreshDiscoveryAfterSync()} if(active==="progress"){renderProgress();renderDevices()}if(active==="train"){renderSmartPlan();if(!started&&data.verbs.length){controls();newSession(false)}}
 return saved;
 }catch(e){setStatus("Non synchronisé · données locales");connectionStatus(pairingError(e),"error");return false}
 finally{busy=false;$("sync").disabled=false;if(synchronized&&navigator.onLine&&(data.events.length>0||data.custom.length>0||data.dirty||pendingLearning(data.learningRecords).length>0))setTimeout(sync,200)}
}
function queue(e){data.events=data.events.filter(x=>x.id!==e.id);data.events.push(e);persist();sync()}
function personal(){return personalVerbs(data.learning,stats(),data.verbs,[...data.custom.map(v=>v.id),...(data.personalIds||[])])}
const programPool=()=>inProgram(data.learning,data.verbs,DISCOVERY,[...data.custom.map(v=>v.id),...(data.personalIds||[])]);
function category(v,s){return verbLevel(v,s)}
function pool(){const s=stats();const ids=new Set(programPool().map(v=>v.id));return personal().filter(v=>ids.has(v.id)).filter(v=>!session.groups||session.groups.includes(v.groupe)).filter(v=>!session.topic||session.topic==="irregular"?["suru","kuru"].includes(v.romaji)||!session.topic:session.topic==="exceptions"?v.groupe===1&&(/(?:iru|eru)$/.test(v.romaji)||["iku","aru","irassharu","ossharu","kudasaru","nasaru","gozaru"].includes(v.romaji)):true).filter(v=>session.deck==="all"?true:session.deck==="essential"?v.essentiel||session.optimized||Boolean(data.learning.program):["new","learning","mastered"].includes(session.deck)?category(v,s)===session.deck:v.lecon==Number(session.deck))}
function counter(){const len=session.length==="Libre"?"∞":session.length;$("counter").textContent="Question "+Math.min(total+(answered?0:1),len==="∞"?Infinity:Number(len))+" / "+len+(session.optimized&&session.replay?.extra?" (+"+session.replay.extra+" rappel"+(session.replay.extra>1?"s":"")+")":"");$("score").textContent=hits+" bonne"+(hits===1?"":"s")+" réponse"+(hits===1?"":"s");$("bar").style.width=(len==="∞"||Number(len)===0?0:Math.min(100,total/Number(len)*100))+"%"}
function end(text){current=null;$("mastery-actions").classList.add("hidden");$("word").classList.remove("one-line");$("word").style.removeProperty("font-size");$("source").textContent="Série";$("word").textContent=text;$("gloss").textContent=total?hits+" / "+total+" correctes":"";$("answerform").classList.add("hidden");$("accept").classList.add("hidden");$("again").classList.remove("hidden");$("again").textContent=session.guided?"Retour au vocabulaire":session.resume?(remainingToday()?"Découvrir les nouveaux verbes":"Terminer la session"):session.daily?"Continuer en mode optimisé":(session.review||session.vocab)?"Choisir une série":"Nouvelle série";$("feedback").textContent="";$("feedback").className="";$("family-help").classList.add("hidden");counter();if(session.optimized){const plan=session.vocab?vocabPlan(session.vocab.direction,session.vocab.scope):renderSmartPlan();$("feedback").textContent=plan.due?plan.due+" rappels restent à échéance. Une autre courte série peut aider.":"À jour pour les rappels. Reviens demain ou découvre de nouveaux verbes."}}
function newSession(save=true){if(save){data.settings=qSettings();data.changed=Date.now();data.dirty=true;persist();sync()}
 session={forms:[...document.querySelectorAll("#forms input:checked")].map(x=>x.value),rate:Number($("vocab").value),length:$("length").value,mode:$("mode").value,deck:$("deck").value,errors:$("errors").checked,optimized:false,groups:selectedGroups()};
 reverse=Boolean(Object.entries(stats()).filter(([k])=>/\|(fr_ja|ja_fr)$/.test(k)).reduce((n,[k,x])=>n+x.ok+x.bad,0)%2);total=hits=0;recent=[];due=[];started=true;next();$("settings").open=false}
const durationLabels={short:"Courte",medium:"Moyenne",optimal:"Optimale"};
function smartPlan(){
 const ids=new Set(programPool().map(v=>v.id)),bank=personal().filter(v=>ids.has(v.id)),st=stats();
 return sessionOptions(optimizedPairs(bank,st,data.learning),st,data.learning);
}
function renderSmartPlan(){
 const plan=smartPlan();
 $("smart-workload").textContent=plan.due+" rappels à échéance · "+plan.new+" compétences encore non testées · rappels en plus si erreur";
 for(const option of $("smart-duration").options)option.textContent=durationLabels[option.value]+" · "+plan[option.value]+" questions";
 $("smart-start").disabled=!plan.pending;$("smart-discover").hidden=!remainingToday();
 if(!plan.pending)$("smart-workload").textContent="À jour pour l’instant. Découvre des verbes dans Vocabulaire ou révise manuellement.";
 return plan;
}
function newOptimizedSession(){
 const plan=renderSmartPlan(),duration=$("smart-duration").value;
 data.optimizedDuration=duration;persist();
 session={forms:CORE,rate:10,length:String(plan[duration]),mode:"dict",deck:"essential",errors:false,optimized:true,gap:studyGap(data.learning),asked:[],replay:new ErrorReplay(plan[duration])};
 reverse=false;total=hits=0;recent=[];due=[];started=true;
 if(active!=="train")view("train");next();$("settings").open=false;
}
function next(){closeKanji();latest=null;answered=false;$("accept").classList.add("hidden");$("again").classList.add("hidden");if(session.review){session.review=session.review.filter((q,i)=>i<total||questionEnabled(q));session.length=String(session.review.length)}if(session.length!=="Libre"&&total>=Number(session.length)){end(session.optimized&&total===0?"À jour pour l’instant":session.review?(session.review.length?"Révision terminée !":"Aucun verbe à réviser"):"Série terminée !");return}
 const targets=scheduledTargets(total,session.rate,session.forms,reverse);if(!targets.length){end("Choisis une forme");return}
 const selected=pool(), st=stats();current=session.review?session.review[total]:session.vocab?session.replay.choose(vocabPairs(session.vocab.direction,session.vocab.scope),st,data.learning,recent,session.gap):session.optimized?chooseOptimized(selected,st,recent,due,total,{learning:data.learning,gap:session.gap,asked:session.asked,replay:session.replay}):choose(selected,st,targets,session.mode,recent,due,total,session.errors,data.learning);if(!current&&!session.review&&!session.optimized)current=choose(selected,st,[...session.forms,...(session.rate?["fr_ja","ja_fr"]:[])],session.mode,recent,due,total,session.errors,data.learning);
 if(session.optimized)session.length=String(session.replay.goal);
 if(!current){if(session.optimized&&total){session.length=String(total);end("Série terminée !");return}end(personal().length?"Aucune question disponible":"Découvre d’abord des verbes dans Vocabulaire.");return}const {v,s,t}=current,f=conjugate(v);recent.push({id:v.id,t});if(session.optimized)session.asked.push({id:v.id,t});recent=recent.slice(-5);due=due.filter(x=>!(x.id===v.id&&x.t===t));
 $("source").textContent=t==="fr_ja"?"Vocabulaire · FR → JP":t==="ja_fr"?"Vocabulaire · JP → FR":s==="fr"?"Français":FORMS[s];
 renderCurrentWriting();
 $("target").textContent=t==="fr_ja"?"Le verbe japonais (dictionnaire)":t==="ja_fr"?"Que signifie ce verbe en français ?":"Donne la forme : "+FORMS[t];
 $("answerform").classList.remove("hidden");$("mastery-actions").classList.remove("hidden");$("master-word").disabled=known(data.learning,v);$("master-word").textContent=known(data.learning,v)?"Vocabulaire maîtrisé":"Je connais ce verbe";$("master-form").textContent=VOCAB.includes(t)?"Je maîtrise ce sens":"Je maîtrise cette forme";$("answer").disabled=false;$("answer").value="";$("submit").disabled=false;$("submit").textContent="Vérifier";$("skip").disabled=false;$("hint").disabled=false;$("feedback").textContent="";$("feedback").className="";$("family-help").classList.add("hidden");counter();requestAnimationFrame(()=>{$("answer").focus({preventScroll:true});if(matchMedia("(max-width: 720px)").matches)$("answer").scrollIntoView({behavior:"smooth",block:"center"})});
}
const titleCase=text=>text?text.charAt(0).toLocaleUpperCase("fr")+text.slice(1):"";
function renderWritten(element,v,target,enable=true){const form=display(v,target,data.writing);renderKanji(element,data.writing==="romaji"||target==="ja_fr"?titleCase(form.text):form.text,enable);if(form.reading){const rt=make("small",form.reading,"furigana");element.prepend(rt)}}
function renderCurrentWriting(){if(!current)return;const {v,s,t}=current;const word=$("word");word.classList.toggle("one-line",s!=="fr");if(s==="fr")word.textContent=titleCase(frenchPrompt(v));else renderWritten(word,v,s,answered);fitVerb(word);const gloss=t==="ja_fr"?recallContext(v,data.writing):s!=="fr"&&data.writing==="furigana_fr"?titleCase(v.francais):"";renderKanji($("gloss"),gloss,answered)}
function appendMemory(parent,tip){
 if(!tip)return;
 const box=make("div",undefined,"memory-tip");
 box.append(make("strong",tip.label));
 if(tip.cue)box.append(make("p",tip.cue,"memory-cue"));
 const text=make("p");renderKanji(text,tip.text);box.append(text);
 if(tip.example)box.append(make("p",tip.example,"memory-example"));
 parent.append(box);
}
function feedback(correct,expected,info){closeKanji();const el=$("feedback");el.replaceChildren();el.className=correct?"good":"bad";const title=document.createElement("strong");title.textContent=correct?"Correct !  ":"Réponse :  ";if(current){const part=make("span");renderWritten(part,current.v,current.t);title.append(part)}else title.append(document.createTextNode(expected));const p=document.createElement("p");renderKanji(p,info);el.append(title,p);if(current&&!info.includes(current.v.japonais)){const written=document.createElement("p");renderKanji(written,current.v.japonais);el.append(written)}if(current)appendMemory(el,errorMemoryTip(current.v,current.t,correct,DISCOVERY[current.v.id],extraSenses(current.v)))}
let priorReview=null;
function verify(skip=false){if(!current)return;if(answered){next();return}const val=$("answer").value;if(!skip&&!val.trim()){$("answer").focus();return}const {v,t}=current,correct=!skip&&matchesWriting(val,v,t,$("answer-writing").value);const id=crypto.randomUUID();latest={id,verb:v.id,form:t,ok:correct?1:0,bad:correct?0:1,streak:correct?1:0,rev:0,at:Date.now(),kind:"answer"};priorReview=data.learning.reviews[v.id+"|"+t];schedule(data.learning,v,t,correct);queue(latest);total++;if(correct)hits++;else due.push({id:v.id,t,step:total+3});if(session.optimized){session.replay.answer(v,t,correct);session.length=String(session.replay.goal)}answered=true;$("mastery-actions").classList.add("hidden");renderCurrentWriting();feedback(correct,conjugate(v)[t],rule(v,t));if(!["fr_ja","ja_fr","group"].includes(t)){const help=$("family-help");$("family-rule").textContent=familyRule(v,t);help.classList.remove("hidden");help.open=!correct}$("submit").textContent="Suivant";$("skip").disabled=true;$("hint").disabled=true;if(!correct&&!skip)$("accept").classList.remove("hidden");counter();$("answer").focus({preventScroll:true})}
function view(name){closeKanji();if(!data.authenticated){$("login").classList.remove("hidden");return}active=name;for(const n of ["train","learning","bank","progress"])$(n).hidden=n!==name;for(const b of document.querySelectorAll(".nav"))b.classList.toggle("active",b.dataset.view===name);if(name==="bank")renderBank();if(name==="learning")showLearning("home");else restoreExercise();if(name==="train"){renderSmartPlan();if(!started||session.review||session.vocab)newSession(false);}if(name==="progress"){renderProgress();renderDevices()}window.scrollTo(0,0);fitSoon()}
function fitVerb(el){
 if(!el)return;
 el.style.removeProperty("font-size");
 if(!el.matches(".one-line,.fit-verb")||!el.clientWidth)return;
 const size=parseFloat(getComputedStyle(el).fontSize);
 if(el.scrollWidth>el.clientWidth){
  el.style.fontSize=Math.max(15,Math.floor(size*el.clientWidth/el.scrollWidth*.98))+"px";
 }
}
function fitVisible(){
 const elements=[...document.querySelectorAll(".one-line,.fit-verb")].filter(el=>el.getClientRects().length);
 // Batch writes and measurements to avoid repeated layout recalculation.
 for(const el of elements)el.style.removeProperty("font-size");
 const sizes=elements.map(el=>{const w=el.clientWidth,sw=el.scrollWidth;return w&&sw>w?Math.max(15,Math.floor(parseFloat(getComputedStyle(el).fontSize)*w/sw*.98))+"px":null});
 elements.forEach((el,i)=>{if(sizes[i])el.style.fontSize=sizes[i]});
}
let fitFrame=0;function fitSoon(){cancelAnimationFrame(fitFrame);fitFrame=requestAnimationFrame(fitVisible)}
window.addEventListener("resize",fitSoon);
if("ResizeObserver" in window){new ResizeObserver(fitSoon).observe(document.querySelector("main"))}
function make(tag,txt,cls){const el=document.createElement(tag);if(txt!==undefined)el.textContent=txt;if(cls)el.className=cls;return el}
let discoveryIndex=null,dailyDiscovery=false,learningScreen="home",discoveryCap=null,discoveryDay=null,discoveryBefore=new Set(),discoveryShown=null,quotaWaiting=false;
function action(text,handler,secondary=false){const button=make("button",text,secondary?"secondary":undefined);button.type="button";button.onclick=handler;return button}
function restoreExercise(){if($("exercise-shell").parentElement!==$("train"))$("train-exercise-anchor").before($("exercise-shell"))}
function showLearning(screen){closeKanji();learningScreen=screen;const panels={home:"learning-home",setup:"learning-review-setup",extra:"learning-discovery-setup",preferences:"learning-pref-panel",discovery:"discovery-card",exercise:"learning-exercise"};for(const [k,id] of Object.entries(panels))$(id).hidden=k!==screen;$("learning-title").textContent={home:"Vocabulaire",setup:"Révision du vocabulaire",extra:"Découvrir",preferences:"Préférences",discovery:"Découvrir",exercise:"Révision"}[screen];$("learning-back").hidden=screen==="home";if(screen==="exercise")$("learning-exercise").append($("exercise-shell"));else restoreExercise();refreshLearning();window.scrollTo(0,0)}
function dailyQueue(){return dailyQuestions(data.learning,programPool(),stats())}
function remainingToday(){return discoveries(data.learning,programPool(),stats(),DISCOVERY).length}
function refreshLearning(){
 refreshProgram();$("bank-count").textContent=personal().length;updateResume();
 if(learningScreen==="home"){
  const n=new Set(dailyQueue().map(q=>q.v.id)).size,remaining=remainingToday(),today=todayVerbs(data.learning,data.verbs);
  $("home-daily").textContent=quotaWaiting?"Synchronisation des découvertes…":n||remaining?n+" à revoir · "+remaining+" à découvrir":"Objectif du jour atteint";
  const list=$("home-today");list.replaceChildren();
  const head=make("span","Découverts aujourd’hui · "+today.length+(today.length>data.learning.limit?" (objectif : "+data.learning.limit+")":" / "+data.learning.limit),"today-heading");list.append(head);
  if(!today.length)list.append(make("span","Aucun pour l’instant.","today-empty"));
  else for(const v of today){const item=make("span",undefined,"today-word");item.append(make("strong",titleCase(v.romaji)+" · "+v.japonais),make("small",titleCase(v.francais)));list.append(item)}
 }else if(learningScreen==="setup")updateReviewSetup();else if(learningScreen==="preferences")updatePreferences();
}
async function withFreshQuota(action){
 if(quotaWaiting)return;
 if(!config){action();return}
 const screen=learningScreen;quotaWaiting=true;
 for(const id of ["learning-daily","learning-extra-start","again"])$(id).disabled=true;
 $("quota-status").textContent="Vérification des découvertes synchronisées…";refreshLearning();
 let ok=false;
 try{
  if(busy){while(busy)await new Promise(r=>setTimeout(r,50));ok=lastSyncOk}
  else ok=await sync();
  if(active!=="learning"||learningScreen!==screen)return;
  if(ok||confirm("La synchronisation est indisponible. Continuer avec le quota local ? Les découvertes faites sur un autre appareil peuvent manquer."))action();
 }finally{
  quotaWaiting=false;for(const id of ["learning-daily","learning-extra-start","again"])$(id).disabled=false;
  $("quota-status").textContent="";if(active==="learning")refreshLearning();
 }
}
function refreshDiscoveryAfterSync(){
 if(learningScreen==="discovery"&&discoveryShown&&!discoveryCandidates().some(v=>v.id===discoveryShown)){
  discoveryShown=null;renderDiscovery();
 }
}
function updateResume(){const prev=lastDiscovery(data.learning,data.verbs),b=$("learning-previous-setup");b.disabled=!prev.verbs.length;b.textContent=prev.day?`Dernière découverte · ${prev.day.slice(8)}/${prev.day.slice(5,7)} (${prev.verbs.length})`:"Dernière découverte"}
function batchHistory(){return todayVerbs(data.learning,data.verbs).filter(v=>!discoveryBefore.has(v.id))}
function discoveryCandidates(){return discoveries(data.learning,programPool(),stats(),DISCOVERY,localDay(),discoveryDay===localDay()&&discoveryCap!==null?discoveryCap:data.learning.limit)}
function openDiscovery(extra=null){
 discoveryDay=localDay();discoveryBefore=new Set(todayVerbs(data.learning,data.verbs).map(v=>v.id));
 discoveryCap=extra===null?null:discoveryBefore.size+extra;discoveryShown=null;guidedDifficult.clear();
 showLearning("discovery");renderDiscovery();
}
function startResume(){const q=dailyQueue();if(!q.length){openDiscovery();return}startReview(q,false,true)}
function startPrevious(){const q=recallQuestions(lastDiscovery(data.learning,data.verbs).verbs);if(q.length)startReview(q)}
function vocabPairs(direction,scope,st=stats()){return vocabularyQuestions(data.learning,programPool(),st,direction,scope,null,localDay(),Math.random,[...data.custom.map(v=>v.id),...(data.personalIds||[])])}
function vocabPlan(direction,scope){const st=stats();return vocabularySessionOptions(vocabPairs(direction,scope,st),st,data.learning,localDay(),scope!=="due")}
function updateReviewSetup(){
 const dir=$("review-direction").value,scope=$("review-scope").value,length=$("review-length").value;
 $("direction-symbol").textContent={fr_ja:"A → あ",ja_fr:"あ → A",both:"A ↔ あ"}[dir];
 const st=stats(),pairs=vocabPairs(dir,scope,st),plan=vocabularySessionOptions(pairs,st,data.learning,localDay(),scope!=="due"),smart=Object.hasOwn(durationLabels,length);
 for(const option of $("review-length").options)if(Object.hasOwn(durationLabels,option.value))option.textContent=durationLabels[option.value]+" · "+plan[option.value]+" questions";
 $("review-scope-info").textContent=smart?(!pairs.length?(scope==="due"?"À jour ! Choisis Mes verbes pour continuer.":"Aucun verbe disponible. Vérifie la sélection et les sens activés dans ton programme."):plan.due+" rappels à échéance · "+plan.new+" non testés"+(plan[length]>plan.pending?" · Complément de consolidation":"")+" · rappels en plus si erreur"):pairs.length+" questions disponibles · Révision manuelle.";
 $("review-program-open").hidden=!!pairs.length;
 $("learning-start-review").disabled=smart?!plan[length]:!pairs.length;$("learning-today").disabled=!todayVerbs(data.learning,data.verbs).length;
}
function startVocabOptimized(direction,scope,duration){
 const plan=vocabPlan(direction,scope);
 session={vocab:{direction,scope},forms:CORE,rate:0,length:String(plan[duration]),mode:"dict",deck:"all",errors:false,optimized:true,gap:studyGap(data.learning),asked:[],replay:new ErrorReplay(plan[duration],Math.random,scope!=="due")};
 total=hits=0;recent=[];due=[];started=true;showLearning("exercise");next();
}
function updatePreferences(){const prior=$("discovery-priority"),saved=prior.value;prior.replaceChildren();const placeholder=make("option","Choisir un verbe");placeholder.value="";prior.append(placeholder);const st=stats();for(const v of data.verbs.filter(v=>!vocabularyLearned(data.learning,st,v)&&!data.learning.priority.includes(v.id)).sort((a,b)=>a.romaji.localeCompare(b.romaji))){const option=make("option",`${titleCase(v.romaji)} · ${titleCase(v.francais)}`);option.value=v.id;prior.append(option)}prior.value=[...prior.options].some(o=>o.value===saved)?saved:"";$("discovery-limit").value=String(data.learning.limit);$("prioritize").disabled=!prior.value;}
function startReview(questions,daily=false,resume=false,guided=false){questions=questions.filter(questionEnabled);session={resume,guided,forms:CORE,rate:0,length:String(questions.length),mode:"dict",deck:"all",errors:false,review:questions,daily};total=hits=0;recent=[];due=[];started=true;showLearning("exercise");next()}
function renderDiscovery(index=null){
 const history=batchHistory(),candidates=discoveryCandidates();
 discoveryIndex=index===null?history.length:Math.max(0,Math.min(index,history.length));
 const box=$("discovery-card");closeKanji();box.replaceChildren();
 const reviewing=discoveryIndex<history.length,v=reviewing?history[discoveryIndex]:candidates[0];discoveryShown=!reviewing&&v?v.id:null;
 const buttons=make("div",undefined,"learning-actions");
 if(!v){box.append(make("h2",history.length?"Découverte terminée":"Aucun nouveau verbe à découvrir"),make("p",history.length?"Retrouve maintenant ces verbes sans aide.":"Pas de nouvelle découverte prévue dans cette séance."));if(history.length)buttons.append(action("Verbe précédent",()=>renderDiscovery(history.length-1),true),action("Mémoriser ces verbes",practiceDiscovery));buttons.append(action("Retour au vocabulaire",()=>showLearning("home"),true));box.append(buttons);return}
 box.append(make("span",reviewing?`Verbe ${discoveryIndex+1} / ${history.length} · déjà découvert`:`${candidates.length} nouveau${candidates.length>1?"x verbes restants":" verbe restant"}`,"eyebrow"));
 const word=make("h2");renderWritten(word,v,"dict");box.append(word,make("p",`${titleCase(v.romaji)} · ${hiragana(v.romaji)}`,"discovery-reading"));
 const japanese=make("p");renderKanji(japanese,v.japonais);box.append(japanese,make("h3",titleCase(v.francais)));
 const metadata=DISCOVERY[v.id];if(metadata){box.append(make("p",`${metadata.contexte} · ${metadata.difficulte}`,"eyebrow"));const example=make("p");renderKanji(example,metadata.exemple);box.append(example,make("p",metadata.traduction,"gloss"))}
 const memory=memoryTip(v);appendMemory(box,memory);
 if(!metadata&&extraSenses(v)&&!memory){const example=make("p",undefined,"guided-context");renderKanji(example,extraSenses(v).note);box.append(example)}
 for(const target of ["masu","te"]){const line=make("p",`${FORMS[target]} : `);const form=make("span");renderWritten(form,v,target);line.append(form);box.append(line)}
 const previous=action("Verbe précédent",()=>renderDiscovery(discoveryIndex-1),true);previous.disabled=discoveryIndex===0;buttons.append(previous);
 if(!reviewing)buttons.append(action("Je connais déjà ce verbe",()=>{declare(data.learning,[v],VOCAB,true,allowed);persist();sync();renderDiscovery()},true));
 buttons.append(reviewing?action("Verbe suivant",()=>renderDiscovery(discoveryIndex+1)):action("Essayer sans regarder",()=>initialRecall(v)));box.append(buttons);
}
const guidedDifficult=new Set();
function practiceDiscovery(){
 const st=stats(),today=batchHistory(),older=[...resumeVerbs(data.learning,data.verbs,st).filter(v=>vocabularyConfirmed(st,v)),...data.verbs.filter(v=>vocabularyConfirmed(st,v))];
 dailyDiscovery=false;startReview(shuffleQuestions(mixedQuestions(today,older,guidedDifficult)),false,false,true);
}
function initialRecall(v){
 const coach=new RecallCoach(),box=$("discovery-card");
 const finish=()=>{if(quotaWaiting)return;if(discoveryCandidates().some(x=>x.id===v.id))introduce(data.learning,v);discoveryShown=null;persist();if(config)withFreshQuota(renderDiscovery);else renderDiscovery()};
 function render(){
  coach.reset();closeKanji();box.replaceChildren();
  box.append(make("span","Rappel actif","eyebrow"),make("h2",titleCase(frenchPrompt(v))),make("p","Retrouve la forme dictionnaire, en romaji ou en japonais."));
  const form=make("form",undefined,"guided-recall"),input=make("input");input.type="text";input.autocomplete="off";input.autocapitalize="off";input.spellcheck=false;input.setAttribute("aria-label","Réponse japonaise");
  const response=make("div",undefined,"guided-feedback");response.setAttribute("aria-live","polite");
  const controls=make("div",undefined,"learning-actions"),submit=make("button","Vérifier");submit.type="submit";
  const hint=action("Indice",()=>{
   const prefix=coach.hint(v.romaji,recallCue(v));guidedDifficult.add(v.id);if(coach.revealed)reveal("Voici le mot. Essaie ensuite de le retrouver sans aide.");else{response.textContent="Indice : "+titleCase(prefix);input.focus()}
  },true);
  const later=action("À revoir plus tard",()=>{guidedDifficult.add(v.id);finish()},true);
  const reveal=message=>{guidedDifficult.add(v.id);renderKanji(response,message+" "+titleCase(v.romaji)+" · "+v.japonais);appendMemory(response,memoryTip(v,DISCOVERY[v.id],extraSenses(v)));input.disabled=true;submit.remove();hint.remove();const retry=action("Réessayer sans aide",render);controls.prepend(retry);retry.focus()};
  form.onsubmit=e=>{e.preventDefault();if(input.disabled||!input.value.trim())return;const result=coach.check(matchesWriting(input.value,v,"fr_ja","all"));if(result==="independent"){response.textContent="Bien joué ! Tu l’as retrouvé sans aide.";response.classList.add("guided-success");input.disabled=true;controls.replaceChildren();const next=action("Continuer",finish);controls.append(next);next.focus()}else reveal(result==="assisted"?"Bien, essaie une fois sans indice.":"Pas grave, regarde le mot puis réessaie.")};
  controls.append(submit,hint,later);form.append(input,response,controls);box.append(form);input.focus();
 }
 render();
}
function renderLearningMetrics(){const st=stats(),box=$("learning-metrics"),verbs=progressScope();box.replaceChildren();for(const [label,t] of [["Compréhension","ja_fr"],["Rappel actif","fr_ja"]]){const n=verbs.filter(v=>statsFor(st,v,t).ok>0).length;const item=make("div");item.append(make("span",label),make("strong",n+" / "+verbs.length));box.append(item)}}
function selectedGroups(){return [...document.querySelectorAll("#group-filters input:checked")].map(el=>Number(el.value))}
function startTargeted(){const topic=$("targeted-topic").value,forms={irregular:Object.keys(FORMS).filter(t=>!["group","fr_ja","ja_fr"].includes(t)),exceptions:["te","ta","nai","masu","tara","tari"],te:["te","ta","tara","tari"],polite:["masu","masen","mashita","masendeshita"],nai:["nai","nakatta"],advanced:["caus","imp","vol"]}[topic];session={forms,rate:0,length:$("length").value,mode:"dict",deck:"all",errors:false,topic};total=hits=0;recent=[];due=[];started=true;next();$("targeted-settings").open=false}
let bankReverse=false,progressReverse=false;
function completions(v,st){return {vocab:["fr_ja","ja_fr"].filter(t=>statsFor(st,v,t).ok>0||data.learning.mastery?.[v.id+"|"+t]).length,conj:CORE.filter(t=>statsFor(st,v,t).streak>=3||data.learning.mastery?.[v.id+"|"+t]).length}}
function compare(a,b){return typeof a==="number"?a-b:String(a??"").localeCompare(String(b??""),"fr")}
function miniCompletion(label,n,total){const wrap=make("div",undefined,"mini-completion"),head=make("span",label+" · "+n+"/"+total),track=make("div",undefined,"mini-track"),fill=make("i");fill.style.width=n/total*100+"%";track.append(fill);wrap.append(head,track);return wrap}
function renderBankSummary(st){
 const box=$("bank-summary"),verbs=programPool();box.replaceChildren();
 const forms=(data.learning.program?.forms||Object.keys(FORMS)).filter(t=>!["group",...VOCAB].includes(t));
 const r=bankInsights(verbs,personal(),forms,st,data.learning,allowed),w=r.weak;
 const metrics=[["Verbes à découvrir",r.remaining,"Dans ton programme","bank-new"],["Formes maîtrisées",r.percent===null?"—":r.percent+" %",r.done+" / "+r.total+" formes · verbes connus","bank-vocab"],["À retravailler",w?FORMS[w.form].split(" (")[0]+" · G"+w.group:"—",w?w.bad+" erreur(s) / "+w.total+" essais"+(w.total<3?" · peu de recul":""):"Pas d’erreur à cibler","bank-forms"]];
 for(const [label,n,detail,cls] of metrics){const c=make("div",undefined,"activity-card "+cls);c.append(make("span",label),make("strong",String(n)),make("small",detail));box.append(c)}
}
let bankScope="personal",bankChecked=new Set(),bankVisible=[];
function bankEligible(){
 const own=new Set(personal().map(v=>v.id)),programIds=new Set(programPool().map(v=>v.id));
 return new Set(data.verbs.filter(v=>!(own.has(v.id)&&programIds.has(v.id))).map(v=>v.id));
}
function bankSelectionState(){
 const eligible=bankEligible(),available=new Set(data.verbs.map(v=>v.id));
 for(const id of bankChecked)if(!available.has(id))bankChecked.delete(id);
 const n=[...bankChecked].filter(id=>eligible.has(id)).length;
 $("bank-add-selected").textContent="Ajouter ("+n+")";
 $("bank-add-selected").disabled=!n;
 $("bank-mastery-selected").textContent="Maîtrise ("+bankChecked.size+")";
 $("bank-mastery-selected").disabled=!bankChecked.size;
 $("bank-select-all").disabled=!bankVisible.some(id=>!bankChecked.has(id));
 $("bank-clear").disabled=!bankChecked.size;
}
function renderBank(){
 const query=$("search").value.trim(),list=$("verb-list"),st=stats(),key=$("bank-sort").value;renderBankSummary(st);closeKanji();list.replaceChildren();
 const full=bankScope==="catalogue",level=$("bank-level").value;
 const rows=(full?data.verbs:personal()).filter(v=>level==="all"||DISCOVERY[v.id]?.difficulte===level).map(v=>({v,rank:verbSearchRank(v,query)})).filter(r=>r.rank!==null).map(r=>({...r,...completions(r.v,st)}));
 rows.sort((a,b)=>a.rank-b.rank||(bankReverse?-1:1)*(compare(a[key]??a.v[key],b[key]??b.v[key])||compare(a.v.romaji,b.v.romaji)));
 bankVisible=rows.map(r=>r.v.id);bankSelectionState();
 for(const {v,vocab,conj} of rows){
  const row=make("div",undefined,"list-item bank-item"),left=make("div"),title=make("strong",undefined,"fit-verb"),completion=make("div",undefined,"row-completions");
  renderKanji(title,titleCase(v.romaji)+"  "+v.japonais);left.append(title,make("small",titleCase(v.francais)));
  const name=make("div",undefined,"bank-name");{
   const check=make("input");check.type="checkbox";check.className="catalogue-checkbox";check.checked=bankChecked.has(v.id);check.setAttribute("aria-label","Sélectionner "+titleCase(v.romaji));check.dataset.verb=v.id;left.onclick=()=>{check.checked=!check.checked;check.dispatchEvent(new Event("change"))};left.classList.add("bank-selectable");
   check.onchange=()=>{if(check.checked)bankChecked.add(v.id);else bankChecked.delete(v.id);bankSelectionState()};name.append(check);
  }name.append(left);
  completion.append(miniCompletion("Vocabulaire",vocab,2),miniCompletion("Bases",conj,CORE.length));const button=action("Fiche · G"+v.groupe,()=>detail(v),true);button.classList.add("bank-detail");row.append(name,completion,button);list.append(row);
 }
 if(!list.children.length)list.append(make("p","Aucun verbe trouvé.","empty"));fitSoon();
}
function changeBankScope(scope){
 bankScope=scope;$("bank-personal").setAttribute("aria-pressed",String(scope==="personal"));$("bank-catalogue").setAttribute("aria-pressed",String(scope==="catalogue"));
 $("search").placeholder=scope==="catalogue"?"Catalogue : forme ou sens…":"Mes verbes : forme ou sens…";
 $("bank-selection-status").textContent="";renderBank();
}
$("lexicon-open").onclick=()=>{location.href="lexicon.html"};
$("bank-personal").onclick=()=>changeBankScope("personal");$("bank-catalogue").onclick=()=>changeBankScope("catalogue");
$("bank-select-all").onclick=()=>{for(const id of bankVisible)bankChecked.add(id);renderBank()};
$("bank-clear").onclick=()=>{bankChecked.clear();renderBank()};
$("bank-add-selected").onclick=()=>{
 const n=addCatalogue(data.learning,data.verbs,bankChecked,personal().map(v=>v.id),programPool().map(v=>v.id));
 bankChecked.clear();if(n){persist();sync();$("bank-count").textContent=personal().length}
 renderBank();$("bank-selection-status").textContent=n?n+" verbe(s) ajouté(s) à mes verbes.":"Aucun nouveau verbe sélectionné.";
};

$("bank-level").onchange=renderBank;
let bulkIds=[],bulkInitial={},bulkChanges={};
function bulkUpdateCount(){
 const words=data.verbs.filter(v=>bulkIds.includes(v.id));
 const n=words.reduce((sum,v)=>sum+Object.entries(bulkChanges).filter(([t,value])=>allowed(v,t)&&Boolean(data.learning.mastery?.[v.id+"|"+t])!==value).length,0);
 $("bulk-count").textContent=n+" compétence(s) à modifier";
 $("bulk-apply").disabled=!Object.keys(bulkChanges).length;
}
function bulkInputs(){return [...$("bulk-forms").querySelectorAll("input")]}
function bulkRender(){
 for(const input of bulkInputs()){
  const t=input.value,available=Object.hasOwn(bulkInitial,t),value=Object.hasOwn(bulkChanges,t)?bulkChanges[t]:bulkInitial[t];
  input.disabled=!available;input.checked=value===true;input.indeterminate=available&&value===null;
  input.parentElement.classList.toggle("mixed-skill",input.indeterminate);
 }
 bulkUpdateCount();
}
function bulkSetSkill(key,value){
 if(!Object.hasOwn(bulkInitial,key))return;
 if(value===bulkInitial[key])delete bulkChanges[key];else bulkChanges[key]=value;
}
function bulkSet(keys,value){for(const t of keys)bulkSetSkill(t,value);bulkRender()}
function openBulk(ids){
 bulkIds=[...new Set(ids)];if(!bulkIds.length)return;
 const words=data.verbs.filter(v=>bulkIds.includes(v.id));
 $("bulk-title").textContent=words.length+(words.length===1?" verbe sélectionné":" verbes sélectionnés");
 $("bulk-list").textContent=words.slice(0,7).map(v=>titleCase(v.romaji)).join(", ")+(words.length>7?"…":"");
 bulkInitial=masteryStates(data.learning,data.verbs,bulkIds,allowed);bulkChanges={};
 bulkRender();$("bulk-dialog").showModal();
}
$("bank-mastery-selected").onclick=()=>openBulk(bankChecked);
$("bulk-close").onclick=()=>$("bulk-dialog").close();
$("bulk-vocab").onclick=()=>bulkSet(VOCAB,true);
$("bulk-basic").onclick=()=>bulkSet(basicForms,true);
$("bulk-all").onclick=()=>bulkSet(formKeys,true);
$("bulk-none").onclick=()=>bulkSet(formKeys,false);
$("bulk-forms").onchange=e=>{bulkSetSkill(e.target.value,e.target.checked);bulkRender()};
$("bulk-apply").onclick=()=>{
 const result=editMastery(data.learning,data.verbs,bulkIds,bulkChanges,allowed);
 if(!result.words)return;
 bankChecked.clear();$("bulk-dialog").close();started=false;persist();sync();renderBank();refreshLearning();
 $("bank-selection-status").textContent=result.words+" verbes · "+result.changed+" compétences modifiées.";
};

let detailedVerb=null;
function detail(v){detailedVerb=v;closeKanji();renderWritten($("detail-title"),v,"dict");$("detail-title").classList.add("fit-verb");const box=$("detail-content");box.replaceChildren(make("p",titleCase(v.francais)+" · Groupe "+v.groupe));const writing=make("p");renderKanji(writing,v.japonais);box.append(writing);const controls=make("div",undefined,"program-preset-buttons");controls.append(action("Modifier la maîtrise",()=>{$("detail").close();openBulk([v.id])},true));box.append(controls);if(formKeys.some(t=>data.learning.mastery?.[v.id+"|"+t]))box.append(make("p",formKeys.filter(t=>data.learning.mastery?.[v.id+"|"+t]).map(t=>FORMS[t]).join(" · ")+" — déclarées maîtrisées","scope-info"));appendMemory(box,memoryTip(v));const extra=extraSenses(v);if(extra){const section=make("section",undefined,"verb-senses"),note=make("p",undefined,"sense-note");renderKanji(note,extra.note);section.append(make("h3","Autres sens et usages"),make("p",extra.sens.split(" / ").map(titleCase).join(" · ")),note);box.append(section)}const metadata=DISCOVERY[v.id];if(metadata){const example=make("p",undefined,"detail-example");renderKanji(example,metadata.exemple);box.append(example,make("p",metadata.traduction,"gloss"))}for(const k of Object.keys(conjugate(v))){if(["group","fr_ja","ja_fr"].includes(k))continue;const row=make("div",undefined,"form-row"),form=make("strong",undefined,"fit-verb");renderWritten(form,v,k);row.append(make("span",FORMS[k]),form);box.append(row)}if(!$("detail").open)$("detail").showModal();fitSoon()}
const levelName={mastered:"Consolidé",learning:"En cours",new:"Non révisé"};
let errorLimit=6,verbLimit=12;
const progressScope=()=>personal().filter(v=>$("progress-deck").value==="all"||($("progress-deck").value==="essential"?v.essentiel:v.lecon===Number($("progress-deck").value)));
const percent=(n,total)=>total?Math.round(n/total*100)+" %":"—";
function bar(counts,total,overall=false){
 const b=make("div",undefined,"stacked-bar"+(overall?" overall":""));
 b.setAttribute("role","img");
 b.setAttribute("aria-label",Object.keys(levelName).map(k=>levelName[k]+": "+counts[k]).join(", "));
 for(const k of Object.keys(levelName)){
  const segment=make("span",undefined,k);
  segment.style.width=(total?counts[k]/total*100:0)+"%";
  segment.title=levelName[k]+" : "+counts[k];
  b.append(segment);
 }
 return b;
}
function chart(target,forms,summary){
 const el=$(target);el.replaceChildren();
 for(const t of forms){
  const d=summary.byForm[t],row=make("div",undefined,"form-chart-row");
  const name=make("span",FORMS[t],"form-name"),count=make("div",undefined,"form-count");
  count.append(make("strong",String(d.mastered)),document.createTextNode(" / "+d.total));
  count.title=d.attempts?percent(d.ok,d.attempts)+" de réussite · "+d.attempts+" réponses":"Pas encore de réponses";
  row.append(name,bar(d,d.total),count);el.append(row);
 }
}
let activityPeriod="24h";
function renderActivity(){
 const d=dashboard(mergeHistory(data.history,data.events),data.learning.introduced,activityPeriod),metrics=$("activity-metrics");metrics.replaceChildren();
 for(const [label,value,detail,cls] of [["Réponses",d.total,d.distinct+" verbes distincts","volume"],["Réussite",d.rate===null?"—":d.rate+" %",d.ok+" correctes · "+d.bad+" erreurs","success"],["Découvertes",d.discovered,"Nouveaux verbes","discover"],["Vocabulaire",d.vocab,d.conj+" questions de conjugaison / groupe","vocab"]]){
  const c=make("div",undefined,"activity-card "+cls);c.append(make("span",label),make("strong",String(value)),make("small",detail));metrics.append(c);
 }
 const fmt=(at,short=false)=>new Intl.DateTimeFormat("fr-FR",activityPeriod==="24h"&&short?{hour:"2-digit",minute:"2-digit"}:{day:"numeric",month:"short"}).format(new Date(at));
 $("activity-range").textContent=fmt(d.start)+" – "+fmt(d.now);
 const chart=$("activity-chart");chart.replaceChildren();const hint=$("category-detail");
 hint.textContent="Survole ou touche une barre pour les détails.";
 const names={te_family:"Famille TE",fr_ja:"Français → japonais",ja_fr:"Japonais → français"},subtitles={te_family:"TE · TA · TARI · TARA",fr_ja:"Rappel actif",ja_fr:"Compréhension"};
 for(const c of d.categories){
  const title=names[c.form],total=c.ok+c.bad,detail=title+" : "+(total?c.ok+" correctes · "+c.bad+" erreurs · "+total+" réponses":"aucune réponse sur cette période");
  const row=make("button",undefined,"category-row"),track=make("span",undefined,"category-track"+(total?"":" no-data")),fill=make("span",undefined,"category-ok");
  fill.style.height=(total?c.ok/total*100:0)+"%";track.append(fill);
  const percentage=c.rate===null?"—":c.rate+" %";
  row.append(make("strong",percentage,"category-rate"),track,make("span",title,"category-name"),make("small",subtitles[c.form],"category-subtitle"));row.type="button";row.title=detail;row.setAttribute("aria-label",title+", "+percentage+", "+detail);
  for(const event of ["mouseenter","focus","click"])row.addEventListener(event,()=>{hint.textContent=detail});chart.append(row);
 }
 const list=$("activity-errors");list.replaceChildren();
 for(const e of d.errors.slice(0,5)){const v=data.verbs.find(v=>v.id===e.verb),row=make("div",undefined,"activity-error");const name=make("span");name.append(make("strong",v?titleCase(v.romaji)+" · "+v.japonais:e.verb),make("small",FORMS[e.form]||e.form));const track=make("div",undefined,"activity-error-track"),fill=make("i");fill.style.width=e.bad/d.errors[0].bad*100+"%";track.append(fill);row.append(name,track,make("strong",String(e.bad)));list.append(row)}
 if(!d.errors.length)list.append(make("p",d.total?"Aucune erreur sur cette période !":"Les erreurs apparaîtront ici après tes révisions.","empty"));
 $("activity-forms").textContent=d.forms.length?"Formes les plus difficiles : "+d.forms.slice(0,3).map(e=>(FORMS[e.form]||e.form)+" ("+e.bad+")").join(" · "):"";
}
for(const b of document.querySelectorAll("[data-period]"))b.onclick=()=>{activityPeriod=b.dataset.period;for(const other of document.querySelectorAll("[data-period]"))other.setAttribute("aria-pressed",String(other===b));renderActivity()};
function renderMemory(){
 const history=mergeHistory(data.history,data.events),st=stats(),now=Date.now(),days=Number($("memory-period").value);
 const r=retention(history,{...Object.fromEntries(Object.entries(data.learning.added||{}).filter(([,v])=>v)),...data.learning.introduced},data.verbs,st,now,days),box=$("memory-metrics");box.replaceChildren();
 const month=days===30?r:retention(history,{...Object.fromEntries(Object.entries(data.learning.added||{}).filter(([,v])=>v)),...data.learning.introduced},data.verbs,st,now,30);
 const vocabHistory=history.filter(e=>VOCAB.includes(e.form)&&e.at<=now),hasHistory=vocabHistory.some(e=>e.at<=now-7*86400000)&&vocabHistory.some(e=>e.at>=now-30*86400000);
 const projected=forecast(month.points,data.verbs.length,hasHistory);
 for(const [label,value,detail,cls] of [["Mémorisés durablement",r.counts.consolidated,"2 jours réussis dans chaque sens","memory-retained"],["Dans 30 jours",projected===null?"—":projected,projected===null?"Pas assez de recul":"Mémorisés, à rythme constant","memory-known"]]){
  const c=make("div",undefined,"activity-card "+cls);c.append(make("span",label),make("strong",String(value)),make("small",detail));box.append(c);
 }
 const level=LEVELS.includes(data.progressLevel)?data.progressLevel:LEVELS.find(l=>data.learning.program?.levels?.includes(l))||"N5";
 const c=make("div",undefined,"activity-card memory-level"),line=make("div",undefined,"level-indicator-head"),selector=make("select");selector.setAttribute("aria-label","Niveau affiché");selector.id="memory-level";
 for(const l of LEVELS){const o=make("option",l);o.value=l;selector.append(o)}selector.value=level;line.append(make("span","Vocabulaire connu"),selector);c.append(line);
 const coverage=levelCoverage(data.verbs,DISCOVERY,level,st,data.learning.mastery),number=make("strong",coverage.percent===null?"—":coverage.percent+" %"),detail=make("small",coverage.total?coverage.known+" / "+coverage.total+" verbes · 2 sens ou déclarés":"Niveau non renseigné");c.append(number,detail);
 selector.onchange=()=>{data.progressLevel=selector.value;persist();const v=levelCoverage(data.verbs,DISCOVERY,selector.value,st,data.learning.mastery);number.textContent=v.percent===null?"—":v.percent+" %";detail.textContent=v.total?v.known+" / "+v.total+" verbes · 2 sens ou déclarés":"Niveau non renseigné"};box.append(c);
 const graph=$("memory-chart");graph.replaceChildren();const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("viewBox","0 0 480 158");svg.setAttribute("role","img");svg.setAttribute("aria-label","Évolution : "+r.points.map(p=>new Date(p.at).toLocaleDateString("fr-FR")+": "+p.count).join(", "));
 const node=(name,attrs,text)=>{const n=document.createElementNS(svg.namespaceURI,name);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text!==undefined)n.textContent=text;svg.append(n);return n};
 const max=Math.max(1,...r.points.map(p=>p.count)),left=34,right=460,top=17,bottom=128,xy=r.points.map((p,i)=>[left+(right-left)*i/6,bottom-(bottom-top)*p.count/max]);
 for(const value of [0,max]){const y=bottom-(bottom-top)*value/max;node("line",{x1:left,x2:right,y1:y,y2:y,stroke:"#dce6e2"});node("text",{x:25,y:y+4,"text-anchor":"end",fill:"#5e7371","font-size":12},value)}
 node("polyline",{points:xy.map(p=>p.join(",")).join(" "),stroke:"#167c66",fill:"none","stroke-width":3,"stroke-linecap":"round","stroke-linejoin":"round"});
 xy.forEach(([x,y],i)=>{const dot=node("circle",{cx:x,cy:y,r:3.5,fill:"#167c66"});const title=document.createElementNS(svg.namespaceURI,"title");title.textContent=r.points[i].count+" verbes";dot.append(title)});
 for(const i of [0,6])node("text",{x:xy[i][0],y:151,"text-anchor":i===0?"start":"end",fill:"#5e7371","font-size":12},new Intl.DateTimeFormat("fr-FR",{day:"numeric",month:"short"}).format(new Date(r.points[i].at)));
 graph.append(svg);const next=resumeVerbs(data.learning,data.verbs,stats());$("memory-next").textContent=next.length?`${next.length} verbes à revoir dans les deux sens, puis de nouvelles découvertes si tu en as envie.`:"Découvre quelques verbes, à ton rythme.";$("memory-resume").textContent=next.length?"Reprendre":"Découvrir";
}
$("memory-period").onchange=renderMemory;
$("memory-resume").onclick=()=>{view("learning");dailyDiscovery=false;withFreshQuota(startResume)};
function renderProgress(){renderMemory();if($("advanced-stats").open)renderDetailedProgress()}
function renderDetailedProgress(){renderActivity();renderLearningMetrics();
 const summary=progressSummary(progressScope(),stats()),total=summary.total;
 $("mastery").textContent=summary.counts.mastered;
 $("mastery-detail").textContent="sur "+total+" verbes";
 $("core-rate").textContent=percent(summary.coreMastered,summary.coreTotal);
 $("core-detail").textContent=summary.coreMastered+" / "+summary.coreTotal+" formes";
 $("rate").textContent=percent(summary.ok,summary.attempts);
 $("attempts").textContent=summary.attempts+" réponses";
 $("practiced").textContent=(total-summary.counts.new)+" / "+total+" pratiqués";
 $("overall-bar").replaceChildren(bar(summary.counts,total,true));
 const legend=$("overall-legend");legend.replaceChildren();
 for(const k of Object.keys(levelName)){
  const l=make("span");l.append(make("i",undefined,"level-dot "+k),make("strong",String(summary.counts[k])),document.createTextNode(levelName[k]+(summary.counts[k]>1&&k!=="learning"?"s":"")));legend.append(l);
 }
 chart("form-chart",CORE,summary);
 chart("advanced-chart",Object.keys(FORMS).filter(t=>!CORE.includes(t)),summary);
 $("error-count").textContent=summary.errors.length+" point"+(summary.errors.length>1?"s":"");
 $("review").disabled=!summary.errors.length;
 const errorList=$("stats-list");errorList.replaceChildren();
 for(const {v,t,bad,streak} of summary.errors.slice(0,errorLimit)){
  const b=make("button",undefined,"list-item"),l=make("div");
  l.append(make("strong",titleCase(v.romaji)+" · "+v.japonais,"fit-verb"),make("small",FORMS[t]||t));
  b.append(l,make("div",bad+" erreur"+(bad>1?"s":"")+" · "+streak+"/3","right"));b.onclick=()=>detail(v);errorList.append(b);
 }
 if(!errorList.children.length)errorList.append(make("p",summary.attempts?"Aucune erreur à retravailler dans cette sélection.":"Tes erreurs apparaîtront ici après les premières questions.","empty"));
 $("more-errors").hidden=summary.errors.length<=errorLimit;
 renderVerbProgress(summary);fitSoon();
}
 $("advanced-stats").addEventListener("toggle",()=>{if($("advanced-stats").open&&active==="progress")renderDetailedProgress()});
function renderVerbProgress(summary=progressSummary(progressScope(),stats())){
 const query=$("progress-search").value.toLowerCase().normalize("NFD").replace(/\p{M}/gu,""),level=$("progress-level").value,el=$("verb-progress-list");el.replaceChildren();
 const rows=summary.rows.filter(({v,level:k})=>(level==="all"||level===k)&&(v.romaji+" "+v.japonais+" "+v.francais).toLowerCase().normalize("NFD").replace(/\p{M}/gu,"").includes(query));
 // Prioritize active learning, then mastered and not yet studied.
 const order={learning:0,mastered:1,new:2},key=$("progress-sort").value;rows.sort((a,b)=>(progressReverse?-1:1)*(key==="priority"?(order[a.level]-order[b.level]||b.attempts-a.attempts):compare(a[key]??a.v[key],b[key]??b.v[key]))||compare(a.v.romaji,b.v.romaji));
 for(const {v,core,mastery} of rows.slice(0,verbLimit)){
  const b=make("button",undefined,"verb-progress-row"),left=make("div"),tiles=make("div",undefined,"tiles"),count=make("span",undefined,"verb-count");
  left.append(make("span",titleCase(v.romaji)+" · "+v.japonais,"name fit-verb"),make("span",titleCase(v.francais),"meaning"));
  for(let i=0;i<CORE.length;i++){const tile=make("i",undefined,core[i]);tile.title=FORMS[CORE[i]]+" : "+levelName[core[i]];tiles.append(tile)}
  tiles.setAttribute("role","img");tiles.setAttribute("aria-label",core.map((k,i)=>FORMS[CORE[i]]+" : "+levelName[k]).join(", "));
  count.append(make("strong",String(mastery)),document.createTextNode("/6"));
  b.append(left,tiles,count);b.onclick=()=>detail(v);el.append(b);
 }
 if(!rows.length)el.append(make("p","Aucun verbe dans cette sélection.","empty"));
 $("more-verbs").hidden=rows.length<=verbLimit;fitSoon();
}
async function importProgress(file){if(!file)return;try{const p=JSON.parse(await file.text());if(!p.stats||typeof p.stats!=="object")throw Error("Fichier de progression non reconnu.");const ordered=Object.entries(p.stats).filter(([k,x])=>k.includes("|")&&FORMS[k.split("|")[1]]&&x&&Number.isInteger(x.ok)&&Number.isInteger(x.bad)&&Number.isInteger(x.streak)&&x.ok>=0&&x.bad>=0&&x.streak>=0&&x.streak<=x.ok).sort(([a],[b])=>a<b?-1:a>b?1:0).map(([k,x])=>[k,x.ok,x.bad,x.streak]);if(!ordered.length)throw Error("Pas de réponses à importer.");if(!confirm("Importer cette progression ? Importe une seule fois chaque sauvegarde distincte ; un même fichier est dédupliqué."))return;const hash=[...new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(JSON.stringify(ordered))))].map(x=>x.toString(16).padStart(2,"0")).join("");const ev=ordered.map(([key,ok,bad,streak],i)=>({id:"import_"+hash+"_"+i,verb:key.split("|")[0],form:key.split("|")[1],ok,bad,streak,rev:0,at:0,kind:"import"}));for(const e of ev)if(!data.events.some(x=>x.id===e.id))data.events.push(e);if(p.custom){for(const v of Object.values(p.custom))if(v&&v.id&&v.romaji&&v.francais){data.custom=data.custom.filter(x=>x.id!==v.id);data.custom.push(v)}}if(p.settings){data.settings={...defaults,...p.settings};data.changed=Date.now();data.dirty=true;controls()}persist();renderProgress();$("import-status").textContent="Import en attente de synchronisation…";await sync();$("import-status").textContent=data.events.length?"Import conservé localement ; synchronisation en attente.":"Progression importée et synchronisée."}catch(e){$("import-status").textContent=e.message}}
function connectionStatus(message,state=""){const el=$("pair-result");el.textContent=message;el.dataset.state=state}
function updateConnectionLinks(){
 try{
  const links=setupLinks($("connection-owner").value,$("connection-repo").value);
  $("connection-name").textContent=links.repo;
  for(const [id,url] of [["connection-create-link",links.create],["connection-token-link",links.token]]){const a=$(id);a.href=url;a.removeAttribute("aria-disabled");a.removeAttribute("tabindex")}
 }catch{
  $("connection-name").textContent=$("connection-repo").value||DEFAULT_REPO;
  for(const id of ["connection-create-link","connection-token-link"]){const a=$(id);a.removeAttribute("href");a.setAttribute("aria-disabled","true");a.tabIndex=-1}
 }
}
function renderDevices(){
 const existing=config?parse(config).repo:null;
 $("device-list").textContent=existing?"Dépôt privé : "+existing:"Progression conservée sur cet appareil.";
 $("connection-open").textContent=existing?"Gérer la connexion":"Relier mes appareils";
 if($("connection-wizard").hidden){
  const linked=Boolean(existing&&(data.syncedRepository===existing||(data.syncedRepository===undefined&&Array.isArray(data.history))));
  const panel=$("connection-panel"),progress=$("progress");
  if(linked&&progress.lastElementChild!==panel)progress.append(panel);
  else if(!linked&&progress.firstElementChild.nextElementSibling!==panel)progress.firstElementChild.after(panel);
  panel.classList.toggle("connection-bottom",linked);
 }
}
function openConnection(){
 const existing=config?parse(config).repo:null;
 if(existing){const [owner,repo]=existing.split("/");$("connection-owner").value=owner;$("connection-repo").value=repo}
 $("connection-owner").readOnly=Boolean(existing);$("connection-repo").readOnly=Boolean(existing);
 $("connection-create").hidden=Boolean(existing);$("connection-signup").hidden=Boolean(existing);
 $("connection-advanced").hidden=Boolean(existing);
 if(existing)$("connection-advanced").open=false;
 $("connection-wizard").hidden=false;$("connection-open").setAttribute("aria-expanded","true");
 connectionStatus("");updateConnectionLinks();
}
function closeConnection(){
 $("connection-wizard").hidden=true;$("connection-open").setAttribute("aria-expanded","false");
 $("device-label").value="";renderDevices();
}
async function pair(){
 if(pairingBusy||busy){connectionStatus("Une synchronisation est déjà en cours. Réessaie dans un instant.");return}
 const value=composeConnection($("connection-owner").value,$("connection-repo").value,$("device-label").value,config);
 pairingBusy=true;$("pair").disabled=true;connectionStatus("Vérification du dépôt privé…");
 try{
  await syncGit(value);
  // The first read succeeded. Lock the local profile to this repository before
  // uploading any answers; retries cannot accidentally target a different account.
  localStorage.setItem(KEY+":connection",value);config=value;
  $("device-label").value="";renderDevices();
  const ok=await sync({fromPair:true});
  if(ok){const pending=data.events.length||data.custom.length||data.dirty||pendingLearning(data.learningRecords).length;closeConnection();connectionStatus(pending?"Dépôt relié. Envoi des données en cours.":"Dépôt relié. Ta progression est synchronisée.","ok")}
  else {const reason=$("pair-result").textContent;openConnection();connectionStatus(reason||"Dépôt privé vérifié, mais la synchronisation n’a pas abouti. Réessaie.","error")}
 }finally{pairingBusy=false;$("pair").disabled=false}
}

for(const [k,name] of Object.entries(FORMS)){if(["fr_ja","ja_fr"].includes(k))continue;const l=make("label"),inp=document.createElement("input");inp.type="checkbox";inp.value=k;inp.checked=CORE.includes(k);l.append(inp,document.createTextNode(name));$("forms").append(l)}
controls();$("sync").onclick=()=>{if(config)sync();else{view("progress");openConnection();$("connection-panel").scrollIntoView({block:"start",behavior:"smooth"})}};$("toggle-settings").onclick=()=>{$("settings").open=!$("settings").open;$("toggle-settings").setAttribute("aria-expanded",String($("settings").open))};$("restart").onclick=()=>newSession();$("again").onclick=()=>newSession();$("answerform").onsubmit=e=>{e.preventDefault();verify()};$("answer").addEventListener("keydown",e=>{if(answered&&e.key==="Enter"&&!e.isComposing){e.preventDefault();next()}});$("skip").onclick=()=>verify(true);$("hint").onclick=()=>{if(current&&!answered){const {v,t}=current;$("feedback").textContent=t==="fr_ja"?(recallCue(v)||"Commence par "+v.romaji.slice(0,2)+"…"):t==="ja_fr"?"Commence par "+v.francais.slice(0,2)+"…":"Groupe "+v.groupe}};$("accept").onclick=()=>{if(!latest||latest.ok)return;latest={...latest,ok:1,bad:0,streak:1,rev:1};queue(latest);hits++;due=due.filter(d=>d.id!==latest.verb||d.t!==latest.form);feedback(true,conjugate(current.v)[current.t],rule(current.v,current.t));$("accept").classList.add("hidden");counter()};
document.querySelectorAll(".nav").forEach(b=>b.onclick=()=>view(b.dataset.view));$("search").oninput=renderBank;$("close-detail").onclick=()=>$("detail").close();$("review").onclick=()=>{const scope=$("progress-deck").value;view("train");$("deck").value=scope;$("errors").checked=true;$("vocab").value="20";document.querySelectorAll("#forms input").forEach(el=>el.checked=true);newSession()};$("import").onchange=e=>importProgress(e.target.files[0]);$("export").onclick=()=>{const blob=new Blob([JSON.stringify({stats:stats(),custom:Object.fromEntries(data.verbs.filter(v=>personal().some(p=>p.id===v.id)&&((data.personalIds||[]).includes(v.id)||data.custom.some(x=>x.id===v.id))).map(v=>[v.id,v])),settings:data.settings,history:mergeHistory(data.history||[],data.events),learning:data.learning},null,2)],{type:"application/json"});const url=URL.createObjectURL(blob),a=make("a");a.href=url;a.download="nihongo-progression-web.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};$("progress-deck").onchange=()=>{errorLimit=6;verbLimit=12;renderProgress();renderLearningMetrics()};
$("progress-search").oninput=()=>{verbLimit=12;renderVerbProgress()};
$("progress-level").onchange=()=>{verbLimit=12;renderVerbProgress()};
$("more-errors").onclick=()=>{errorLimit+=12;renderProgress()};
$("more-verbs").onclick=()=>{verbLimit+=20;renderVerbProgress()};
$("connection-owner").addEventListener("input",updateConnectionLinks);
$("connection-repo").addEventListener("input",updateConnectionLinks);
$("connection-open").onclick=()=>{$("connection-wizard").hidden?openConnection():closeConnection()};
$("connection-close").onclick=closeConnection;
$("connection-form").onsubmit=e=>{e.preventDefault();pair().catch(err=>connectionStatus(pairingError(err),"error"))};
updateConnectionLinks();renderDevices();
$("add-verb").onclick=()=>{const dialog=$("detail");$("detail-title").classList.remove("fit-verb");$("detail-title").style.removeProperty("font-size");$("detail-title").textContent="Nouveau verbe";const div=$("detail-content");div.replaceChildren();const form=make("form");for(const [name,title] of [["romaji","Dictionnaire (romaji)"],["japonais","Kanji / kana"],["francais","Signification"]]){const l=make("label",title),i=make("input");i.name=name;i.type="text";i.required=name!=="japonais";l.append(i);form.append(l)}const l=make("label","Groupe"),select=make("select");select.name="groupe";[1,2,3].forEach(g=>{const o=make("option","Groupe "+g);o.value=g;select.append(o)});l.append(select);form.append(l,make("button","Enregistrer"));form.onsubmit=e=>{e.preventDefault();const f=new FormData(form),d=String(f.get("romaji")).trim().toLowerCase();if(!/^[a-z]+(?: [a-z]+)*$/.test(d)){alert("Utilise le romaji.");return}const groupe=Number(f.get("groupe"));if(groupe===3?d!=="kuru"&&!d.endsWith("suru"):groupe===2?!/(iru|eru)$/.test(d):!d.endsWith("u")){alert("Vérifie le groupe.");return}let id=d.replace(/ /g,"_");while(data.verbs.some(v=>v.id===id))id+="_2";const v={id,romaji:d,japonais:f.get("japonais"),francais:f.get("francais"),groupe,lecon:8,essentiel:1};data.verbs.push(v);data.custom.push(v);persist();sync();dialog.close();renderBank()};div.append(form);dialog.showModal()};
window.addEventListener("online",sync);window.addEventListener("focus",sync);document.addEventListener("visibilitychange",()=>{if(!document.hidden)sync()});setInterval(()=>{if(!document.hidden && (data.events.length || data.custom.length || data.dirty || pendingLearning(data.learningRecords).length))sync()},15000);setInterval(()=>{if(!document.hidden)sync()},60000);$("login").classList.add("hidden");$("signout").hidden=true;queueMicrotask(()=>{view("learning");sync()});
$("app-version").textContent="Version "+APP_VERSION;
if("serviceWorker" in navigator){
 let registration=null,updateReady=false,hadController=!!navigator.serviceWorker.controller;
 const updateButton=$("app-update");
 navigator.serviceWorker.addEventListener("controllerchange",()=>{
  if(hadController){updateReady=true;updateButton.textContent="Actualiser";}
  hadController=true;
 });
 navigator.serviceWorker.register("./sw.js",{updateViaCache:"none"}).then(r=>{
  registration=r;updateButton.hidden=false;
  const check=()=>r.update().catch(()=>{});
  window.addEventListener("focus",check);check();
 }).catch(()=>{});
 updateButton.onclick=async()=>{
  if(updateReady){location.reload();return}
  if(!registration)return;
  updateButton.disabled=true;updateButton.textContent="Vérification…";
  try{await registration.update();if(!updateReady)updateButton.textContent=registration.installing?"Installation en cours…":"À jour";}
  catch{updateButton.textContent="Réessayer";}
  finally{updateButton.disabled=false}
 };
}
$("review-program-open").onclick=()=>$("program-open").click();
$("detail").addEventListener("close",closeKanji);
$("smart-duration").value=Object.hasOwn(durationLabels,data.optimizedDuration)?data.optimizedDuration:"medium";$("smart-duration").onchange=()=>{data.optimizedDuration=$("smart-duration").value;persist()};$("smart-start").onclick=newOptimizedSession;$("smart-discover").onclick=()=>{view("learning");withFreshQuota(()=>openDiscovery())};
$("writing").value=data.writing;
$("writing").onchange=()=>{data.writing=$("writing").value;persist();closeKanji();if((active==="train"||active==="learning"&&learningScreen==="exercise")&&current){renderCurrentWriting();if(answered&&latest)feedback(Boolean(latest.ok),conjugate(current.v)[current.t],rule(current.v,current.t))}if(active==="learning"&&learningScreen==="discovery")renderDiscovery(discoveryIndex);if(detailedVerb&&$("detail").open)detail(detailedVerb)};
for(let limit=0;limit<=20;limit++){const option=make("option",String(limit));option.value=String(limit);$("discovery-limit").append(option)}
$("discovery-limit").onchange=()=>{data.learning.limit=Number($("discovery-limit").value);persist();refreshLearning();sync()};
$("discovery-priority").onchange=()=>{$("prioritize").disabled=!$("discovery-priority").value};
$("prioritize").onclick=()=>{const id=$("discovery-priority").value;if(id&&!data.learning.priority.includes(id)){data.learning.priority.push(id);persist();refreshLearning();sync()}};
$("learning-back").onclick=()=>showLearning("home");$("learning-preferences").onclick=()=>showLearning("preferences");$("learning-setup").onclick=()=>showLearning("setup");
$("learning-discover").onclick=()=>showLearning("extra");
$("learning-extra-start").onclick=()=>{const n=Number($("learning-extra-count").value);withFreshQuota(()=>openDiscovery(n))};
$("learning-daily").onclick=()=>{dailyDiscovery=false;withFreshQuota(startResume)};
$("learning-previous-setup").onclick=startPrevious;
$("learning-today").onclick=()=>{dailyDiscovery=false;startReview(reviewQuestions(todayVerbs(data.learning,data.verbs)))};
$("learning-review").onclick=()=>{dailyDiscovery=false;startReview(dueQuestions(data.learning,programPool(),stats()))};
$("review-direction").onchange=updateReviewSetup;$("review-scope").onchange=updateReviewSetup;$("review-length").onchange=updateReviewSetup;
$("learning-start-review").onclick=()=>{const length=$("review-length").value,dir=$("review-direction").value,scope=$("review-scope").value;if(Object.hasOwn(durationLabels,length))startVocabOptimized(dir,scope,length);else {const pairs=vocabPairs(dir,scope);startReview(length==="Tous"?pairs:pairs.slice(0,Number(length)))}};
$("bank-sort").onchange=renderBank;$("bank-order").onclick=()=>{bankReverse=!bankReverse;$("bank-order").textContent=bankReverse?"↓":"↑";renderBank()};
$("progress-sort").onchange=()=>{verbLimit=12;renderVerbProgress()};$("progress-order").onclick=()=>{progressReverse=!progressReverse;$("progress-order").textContent=progressReverse?"↓":"↑";verbLimit=12;renderVerbProgress()};
$("again").onclick=()=>session.guided?showLearning("home"):session.resume?withFreshQuota(()=>remainingToday()?openDiscovery():showLearning("home")):session.daily?newOptimizedSession():(session.review||session.vocab)?showLearning("setup"):session.optimized?newOptimizedSession():newSession();
$("accept").textContent="Valider quand même";
$("accept").onclick=()=>{if(!latest||latest.ok||!current)return;const key=latest.verb+"|"+latest.form;if(priorReview)data.learning.reviews[key]=priorReview;else delete data.learning.reviews[key];schedule(data.learning,current.v,current.t,true);if(session.optimized){session.replay.accept(current.v,current.t);session.length=String(session.replay.goal)}latest={...latest,ok:1,bad:0,streak:1,rev:1};queue(latest);hits++;due=due.filter(d=>d.id!==latest.verb||d.t!==latest.form);feedback(true,conjugate(current.v)[current.t],rule(current.v,current.t));$("accept").classList.add("hidden");counter()};
$("targeted-start").onclick=startTargeted;
$("answer-writing").value=data.answerWriting||"all";$("answer-writing").onchange=()=>{data.answerWriting=$("answer-writing").value;persist()};
$("targeted-topic").value=data.targetedTopic||"irregular";$("targeted-topic").onchange=()=>{data.targetedTopic=$("targeted-topic").value;persist()};
for(const input of document.querySelectorAll("#group-filters input")){input.checked=(data.groups||[1,2,3]).includes(Number(input.value));input.onchange=()=>{data.groups=selectedGroups();persist()}}
$("detail").addEventListener("close",()=>{detailedVerb=null});
for(const [name,value] of Object.entries({autocomplete:"off",autocorrect:"off",autocapitalize:"none",spellcheck:"false",enterkeyhint:"next"}))$("answer").setAttribute(name,value);

function questionEnabled({v,t}){return enabled(data.learning,v,t)&&programPool().some(x=>x.id===v.id)}
const formKeys=Object.keys(FORMS).filter(t=>t!=="group"),basicForms=[...CORE,...VOCAB];
function checkOptions(id,keys,labels){for(const key of keys){const l=make("label"),i=make("input");i.type="checkbox";i.value=key;l.append(i,document.createTextNode(labels[key]||key));$(id).append(l)}}
const levelLabels=Object.fromEntries(LEVELS.map(t=>[t,t+" ("+selected(CATALOGUE,DISCOVERY,"jlpt",[t]).length+")"]));checkOptions("program-levels",LEVELS,levelLabels);checkOptions("master-levels",LEVELS,levelLabels);checkOptions("program-forms",formKeys,FORMS);checkOptions("master-forms",formKeys,FORMS);checkOptions("bulk-forms",[...VOCAB,...formKeys.filter(t=>!VOCAB.includes(t))],{...FORMS,fr_ja:"Français → japonais",ja_fr:"Japonais → français"});
const checked=id=>[...$(id).querySelectorAll("input:checked")].map(i=>i.value);
function setChecks(id,keys){for(const i of $(id).querySelectorAll("input"))i.checked=keys.includes(i.value)}
function refreshProgram(){const p=data.learning.program,n=programPool().length,m=Object.values(data.learning.mastery||{}).filter(Boolean).length;$("program-summary").textContent=p? n+" verbes · "+p.forms.length+" compétences · "+m+" déclarées maîtrisées": "Choisis tes verbes et formes à travailler. "+m+" compétences déclarées maîtrisées."}
function updateProgramCounts(){const preset=$("program-preset").value; $("program-levels").hidden=preset!=="jlpt";const list=selected(data.verbs,DISCOVERY,preset,checked("program-levels"));$("program-count").textContent=list.length+" verbes disponibles · niveaux et fréquence indicatifs";const levels=checked("master-levels"),forms=checked("master-forms"),words=selected(data.verbs,DISCOVERY,"jlpt",levels);$("master-count").textContent=words.length+" verbes · "+words.reduce((n,v)=>n+forms.filter(t=>allowed(v,t)).length,0)+" compétences sélectionnées";}
$("program-open").onclick=()=>{const p=data.learning.program;$("program-preset").value=p?.preset|| (personal().length?"legacy":"beginner");setChecks("program-levels",p?.levels||["N5"]);setChecks("program-forms",p?.forms||basicForms);setChecks("master-levels",[]);setChecks("master-forms",basicForms);$("program-limit").value=data.learning.limit;$("program-status").textContent="";updateProgramCounts();$("program-dialog").showModal()};
$("program-close").onclick=()=>$("program-dialog").close();
$("program-known").onclick=()=>{$("program-dialog").close();view("bank");changeBankScope("catalogue")};
$("program-form").onchange=updateProgramCounts;
$("program-basic").onclick=()=>setChecks("program-forms",basicForms);
$("program-all").onclick=()=>setChecks("program-forms",formKeys);
$("program-form").onsubmit=e=>{e.preventDefault();const preset=$("program-preset").value,levels=checked("program-levels"),forms=checked("program-forms");if(!forms.length||(preset==="jlpt"&&!selected(data.verbs,DISCOVERY,"jlpt",levels).length)){$("program-status").textContent="Sélectionne au moins une compétence et un niveau si nécessaire.";return}data.learning.program={preset,levels,forms};data.learning.limit=Number($("program-limit").value);persist();sync();$("program-dialog").close();refreshLearning()};
function bulkMaster(value){const levels=checked("master-levels"),forms=checked("master-forms");if(!levels.length||!forms.length){$("program-status").textContent="Sélectionne les niveaux et compétences à modifier.";return}const verbs=selected(data.verbs,DISCOVERY,"jlpt",levels);if(!verbs.length){$("program-status").textContent="Aucun verbe renseigné pour ces niveaux.";return}declare(data.learning,verbs,forms,value,allowed);persist();sync();refreshLearning();$("program-status").textContent=value?"Compétences déclarées maîtrisées.":"Compétences réactivées."}
$("master-apply").onclick=()=>bulkMaster(true);$("master-reset").onclick=()=>bulkMaster(false);
$("master-reset-all").onclick=()=>{if(!confirm("Réactiver toutes les compétences déclarées ? Les résultats des exercices restent inchangés."))return;for(const k of Object.keys(data.learning.mastery||{}))data.learning.mastery[k]=false;persist();sync();refreshLearning();$("program-status").textContent="Toutes les compétences sont réactivées."};
function declareCurrent(targets){if(!current||answered)return;declare(data.learning,[current.v],targets,true,allowed);if(session.review){session.review.splice(total,1);session.length=String(session.review.length)}if(session.vocab){const r=session.replay,k=current.v.id+"|"+current.t;if(r.first.has(k))r.accept(current.v,current.t);else r.base=Math.max(r.first.size,r.base-1);session.length=String(r.goal)}persist();sync();next()}
$("master-form").onclick=()=>{if(current)declareCurrent([current.t])};$("master-word").onclick=()=>{if(current&&VOCAB.includes(current.t))declareCurrent(VOCAB);else if(current){declare(data.learning,[current.v],VOCAB,true,allowed);persist();sync();$("master-word").disabled=true;$("master-word").textContent="Vocabulaire maîtrisé"}};
