/* VGC Stats - sezione del sito rAKings VGC. Caricata solo quando si apre il pulsante "VGC Stats".
   Legge i file in vgcstats/ (creati da vgc_stats.py). Fonte dei dati: Pokedata (dati RK9). */
(function(){
"use strict";
var BASE="vgcstats/";
/* Sorgenti dei dati: se in index.html e' impostato window.VGCS_CF (indirizzo Cloudflare) si prova prima quello, poi i file sul sito (GitHub).
   Se la prima non risponde si passa alla seconda da sola, e fra 10 minuti si riprova la prima. Senza VGCS_CF: solo il sito, come sempre. */
var BASES=[],DOWN=0,LASTSRC=-1;
(function(){var u=String(window.VGCS_CF||"").replace(/\s+/g,"");if(u){if(u.slice(-1)!=="/")u+="/";BASES.push(u)}BASES.push(BASE)})();
function dget(p,fresh){
var vm=/^([^\/]+)\//.exec(p);
if(VRB&&vm&&VRID[vm[1]])return fetch(VRB+p+(fresh?"?t="+Date.now():""),{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()});
var am=/^(\d{7})\//.exec(p);
if(ARCH&&am&&ARCHID[am[1]])return fetch(ARCH+p+(fresh?"?t="+Date.now():""),{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()});
var n=BASES.length,start=(n>1&&Date.now()<DOWN)?1:0;
function go(k){var i=(start+k)%n;
return fetch(BASES[i]+p+(fresh?"?t="+Date.now():""),{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(j){if(i===0)DOWN=0;LASTSRC=i;return j}).catch(function(e){if(i===0&&n>1)DOWN=Date.now()+600000;if(k+1<n)return go(k+1);throw e})}
return go(0)}
/* Archivio storico (seconda repo, tornei fino a settembre 2025): se window.VGCS_ARCH e' impostato, i suoi tornei si aggiungono all'elenco.
   Se non risponde, il sito funziona esattamente come prima. */
var ARCH=(function(){var u=String(window.VGCS_ARCH||"").replace(/\s+/g,"");if(u&&u.slice(-1)!=="/")u+="/";return u})(),ARCHID={};
/* Tornei VR (VR Circuit di Victory Road): stessa struttura dei regionali, in una cartella a parte della seconda repo. Se non risponde, la sezione VR resta vuota. */
var VRB=(function(){var u=String(window.VGCS_VR||"").replace(/\s+/g,"");if(u&&u.slice(-1)!=="/")u+="/";return u})(),VRID={};
var S={sx:"reg",rf:"",br:false,sec:"arc",ev:null,treg:null,reg:"all",q:"",pq:"",sq:"",g:"all",s:"cnt",fp:false,mon:null,open:{},shown:80,onlyIt:false,msg:"",ready:false,fail:false};
var OQ=[],POS={},PEND=null;
function setOpen(id,on){S.open[id]=!!on;var i=OQ.indexOf(id);if(i>=0)OQ.splice(i,1);if(on)OQ.push(id)}
function vkey(){return S.sec==="arc"?"arc":S.sec+"|"+S.ev+"|"+(S.mon||"")}
function savePos(){POS[vkey()]=window.scrollY}
function toY(y){try{window.scrollTo(0,y);if(window.requestAnimationFrame)window.requestAnimationFrame(function(){try{window.scrollTo(0,y)}catch(e){}})}catch(e){}}
function applyPos(){if(PEND!=null){var y=PEND;PEND=null;toY(y)}}
function closeMon(){var k=S.sec+"|"+S.ev+"|";PEND=POS[k]!=null?POS[k]:null;S.mon=null;drawRes()}
var host=null,IDX=null,IDXR=null,IDXV=null,WIN={},C={},D={},TOT={};
function E(x){return window.esc?window.esc(x):String(x).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function J(p,fresh){if(!fresh&&C[p])return C[p];var q=dget(p,fresh);if(!fresh){C[p]=q;q.catch(function(){delete C[p]})}return q}
function pc(n,t){return t?Math.round(n/t*100):0}
function wr(w,l){return w+l?(100*w/(w+l)).toFixed(1).replace(".",",")+"%":"–"}
function dot(n){return window.phHtml?window.phHtml(n):""}
function regLabel(r){return String(r).indexOf("fmt-")===0?(FMTN[String(r).slice(4)]||"Regulation Set "+String(r).slice(4)):r==="arch"?"Archivio storico":r==="old"?"Regolamenti precedenti":"Regolamento "+r}
function dfmt(d){try{return new Date(d+"T12:00:00").toLocaleDateString(vloc(),{day:"numeric",month:"short",year:"numeric"})}catch(e){return d||""}}
function evOf(id){return (IDX.events||[]).filter(function(e){return e.id===id})[0]}
function pastRegs(){var o=[];(IDX.events||[]).forEach(function(e){if(e.reg!==IDX.current&&o.indexOf(e.reg)<0)o.push(e.reg)});return o}
function italia(cc){return cc==="IT"?' <span class="tag t-it">Italia</span>':""}

/* ---------- dati ---------- */
function loadEv(id,fresh){if(D[id]&&!fresh)return Promise.resolve(D[id]);
return Promise.all(["meta","players","pokemon","teams","swiss"].map(function(f){return J(id+"/"+f+".json",fresh)})).then(function(a){var d={m:a[0],pl:a[1],pk:a[2],tm:a[3],sw:a[4],by:{}};a[1].forEach(function(p){d.by[p[0]]=p});D[id]=d;return d})}
function loadTot(reg){var tk=(S.sx==="vr"?"vr:":"")+reg;if(TOT[tk])return Promise.resolve(TOT[tk]);
var ids=(IDX.events||[]).filter(function(e){return e.reg===reg&&e.collected}).map(function(e){return e.id});
return Promise.all(ids.map(function(i){return Promise.all([J(i+"/meta.json"),J(i+"/pokemon.json")])})).then(function(a){
var m={},sz={all:0,top:0,ph2:0,cut:0};
a.forEach(function(x){var meta=x[0];sz.all+=meta.players;sz.top+=Math.min(meta.top||256,meta.players);sz.ph2+=meta.day2_players||0;sz.cut+=meta.cut_players||0;
x[1].forEach(function(p){var t=m[p.slug]||(m[p.slug]={slug:p.slug,name:p.name,count:0,wins:0,losses:0,top256:0,day2:0,cut:0,sample:0,partners:{},nature:{},item:{},ability:{},moves:{},extra:{}});
["count","wins","losses","top256","day2","cut","sample"].forEach(function(k){t[k]+=p[k]||0});
function add(o,arr){(arr||[]).forEach(function(z){o[z[0]]=(o[z[0]]||0)+z[1]})}
add(t.partners,p.partners);add(t.nature,p.nature);add(t.item,p.item);add(t.ability,p.ability);add(t.moves,p.moves);
Object.keys(p.extra||{}).forEach(function(k){t.extra[k]=t.extra[k]||{};add(t.extra[k],p.extra[k])})})});
function arr(o,n){return Object.keys(o).map(function(k){return[k,o[k]]}).sort(function(x,y){return y[1]-x[1]}).slice(0,n||999)}
var list=Object.keys(m).map(function(k){var t=m[k];t.partners=arr(t.partners,15);t.nature=arr(t.nature);t.item=arr(t.item);t.ability=arr(t.ability);t.moves=arr(t.moves);Object.keys(t.extra).forEach(function(x){t.extra[x]=arr(t.extra[x])});return t}).sort(function(x,y){return y.count-x.count});
return TOT[tk]={n:ids.length,sz:sz,pk:list}})}
function cur(){if(S.ev==="tot")return loadTot(S.treg).then(function(t){return{tot:true,m:{players:t.sz.all,day2_players:t.sz.ph2,cut_players:t.sz.cut,top:256},sz:t.sz,pk:t.pk,n:t.n}});
if(!S.ev)return Promise.resolve(null);return loadEv(S.ev)}

/* ---------- elementi comuni ---------- */
function evSel(tot){var og={},ord=[];(IDX.events||[]).forEach(function(e){var g=e.reg;if(!og[g]){og[g]=[];ord.push(g)}og[g].push(e)});
ord.sort(function(a,b){return a===IDX.current?-1:b===IDX.current?1:0});
var h='<select id="vg-ev" aria-label="Regionale">';
if(tot)h+='<option value="tot"'+(S.ev==="tot"?" selected":"")+'>Tutti i regionali ('+E(regLabel(S.treg||IDX.current))+')</option>';
ord.forEach(function(g){h+='<optgroup label="'+E(regLabel(g)+(g===IDX.current?" (attuale)":""))+'">'+og[g].map(function(e){return'<option value="'+e.id+'"'+(S.ev===e.id?" selected":"")+(e.collected?"":" disabled")+'>'+E(e.city)+(e.status==="running"?" · in corso":"")+(e.collected?"":" · da raccogliere")+'</option>'}).join("")+"</optgroup>"});
return h+"</select>"}
function foot(){if(S.sx==="vr")return'<p class="vg-foot">Fonte: <a href="https://circuit.victoryroad.pro" target="_blank" rel="noopener">Victory Road Circuit</a> · classifica non ufficiale</p>';var sr=(BASES.length>1&&LASTSRC>=0)?" · dati serviti da "+(LASTSRC===0?"Cloudflare":"GitHub (riserva)"):"";return'<p class="vg-foot">Fonte: <a href="https://www.pokedata.ovh" target="_blank" rel="noopener">Pokedata</a> (dati RK9) · <a href="https://limitlessvgc.com" target="_blank" rel="noopener">Limitless VGC</a> · classifica non ufficiale'+sr+'</p>'}
function liveBox(m){if(!m||m.complete)return"";return'<div class="vg-box vg-live"><b>In corso</b> · aggiornato alle '+E((m.updated||"").slice(11))+' UTC <span class="vg-mute vg-chk">'+(LIVE_CHK&&LIVE_CHK.ev===S.ev?LIVE_CHK.txt:"· si aggiorna da solo")+'</span> <button class="btn sm" type="button" data-vg="refresh">'+rfTxt()+'</button></div>'}
function rfTxt(){return S.rf==="new"?"Aggiornato ✓":S.rf==="same"?"Già aggiornato ✓":S.rf==="err"?"Non riuscito · riprova":"↻ Aggiorna"}
function paste(id,pid){var t=D[id]&&D[id].tm[pid];if(!t)return"";return t.map(function(m){var ex=m[6]||{};return m[1]+(m[2]?" @ "+m[2]:"")+"\n"+(m[3]?"Ability: "+m[3]+"\n":"")+(ex["Tera Type"]?"Tera Type: "+ex["Tera Type"]+"\n":"")+(m[4]?m[4]+" Nature\n":"")+(m[5]||[]).map(function(x){return"- "+x}).join("\n")}).join("\n\n")}
function copyBtn(id,pid){var t=paste(id,pid);return t?'<button class="btn sm" type="button" data-copy="'+E(t)+'">Copia la squadra</button>':'<span class="vg-mute">Squadra non pubblicata</span>'}

/* ---------- Archivio ---------- */
function ctlArc(){var pr=pastRegs();return'<input class="vg-in" id="vg-q" type="search" value="'+E(S.q)+'" placeholder="'+(S.sx==="vr"?"Cerca un torneo VR":"Cerca un regionale, per esempio Frankfurt")+'" aria-label="Cerca un regionale"><div class="vg-chips"><button type="button" class="btn sm" data-vg="reg" data-v="all" aria-pressed="'+(S.reg==="all")+'">Tutti</button><button type="button" class="btn sm" data-vg="reg" data-v="'+E(IDX.current)+'" aria-pressed="'+(S.reg===IDX.current)+'">'+E(regLabel(IDX.current))+' (attuale)</button>'+(pr.length?'<select id="vg-pr" aria-label="Regolamenti passati"'+(S.reg!=="all"&&S.reg!==IDX.current?' class="on"':"")+'><option value="">Regolamenti passati</option>'+pr.map(function(r){return'<option value="'+E(r)+'"'+(S.reg===r?" selected":"")+">"+E(regLabel(r))+"</option>"}).join("")+"</select>":"")+"</div>"}
function resArc(){var f=S.q.toLowerCase(),h="";
if(S.msg)h+='<div class="vg-box">'+S.msg+"</div>";
if(S.reg!=="all"&&S.reg!=="arch"){var all=IDX.events.filter(function(e){return e.reg===S.reg}),n=all.filter(function(e){return e.collected}).length;
/* riepilogo del regolamento: solo con almeno 2 tornei con dati (con uno solo ripeterebbe lo stesso torneo); aspetto diverso da un torneo */
if(n>=2)h+='<button type="button" class="vg-ev vg-tot" data-vg="tot" data-v="'+E(S.reg)+'"><span class="vg-ti" aria-hidden="true">\ud83d\udcca</span><span style="flex:1"><b>Riepilogo '+E(regLabel(S.reg))+'</b><small>'+(S.sx==="vr"?"Pokémon e statistiche di tutti i tornei VR insieme · "+n+" tornei":"Pokémon e statistiche di tutti i regionali insieme · "+n+" con dati")+'</small></span><span class="vg-bd ok">Apri</span></button>'}
var k=0;IDX.events.forEach(function(e){if(f&&(e.city+" "+e.kind).toLowerCase().indexOf(f)<0)return;if(S.reg!=="all"&&e.reg!==S.reg)return;k++;
var w=(WIN[e.id]||{}).winners||e.winners||{},m=w.masters,line="";
if(m&&m.name)line='Vincitore: <b>'+E(m.name)+"</b>"+(m.cc?" ("+E(m.cc)+")":"")+italia(m.cc);else if(e.winner)line="Vincitore: <b>"+E(e.winner)+"</b>";
["seniors","juniors"].forEach(function(d){var p=w[d];if(p&&p.cc==="IT")line+=' · '+(d==="seniors"?"Seniors":"Juniors")+": <b>"+E(p.name)+"</b>"+italia("IT")});
var st=e.status==="running"?'<span class="vg-bd live">In corso</span>':e.collected?'<span class="vg-bd ok">Dati pronti</span>':'<span class="vg-bd">Da raccogliere</span>';
h+='<button type="button" class="vg-ev" data-vg="ev" data-id="'+e.id+'"><span><b>'+E(e.city)+'</b><small>'+E(dfmt(e.start))+' · '+(e.players?e.players+' giocatori · ':e.status==="not started"?'in arrivo · ':'')+E(regLabel(e.reg))+"</small>"+(line?"<small>"+line+"</small>":"")+"</span>"+st+"</button>"});
if(!k)h+='<p class="vg-mute">'+(S.sx==="vr"?"Nessun torneo VR trovato.":"Nessun regionale trovato.")+'</p>';
return h+'<p class="vg-foot">'+(S.sx==="vr"?"Ogni torneo VR finito":"Ogni regionale finito")+' compare qui da solo e si apre con un tocco.</p>'+foot()}

/* ---------- Pokémon ---------- */
var GR={all:"Tutti",top:"Top 256",ph2:"Fase 2",cut:"Top cut"},SO={cnt:"Più usati",wr:"Win rate",top:"Top 256",ph2:"Fase 2"};
function ctlPok(){return evSel(true)+'<div class="vg-row"><input class="vg-in" id="vg-pq" type="search" value="'+E(S.pq)+'" placeholder="Cerca un Pokémon, per esempio Primarina" aria-label="Cerca un Pokémon"><button class="btn vg-f" type="button" data-vg="fp" aria-pressed="'+S.fp+'">Filtra</button></div>'+(S.fp?'<div class="vg-box"><b class="vg-lab">Giocatori considerati</b><div class="vg-chips">'+Object.keys(GR).map(function(k){return'<button type="button" class="btn sm" data-vg="g" data-v="'+k+'" aria-pressed="'+(S.g===k)+'">'+GR[k]+"</button>"}).join("")+'</div><b class="vg-lab">Ordina per</b><div class="vg-chips">'+Object.keys(SO).map(function(k){return'<button type="button" class="btn sm" data-vg="s" data-v="'+k+'" aria-pressed="'+(S.s===k)+'">'+SO[k]+"</button>"}).join("")+"</div></div>":"")}
function val(p){return S.g==="all"?p.count:S.g==="top"?p.top256:S.g==="ph2"?p.day2:p.cut}
function szOf(d){if(d.sz)return d.sz;var m=d.m;return{all:m.players,top:Math.min(m.top||256,m.players),ph2:m.day2_players||0,cut:m.cut_players||0}}
/* ---------- strumenti con la loro icona (come su Pokedata) ----------
   window.VGCS_ICONS = indirizzo delle icone con {id} al posto del nome (per esempio .../life-orb.png). Vuoto = nessuna icona.
   Se un'icona non esiste, sparisce da sola e resta il nome scritto. */
function itSlug(n){return String(n||"").toLowerCase().replace(/['\u2019.]/g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")}
/* Dentro l'app (Play Store / App Store) niente icone ufficiali del gioco: al loro posto un bollino con le iniziali dello strumento. */
function itApp(){try{return sessionStorage.getItem("vgc-inapp")==="1"}catch(e){return false}}
/* bollino dello strumento in stile «quadrato Instagram»: diagonale bianca, sopra il colore principale dell'icona vera,
   sotto un secondo colore della stessa icona (calcolati una volta dalle icone di PokeAPI, 2026-12-05).
   Strumento nuovo non in elenco: un colore solo calcolato dal nome, come prima. */
var ITCOL={"ability-shield":"dedce68292f3","abomasite":"8ca5ef318c7b","absolite-z":"2d5f9305223a","adamant-crystal":"b4e4ed315981","adamant-orb":"b4d1ff84adde","aerodactylite":"9442deb5a5d6","aggronite":"d6d6ff313131","aguav-berry":"e6ef6b73d64a","air-balloon":"ef4a4a343434","alakazite":"efb529c5d6de","altarianite":"6bd6ffedb0de","ampharosite":"f7ce00ef4252","assault-vest":"ce5252343434","babiri-berry":"a5e64a476229","banettite":"f794ceffce19","barbaracite":"f7a18a2b3135","baxcalibrite":"c8edee305d88","big-root":"8c5a10e6ce84","binding-band":"9c6321313131","black-belt":"3b383b898289","black-glasses":"3a373acecece","black-sludge":"8c8cad313131","blastoisinite":"4284f77b5a31","blazikenite":"d63a3adecebd","blunder-policy":"fefed6d9d768","booster-energy":"fe8c0193938f","bright-powder":"d6ffd6446d44","cameruptite":"ef7352393937","charcoal":"393939bdbdbd","charizardite-x":"4abaff313232","charizardite-y":"ffd600de9c73","charti-berry":"d4ba0cffffbd","cheri-berry":"ec6452296b08","chesnaughtite":"436718ebeadc","chesto-berry":"9271e4ce94ff","chilan-berry":"efd67bad8c42","chimechite":"f4dc6fe34060","choice-band":"313131de6060","choice-scarf":"84bdff4a9cde","choice-specs":"ffff5af71919","chople-berry":"de4242f7de52","clear-amulet":"e1be3890cdf6","clefablite":"f791a3bf697e","coba-berry":"29cede84f7ff","colbur-berry":"f76be6c529b5","cornerstone-mask":"6a636a10ccee","covert-cloak":"556982232221","crabominite":"4cc9eac5b8c1","custap-berry":"ef5242313131","damp-rock":"ade6d65abdc5","delphoxite":"e1523d403045","draco-plate":"d6737bff949c","dragon-fang":"bda59cf7efe6","dragoninite":"edb969f8f3d8","drampanite":"188f6b66738c","dread-plate":"7394b5313131","earth-plate":"c59463313131","eject-button":"ffde19c5d6de","eject-pack":"d6dddd292429","electric-memory":"ffe988b5a584","electric-seed":"f7de4a313131","eviolite":"ce94e6ffcef7","excadrite":"fc9081b9bbbb","expert-belt":"3c383c8a828a","fairy-feather":"fca2cfdb8589","feraligite":"68bbe6da3a5b","figy-berry":"f7ef8cbd6b42","flame-orb":"ff3a3affff6b","flame-plate":"ff5a5aad1010","floettite":"da0e3b383438","focus-band":"ef7b7be6ad31","focus-sash":"ef5252ffe652","froslassite":"8ac3e57290af","garchompite":"ffde3ace2121","garchompite-z":"e53c0a46405e","gardevoirite":"b5c5efc5316b","gengarite":"bd94e6c5c1ff","glalitite":"429cbdd6deef","glimmoranite":"2070e949d3c6","golisopite":"853b979ca2a5","grassy-seed":"efbd29adc55a","greninjite":"68acd7e898a7","griseous-core":"e7bc5b6c4c3b","griseous-orb":"d9c034fff7ce","gyaradosite":"c594001042ef","haban-berry":"ff8181d62121","hard-stone":"363434efe6e6","hawluchanite":"bc403065b799","hearthflame-mask":"fec349b02f2e","heat-rock":"ff83ab313131","heavy-duty-boots":"333333f75654","heracronite":"ffde3a213a63","houndoominite":"ff2121343437","iapapa-berry":"ffef7bce7342","icicle-plate":"bdefef31b5a5","iron-ball":"527b73bdf7e6","iron-plate":"bdbdad73633a","jaboca-berry":"cebd29ffffd6","kangaskhanite":"ffde7bbda5ef","kasib-berry":"e642bdffa5e6","kebia-berry":"31c53ab5f79c","kee-berry":"ffad7b9cde73","kings-rock":"e6d65a4a3a19","leek":"6ab04c2d4c20","leftovers":"e2584defffd6","life-orb":"e642e6deb5f7","light-ball":"b0b008ffff9c","light-clay":"bde67b313131","loaded-dice":"74cf12303448","lopunnite":"fff7bd3a3434","lucarionite":"ffb5638c2121","lucarionite-z":"e1e989b1ad6d","lum-berry":"94de4a54a64a","magnet":"ff9c944a5a4a","mago-berry":"ffbd9ce67b73","manectite":"ffff84e63a3a","maranga-berry":"bdb531f7f78c","mawilite":"ffff63ce7bad","meadow-plate":"7be663318c10","medichamite":"ff8c3a7bb5d6","meganiumite":"c4fe9be04c51","mental-herb":"8fe1e1deffff","meowsticite":"00538b4b85ae","metagrossite":"85bdd6de9c52","metal-coat":"deefef6b8484","mind-plate":"ff9cdee65a94","miracle-seed":"efef5a848408","mirror-herb":"eaf47c20bea8","misty-seed":"8cbdffefbd29","muscle-band":"d6bd19ffffa5","mystic-water":"4a9fe04a0000","never-melt-ice":"73a5c5def7ff","normal-gem":"f7d6d6bfb1b1","occa-berry":"ef7331313131","passho-berry":"efe66b4284ef","pidgeotite":"f7944ade4273","pinsirite":"ffd63a84635a","pixie-plate":"fec3e4d694ce","power-anklet":"63d6ef317bad","power-band":"efe6639c9429","power-bracer":"f77373ad4a4a","power-herb":"e64040313131","power-lens":"fd5ffd6b3a73","psychic-seed":"ffceffefbd29","punching-glove":"d53030fed84e","pyroarite":"cd182df4e464","quick-claw":"ffded6dec56b","raichunite-x":"fddb00353434","raichunite-y":"f2a900fdf5dc","razor-claw":"9ca5ad313131","red-card":"ef1900363636","rindo-berry":"52de63bdffa5","rocky-helmet":"ffc5003a9c00","room-service":"bce1dd282428","roseli-berry":"c53a422e343a","rusted-shield":"8f424233302f","rusted-sword":"5e5c5eaaa8aa","sablenite":"ffde7be6295a","safety-goggles":"ce6b7366b15a","salamencite":"0894bde65a5a","sceptilite":"de63522d3a2d","scizorite":"9c0800addee6","scope-lens":"efc54ac5d6e6","scovillainite":"e7836f5fab5d","scraftinite":"e99b67ece9ea","sharp-beak":"f7de5a6b4219","sharpedonite":"ffde7b2173ad","shed-shell":"eff773d6bd4a","shell-bell":"3b3b3bffffde","shuca-berry":"ffef6363bd21","silk-scarf":"dee6e66b7b73","sitrus-berry":"ffef6bdab547","skarmorite":"e3bf3a3a4767","sky-plate":"4ad6ff218cc5","smooth-rock":"f7de63efb59c","snowball":"c5efff317ba5","soft-sand":"fff7d6efb5ef","soul-dew":"dec5f729429c","spell-tag":"979797313131","splash-plate":"6b94ff2963ce","spooky-plate":"ad94b5313131","staraptite":"f95f37c5bcba","staraptorite":"b0413e3a3a3a","starminite":"7e79d1f7db38","steelixite":"089ce6ceeff7","swampertite":"73b5deef6b5a","tanga-berry":"f7ef3a3aad3a","terrain-extender":"4a94a5313131","throat-spray":"bde6d66078a7","toxic-orb":"bb5ce8b59cff","twisted-spoon":"6b8484e6f7f7","tyranitarite":"ff212184a56b","venusaurite":"ff52c563adce","weakness-policy":"d6f7c5a5c5d6","wellspring-mask":"017ee5d4e6f7","white-herb":"e8d8e8313131","wide-lens":"19ceff843119","wiki-berry":"9371e4635aad","wise-glasses":"363536adffff","yache-berry":"21a5c5313131","zap-plate":"ffd663313131","zoom-lens":"c5bd3af7e68c"};
/* una lettera per triangolo: la prima in alto a sinistra, la seconda in basso a destra, ognuna nel colore che si legge meglio sulla sua meta' */
function itBollo(n){var s=String(n||"").replace(/[^A-Za-z0-9 ]+/g," ").trim(),w=s.split(/\s+/).filter(Boolean),t;if(!w.length)return"";t=(w.length>1?w[0][0]+w[w.length-1][0]:w[0].slice(0,2)).toUpperCase();var c=ITCOL[itSlug(n)],h=0,i;if(!c){for(i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))%360}function lum(x){return[0,2,4].map(function(i){var v=parseInt(x.slice(i,i+2),16)/255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)}).reduce(function(a,v,i){return a+v*[.2126,.7152,.0722][i]},0)}function fg(x){var L=lum(x);return (1.05)/(L+.05)>=(L+.05)/(.0605)?"color:#fff;text-shadow:0 0 2px rgba(20,8,10,.9),0 0 1px rgba(20,8,10,.9)":"color:#1b1012;text-shadow:0 0 2px rgba(255,255,255,.85),0 0 1px rgba(255,255,255,.85)"}var a=c?c.slice(0,6):"",z=c?c.slice(6):"",bg=c?"linear-gradient(to bottom right,#"+a+" calc(50% - .5px),rgba(255,255,255,.9) calc(50% - .5px),rgba(255,255,255,.9) calc(50% + .5px),#"+z+" calc(50% + .5px))":"hsl("+h+",55%,40%)";return'<span class="vg-it vg-itb vg-itd" title="'+E(n)+'" style="background:'+bg+'"><i style="'+(c?fg(a):"color:#fff")+'">'+E(t[0])+'</i><i class="z" style="'+(c?fg(z):"color:#fff")+'">'+E(t[1]||"")+'</i></span>'}
function itIcon(n){var T=window.VGCS_ICONS,k=itSlug(n);if(itApp())return itBollo(n);if(!T||!k)return"";return'<img class="vg-it" alt="" loading="lazy" decoding="async" width="20" height="20" src="'+E(String(T).replace("{id}",k))+'" onerror="this.style.display=\'none\'">'}
/* ---------- tipi dei Pokemon e categoria delle mosse (bollini) ----------
   I dati stanno in vgcstats/ref.json: tipi di ogni Pokemon e categoria di ogni mossa (fisica, speciale, stato), presi dal database del calcolatore (Smogon).
   Se un Pokemon o una mossa non e' nell'elenco, il bollino semplicemente non compare. */
var REF={t:{},m:{}};
/* Lingua del sito per tipi, categorie e date (it en es pt fr de ja ko) */
var VLGS=["it","en","es","pt","fr","de","ja","ko"];
function vlg(){var l="it";try{l=(typeof LANG==="string"&&LANG)||localStorage.getItem("vgc-lang")||"it"}catch(e){}return VLGS.indexOf(l)<0?"it":l}
function vloc(){var l=vlg();return l==="en"?"en-GB":l}
var TYK=["Normal","Fire","Water","Electric","Grass","Ice","Fighting","Poison","Ground","Flying","Psychic","Bug","Rock","Ghost","Dragon","Dark","Steel","Fairy"];
var TYL={
en:["NOR FIR WAT ELE GRA ICE FIG POI GRO FLY PSY BUG ROC GHO DRA DAR STE FAI","Normal Fire Water Electric Grass Ice Fighting Poison Ground Flying Psychic Bug Rock Ghost Dragon Dark Steel Fairy"],
es:["NOR FUE AGU ELÉ PLA HIE LUC VEN TIE VOL PSÍ BIC ROC FAN DRA SIN ACE HAD","Normal Fuego Agua Eléctrico Planta Hielo Lucha Veneno Tierra Volador Psíquico Bicho Roca Fantasma Dragón Siniestro Acero Hada"],
pt:["NOR FOG ÁGU ELÉ PLA GEL LUT VEN TER VOA PSÍ INS PED FAN DRA SOM AÇO FAD","Normal Fogo Água Elétrico Planta Gelo Lutador Venenoso Terrestre Voador Psíquico Inseto Pedra Fantasma Dragão Sombrio Aço Fada"],
fr:["NOR FEU EAU ÉLE PLA GLA COM POI SOL VOL PSY INS ROC SPE DRA TÉN ACI FÉE","Normal Feu Eau Électrik Plante Glace Combat Poison Sol Vol Psy Insecte Roche Spectre Dragon Ténèbres Acier Fée"],
de:["NOR FEU WAS ELE PFL EIS KAM GIF BOD FLU PSY KÄF GES GEI DRA UNL STA FEE","Normal Feuer Wasser Elektro Pflanze Eis Kampf Gift Boden Flug Psycho Käfer Gestein Geist Drache Unlicht Stahl Fee"],
ja:["ノーマル ほのお みず でんき くさ こおり かくとう どく じめん ひこう エスパー むし いわ ゴースト ドラゴン あく はがね フェアリー","ノーマル ほのお みず でんき くさ こおり かくとう どく じめん ひこう エスパー むし いわ ゴースト ドラゴン あく はがね フェアリー"],
ko:["노말 불꽃 물 전기 풀 얼음 격투 독 땅 비행 에스퍼 벌레 바위 고스트 드래곤 악 강철 페어리","노말 불꽃 물 전기 풀 얼음 격투 독 땅 비행 에스퍼 벌레 바위 고스트 드래곤 악 강철 페어리"]};
function tyL(x){var o=TY[x],l=vlg(),r=TYL[l];if(!o)return null;if(!r)return[o[0],o[1]];var i=TYK.indexOf(x);return[r[0].split(" ")[i],r[1].split(" ")[i]]}
var CTNL={it:["Fisica","Speciale","Stato"],en:["Physical","Special","Status"],es:["Física","Especial","Estado"],pt:["Físico","Especial","Status"],fr:["Physique","Spéciale","Statut"],de:["Physisch","Speziell","Status"],ja:["ぶつり","とくしゅ","へんか"],ko:["물리","특수","변화"]};
function ctn(c){return CTNL[vlg()][{P:0,S:1,T:2}[c]]||""}
var TY={Normal:["NOR","Normale","#A8A77A"],Fire:["FUO","Fuoco","#EE8130"],Water:["ACQ","Acqua","#6390F0"],Electric:["ELE","Elettro","#F7D02C"],Grass:["ERB","Erba","#7AC74C"],Ice:["GHI","Ghiaccio","#96D9D6"],Fighting:["LOT","Lotta","#C22E28"],Poison:["VEL","Veleno","#A33EA1"],Ground:["TER","Terra","#E2BF65"],Flying:["VOL","Volante","#A98FF3"],Psychic:["PSI","Psico","#F95587"],Bug:["COL","Coleottero","#A6B91A"],Rock:["ROC","Roccia","#B6A136"],Ghost:["SPE","Spettro","#735797"],Dragon:["DRA","Drago","#6F35FC"],Dark:["BUI","Buio","#705746"],Steel:["ACC","Acciaio","#B7B7CE"],Fairy:["FOL","Folletto","#D685AD"]};
function tcol(h){var r=parseInt(h.substr(1,2),16),g=parseInt(h.substr(3,2),16),b=parseInt(h.substr(5,2),16);return(0.299*r+0.587*g+0.114*b)>150?"#1d1d1f":"#fff"}
function refT(s){var T=REF.t||{};if(!s)return"";if(T[s])return T[s];var ks=Object.keys(T);for(var i=0;i<ks.length;i++)if(ks[i].indexOf(s+"-")===0)return T[ks[i]];var p=s;while(p.indexOf("-")>0){p=p.replace(/-[^-]*$/,"");if(T[p])return T[p]}return""}
function tyHtml(slug){var t=refT(slug);if(!t)return"";var h="";t.split("/").forEach(function(x){var o=TY[x];if(o){var nm=tyL(x);h+='<i class="vg-ty'+(nm[0].length>3?" vg-tyl":"")+'" style="background:'+o[2]+";color:"+tcol(o[2])+'" title="'+nm[1]+'">'+nm[0]+"</i>"}});return h?'<span class="vg-tys">'+h+"</span>":""}
var CTN={P:"Fisica",S:"Speciale",T:"Stato"};
var CTS={P:'<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="8" fill="#D6492B"/><polygon points="8.0,1.3 9.2,5.1 12.7,3.3 10.9,6.8 14.7,8.0 10.9,9.2 12.7,12.7 9.2,10.9 8.0,14.7 6.8,10.9 3.3,12.7 5.1,9.2 1.3,8.0 5.1,6.8 3.3,3.3 6.8,5.1" fill="#fff"/></svg>',
S:'<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="8" fill="#2F6FD1"/><circle cx="8" cy="8" r="4.7" fill="none" stroke="#fff" stroke-width="1.5"/><circle cx="8" cy="8" r="1.7" fill="#fff"/></svg>',
T:'<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="8" fill="#7D8591"/><ellipse cx="8" cy="8" rx="5.4" ry="2.6" fill="none" stroke="#fff" stroke-width="1.5"/><circle cx="8" cy="8" r="1.2" fill="#fff"/></svg>'};
function ctIcon(c){return'<span class="vg-ct" role="img" aria-label="'+ctn(c)+'" title="'+ctn(c)+'">'+CTS[c]+"</span>"}
function catIcon(n){var m=REF.m,c=m&&(m[n]||m[String(n).replace(/\u2019/g,"'")]);return c&&CTS[c]?ctIcon(c):""}
function mvHtml(a){if(!a||!a.length)return"";return'<div class="vg-mv">'+a.map(function(x){return"<span>"+catIcon(x)+E(x)+"</span>"}).join("")+"</div>"}
function catLegend(){return REF.m&&Object.keys(REF.m).length?'<p class="vg-leg">'+ctIcon("P")+" Fisica &nbsp;"+ctIcon("S")+" Speciale &nbsp;"+ctIcon("T")+" Stato</p>":""}
/* ---------- tabellone Top 8 ----------
   Si ricostruisce dai turni dopo la swiss: nei turni a eliminazione restano in gara 8 giocatori (quarti), poi 4 (semifinali), poi 2 (finale).
   Se i dati non tornano (coppie non reciproche, numeri diversi) il tabellone non si mostra. Funziona anche durante il torneo. */
function bracketOf(d){
var sw=d&&d.sw&&d.sw.p;if(!sw||!d.by)return null;
var ids=Object.keys(sw),R=(d.sw.rounds||0)|0;if(R<3||ids.length<16)return null;
function cnt(r){var n=0;for(var i=0;i<ids.length;i++)if(sw[ids[i]].length>=r)n++;return n}
var q=0,r,n;for(r=R;r>=1;r--){n=cnt(r);if(n===8){q=r;break}if(n>8)break}
if(!q)return null;
function place(k){var p=d.by[k];return p?p[3]:999}
function round(rd,expect){
var seen={},out=[],P=ids.filter(function(k){return sw[k].length>=rd});
if(!P.length)return[];if(P.length!==expect)return null;
P.sort(function(a,b){return place(a)-place(b)});
for(var i=0;i<P.length;i++){var a=P[i];if(seen[a])continue;var e=parse(sw[a][rd-1]);if(!e||e.o<0)return null;
var b=String(e.o);if(!sw[b]||sw[b].length<rd)return null;var f=parse(sw[b][rd-1]);if(!f||String(f.o)!==a)return null;
seen[a]=seen[b]=1;out.push({a:a,b:b,r:e.r})}
return out.length===expect/2?out:null}
var qf=round(q,8);if(!qf)return null;
var sf=q+1<=R?round(q+1,4):[];if(!sf)sf=[];
var fi=(q+2<=R&&sf.length===2)?round(q+2,2):[];if(!fi)fi=[];
/* ordine da tabellone: le due partite che alimentano la stessa semifinale una sotto l'altra */
try{
function has(m,k){return m.a===k||m.b===k}
if(fi.length===1&&sf.length===2){var F=fi[0],s1=sf.filter(function(m){return has(m,F.a)})[0],s2=sf.filter(function(m){return has(m,F.b)})[0];if(s1&&s2&&s1!==s2)sf=[s1,s2]}
if(sf.length===2){var o=[];sf.forEach(function(m){[m.a,m.b].forEach(function(k){var x=qf.filter(function(y){return has(y,k)})[0];if(x&&o.indexOf(x)<0)o.push(x)})});if(o.length===4)qf=o}
}catch(e){}
return{qf:qf,sf:sf,f:fi}}
function winOf(m){return m.r==="W"?m.a:m.r==="L"?m.b:null}
function matchHtml(d,m){var w=winOf(m);
function row(k){var p=d.by[k]||[0,"?","",0];return'<button type="button" class="vg-bp'+(w?(w===k?" w":" l"):"")+'" data-vg="gosw" data-id="'+E(k)+'" title="'+E(p[1])+'">'+p[3]+"° "+E(p[1])+"</button>"}
return'<div class="vg-bm">'+row(m.a)+row(m.b)+"</div>"}
function bracketHtml(d){var b=bracketOf(d);if(!b)return"";var o=!!S.br;
var h='<div class="vg-box vg-br"><button type="button" class="vg-brt" data-vg="br" aria-expanded="'+o+'">➡️ TOP 8 ⬅️</button>';
if(o){h+='<div class="vg-brg">';
[["Quarti",b.qf],["Semifinali",b.sf],["Finale",b.f]].forEach(function(c){h+='<div class="vg-brc"><div class="vg-brh">'+c[0]+'</div><div class="vg-brm">';
if(c[1].length)c[1].forEach(function(m){h+=matchHtml(d,m)});else h+='<div class="vg-brw vg-mute">in attesa</div>';h+="</div></div>"});
h+="</div>"}
return h+"</div>"}

function bars(t,a,tot){if(!a||!a.length)return"";var mx=a[0][1],h='<div class="vg-box"><h3>'+E(t)+"</h3>"+(t==="Mosse"?catLegend():"");a.forEach(function(x){h+='<div class="vg-bar"><span>'+(t==="Strumento"?itIcon(x[0]):t==="Mosse"?catIcon(x[0]):"")+E(x[0])+(t==="Compagni di squadra"?tyHtml(x[2]):"")+'</span><i style="width:'+Math.max(3,Math.round(x[1]/mx*100))+'%"></i><span>'+x[1]+" · "+pc(x[1],tot)+"%</span></div>"});return h+"</div>"}
function resPok(d){if(!d)return'<p class="vg-mute">Scegli un regionale dal menu.</p>';
if(S.mon)return detail(d);var sz=szOf(d),tot=sz[S.g]||0,f=S.pq.toLowerCase();
var a=d.pk.filter(function(p){return!f||p.name.toLowerCase().indexOf(f)>=0});
var key={cnt:val,wr:function(p){return p.wins+p.losses?p.wins/(p.wins+p.losses):0},top:function(p){return p.top256},ph2:function(p){return p.day2}}[S.s];
a=a.slice().sort(function(x,y){return key(y)-key(x)});
var h=(d.tot?'<div class="vg-box"><span class="vg-mute">Somma di '+d.n+' regionali con dati. Strumenti e mosse sono sulla Top 256 di ciascuno.</span></div>':liveBox(d.m))+'<p class="vg-sum">'+sz.all+" giocatori"+(sz.ph2?" · "+sz.ph2+" in fase 2":"")+" · strumenti, mosse e nature sulla Top 256</p>";
h+='<div class="vg-tw"><table class="vg-t"><thead><tr><th>Pokémon</th><th>'+(S.g==="all"?"Usati":"Usati ("+GR[S.g]+")")+"</th><th>Vitt.</th><th>Top 256</th><th>Fase 2</th></tr></thead><tbody>";
h+=a.map(function(p){return'<tr class="vg-r" data-vg="mon" data-id="'+E(p.slug)+'"><td>'+dot(p.name)+" "+E(p.name)+tyHtml(p.slug)+"</td><td>"+val(p)+(tot?" · "+pc(val(p),tot)+"%":"")+"</td><td>"+wr(p.wins,p.losses)+"</td><td>"+p.top256+"</td><td>"+p.day2+"</td></tr>"}).join("")||'<tr><td colspan="5">Nessun Pokémon trovato. Controlla il nome.</td></tr>';
return h+"</tbody></table></div>"+foot()}
function detail(d){var p=d.pk.filter(function(x){return x.slug===S.mon})[0];if(!p)return"";var sz=szOf(d),bg=typeof window.sprSfondo==="function"?window.sprSfondo(p.name):"";   /* sul sito: il Pokémon grande fa da sfondo a nome e statistiche */
var h='<button class="vg-back" type="button" data-vg="bkm">← Torna all’elenco</button>'+(bg?'<div class="vg-det"><div class="vg-bgw">'+bg+'</div><div class="vg-hero">':'')+'<h2 class="vg-h">'+dot(p.name)+" "+E(p.name)+tyHtml(p.slug)+"</h2>";
h+='<div class="vg-grid"><div><b>'+p.count+"</b><small>Usati ("+pc(p.count,sz.all)+"%)</small></div><div><b>"+wr(p.wins,p.losses)+"</b><small>Vittorie</small></div><div><b>"+p.top256+"</b><small>Top 256</small></div><div><b>"+p.day2+"</b><small>Fase 2</small></div><div><b>"+p.cut+"</b><small>Top cut</small></div><div><b>"+pc(p.day2,p.count)+"%</b><small>Arrivo in fase 2</small></div></div>"+(bg?"</div>":"");
if(p.sample){h+='<p class="vg-mute">Nella Top 256: '+p.sample+" giocatori con "+E(p.name)+". Ogni voce con il suo numero.</p>"+bars("Natura",p.nature,p.sample)+bars("Strumento",p.item,p.sample)+bars("Abilità",p.ability,p.sample)+bars("Mosse",p.moves,p.sample);Object.keys(p.extra||{}).forEach(function(k){h+=bars(k,p.extra[k],p.sample)})}
else h+='<div class="vg-box vg-mute">Per questo Pokémon non ci sono squadre pubblicate nella Top 256.</div>';
if(p.partners&&p.partners.length)h+=bars("Compagni di squadra",p.partners.map(function(x){return[nameOf(d,x[0]),x[1],x[0]]}),p.count);
if(!d.tot&&p.players&&p.players.length){h+='<div class="vg-box"><h3>Giocatori che lo hanno usato</h3>'+p.players.map(function(id){return d.by[id]}).filter(Boolean).sort(function(a,b){return a[3]-b[3]}).map(function(r){return'<div class="vg-pl"><span><b>'+r[3]+"°</b> "+E(r[1])+' <small class="vg-mute">'+E(r[2])+" · "+r[4]+"-"+r[5]+"</small>"+italia(r[2])+'</span><span class="vg-btns"><button class="btn sm" type="button" data-vg="gosw" data-id="'+r[0]+'">Swiss</button>'+copyBtn(S.ev,r[0])+"</span></div>"}).join("")+"</div>"}
return h+(bg?"</div>":"")+foot()}
function nameOf(d,slug){var f=d.pk.filter(function(x){return x.slug===slug})[0];return f?f.name:slug.replace(/-/g," ").replace(/\b\w/g,function(c){return c.toUpperCase()})}

/* ---------- Swiss ---------- */
function ctlSwi(){return evSel(false)+'<input class="vg-in" id="vg-sq" type="search" value="'+E(S.sq)+'" placeholder="Cerca un giocatore o un paese (es. IT)" aria-label="Cerca un giocatore"><div class="vg-chips"><button type="button" class="btn sm" data-vg="it" aria-pressed="'+S.onlyIt+'">Solo italiani</button></div>'}
function parse(x){var m=/^(-?\d+)([WLTB?])$/.exec(x||"");return m?{o:+m[1],r:m[2]}:null}
var RES={W:"Vittoria",L:"Sconfitta",T:"Pareggio",B:"Bye","?":"–"};
function panel(d,id){var p=d.by[id],rows=(d.sw.p[id]||[]),h='<div class="vg-pan"><table class="vg-sw"><tbody>';
rows.forEach(function(x,i){var e=parse(x);if(!e){h+='<tr><td>R'+(i+1)+'</td><td colspan="3" class="vg-mute">–</td></tr>';return}
var o=e.o>0?d.by[e.o]:null;h+='<tr><td>R'+(i+1)+"</td><td>"+(e.r==="B"?'<span class="vg-mute">Bye</span>':e.o===0&&e.r==="L"?'<span class="vg-mute">A tavolino</span>':o?'<button class="vg-lnk" type="button" data-vg="opp" data-id="'+o[0]+'">'+E(o[1])+'</button> <small class="vg-mute">'+E(o[2])+"</small>":'<span class="vg-mute">Avversario non identificato</span>')+'</td><td class="vg-mute">'+(o?o[4]+"-"+o[5]:"")+'</td><td class="'+(e.r==="L"?"L":e.r==="W"||e.r==="B"?"W":"")+'">'+RES[e.r]+"</td></tr>"});
h+="</tbody></table>";
var t=d.tm[id];if(t){h+='<div class="vg-team"><div class="vg-trow"><b>Squadra</b>'+copyBtn(S.ev,id)+"</div>"+t.map(function(m){return'<div class="vg-mon">'+dot(m[1])+" <b>"+E(m[1])+"</b>"+tyHtml(m[0])+' <small class="vg-mute">'+itIcon(m[2])+E([m[2],m[3],m[4]].filter(Boolean).join(" · "))+"</small>"+mvHtml(m[5])+"</div>"}).join("")+"</div>"}
else if(p&&p[8])h+='<div class="vg-team"><b>Squadra</b><div class="vg-mute">'+E(p[8].split(",").map(function(s){return nameOf(d,s)}).join(" · "))+"</div></div>";
return h+"</div>"}
/* Dalla ricerca dei giocatori: apre la scheda (swiss) del giocatore scelto e si ferma li'. Si fa una volta sola, dopo che i dati del torneo sono pronti. */
function apriFn(d){var x=S.fn;if(!x||x.ev!==S.ev||!d||!d.pl)return;S.fn=null;var cand=[];
d.pl.forEach(function(r,i){if(pn(r[1])===x.n)cand.push({i:i,r:r})});
var best=cand.filter(function(c){return x.cc&&c.r[2]===x.cc&&x.pl&&Number(c.r[3])===x.pl})[0]||cand.filter(function(c){return x.pl&&Number(c.r[3])===x.pl})[0]||cand.filter(function(c){return x.cc&&c.r[2]===x.cc})[0]||cand[0];
if(!best)return;S.sq="";S.onlyIt=false;setOpen(best.r[0],true);if(best.i>=S.shown)S.shown=best.i+1;S.focus=best.r[0]}
function vaiAlFocus(){if(S.focus==null)return;var id=S.focus;S.focus=null;setTimeout(function(){var el=document.getElementById("vgp-"+id);if(el){el.scrollIntoView({block:"start"});el.classList.add("hl");setTimeout(function(){el.classList.remove("hl")},1600)}},120)}
function resSwi(d){if(!d)return'<p class="vg-mute">Scegli un regionale dal menu.</p>';apriFn(d);var f=S.sq.toLowerCase(),a=d.pl.filter(function(r){return(!f||r[1].toLowerCase().indexOf(f)>=0||r[2].toLowerCase()===f)&&(!S.onlyIt||r[2]==="IT")});
var h=liveBox(d.m)+(S.sq?"":bracketHtml(d))+'<p class="vg-sum">'+a.length+" giocatori · tocca un giocatore per aprire o chiudere la sua swiss</p>";
a.slice(0,S.shown).forEach(function(r){var id=r[0],o=!!S.open[id];h+='<div class="vg-p" id="vgp-'+id+'"><button type="button" class="vg-pr" data-vg="tp" data-id="'+id+'" aria-expanded="'+o+'"><b>'+r[3]+"°</b><span>"+E(r[1])+' <small class="vg-mute">'+E(r[2])+" · "+r[4]+"-"+r[5]+"</small>"+italia(r[2])+'</span><small class="vg-mute">'+(r[7]?"Top cut":r[6]?"Fase 2":"")+"</small></button>"+(o?panel(d,id):"")+"</div>"});
if(a.length>S.shown)h+='<button type="button" class="btn" data-vg="more">Mostra altri '+Math.min(80,a.length-S.shown)+"</button>";
return h+foot()}

/* ---------- disegno ---------- */
function seg(){return'<div class="vg-seg">'+[["arc","Archivio"],["pok","Pokémon"],["swi","Swiss"]].map(function(x){return'<button type="button" data-vg="sec" data-v="'+x[0]+'" aria-pressed="'+(S.sec===x[0])+'">'+x[1]+"</button>"}).join("")+"</div>"}
function ctl(){return S.sec==="arc"?ctlArc():S.sec==="pok"?ctlPok():ctlSwi()}
function drawRes(){var el=host.querySelector("#vg-res");if(!el)return;
if(S.sec==="arc"){el.innerHTML=resArc();return}
el.style.minHeight=el.offsetHeight+"px";el.innerHTML='<p class="vg-mute">Caricamento…</p>';var sec=S.sec,ev=S.ev;
cur().then(function(d){if(S.sec!==sec||S.ev!==ev||!host||!host.contains(el)){el.style.minHeight="";return}el.innerHTML=sec==="pok"?resPok(d):resSwi(d);el.style.minHeight="";applyPos();vaiAlFocus();vaiAlBr()}).catch(function(){el.style.minHeight="";el.innerHTML='<p class="vg-mute">Non riesco a leggere i dati di questo regionale. Riprova tra poco.</p>'})}
function draw(){if(!host)return;if(S.ready)navSave();if(!S.ready){host.innerHTML='<p class="vg-mute">'+(S.fail?"I dati di VGC Stats non sono ancora disponibili. Torna a trovarci presto.":"Caricamento…")+"</p>";return}
var vuoto=S.sx==="vr"&&!(IDX.events||[]).length;
host.innerHTML='<h2 class="vg-title">VGC Stats &amp; Live</h2>'+sxHtml()+vrBanner()+regBanner()+(vuoto?'<div class="vg-box">I tornei VR compariranno qui quando inizia il prossimo torneo del VR Circuit.</div>':seg())+'<div id="vg-ctl">'+ctl()+'</div><div id="vg-res"></div>';drawRes()}
function drawKeep(){var y=window.scrollY;draw();window.scrollTo(0,y)}

/* ---------- eventi ---------- */
function act(t){var a=t.dataset.vg,v=t.dataset.v,id=t.dataset.id;savePos();PEND=null;
if(a==="sx"){setSx(v)}
else if(a==="sec"){S.sec=v;S.mon=null;if(v==="swi"&&S.ev==="tot")S.ev=firstEv();draw()}
else if(a==="reg"){S.reg=v;S.msg="";draw()}
else if(a==="ev"){var e=evOf(id);if(e&&e.collected){S.ev=id;S.mon=null;S.sec="pok";draw();window.scrollTo(0,0)}else{S.msg="“"+E(e?e.city:"")+"” non è ancora stato raccolto: comparirà qui appena i dati saranno pronti.";drawKeep()}}
else if(a==="tot"){S.treg=v;S.ev="tot";S.mon=null;S.sec="pok";draw();window.scrollTo(0,0)}
else if(a==="fp"){S.fp=!S.fp;drawKeep()}
else if(a==="g"){S.g=v;drawKeep()}else if(a==="s"){S.s=v;drawKeep()}
else if(a==="mon"){S.mon=id;drawRes();window.scrollTo(0,host.offsetTop)}
else if(a==="bkm"){closeMon()}
else if(a==="it"){S.onlyIt=!S.onlyIt;S.shown=80;drawKeep()}
else if(a==="more"){S.shown+=80;drawRes()}
else if(a==="tp"){setOpen(id,!S.open[id]);drawRes()}
else if(a==="br"){S.br=!S.br;drawRes()}
else if(a==="opp"||a==="gosw"){S.sq="";S.onlyIt=false;setOpen(id,true);if(a==="gosw"){S.sec="swi";S.mon=null}
var d=D[S.ev],i=d?d.pl.findIndex(function(r){return String(r[0])===String(id)}):0;if(i>=S.shown)S.shown=i+1;draw();
setTimeout(function(){var el=document.getElementById("vgp-"+id);if(el){el.scrollIntoView({block:"start"});el.classList.add("hl");setTimeout(function(){el.classList.remove("hl")},1600)}},120)}
else if(a==="refresh"){var x=S.ev;if(!x||x==="tot"||t.disabled)return;var keep=D[x],old=keep&&keep.m&&keep.m.updated,t0=Date.now();t.disabled=true;t.textContent="Aggiorno…";
delete D[x];Object.keys(C).forEach(function(k){if(k.indexOf(x+"/")===0)delete C[k]});
loadEv(x,true).then(function(d){return{ok:1,nuovo:!!(old&&d&&d.m&&d.m.updated!==old)}},function(){D[x]=keep;return{ok:0}}).then(function(r){
setTimeout(function(){if(S.ev!==x)return;if(r.ok)setChk();S.rf=!r.ok?"err":r.nuovo?"new":"same";drawRes();
setTimeout(function(){S.rf="";var b=host&&host.querySelector('[data-vg="refresh"]');if(b){b.textContent="↻ Aggiorna";b.disabled=false}},2500)},Math.max(0,700-(Date.now()-t0)))})}}
function firstEv(){var e=IDX.events.filter(function(x){return x.collected&&x.reg===IDX.current})[0]||IDX.events.filter(function(x){return x.collected})[0];return e?e.id:null}
function onClick(ev){var t=ev.target.closest("[data-vg]");if(!t||!host||!host.contains(t))return;act(t)}
function onInput(ev){var t=ev.target,id=t.id;if(id==="vg-q"){S.q=t.value.trim();drawRes()}else if(id==="vg-pq"){S.pq=t.value.trim();drawRes()}else if(id==="vg-sq"){S.sq=t.value.trim();S.shown=80;drawRes()}}
function onChange(ev){var t=ev.target;if(t.id==="vg-ev"){S.ev=t.value==="tot"?"tot":t.value;if(S.ev==="tot")S.treg=S.treg||IDX.current;S.mon=null;draw()}
else if(t.id==="vg-pr"){S.reg=t.value||"all";S.msg="";draw()}}

/* ---------- avvio ---------- */
/* All'avvio, se ci sono due sorgenti, si leggono entrambi gli indici (piccoli) e si usa quello piu' recente: se Cloudflare e' rimasto indietro
   (limite raggiunto, codice scaduto...) l'app passa ai file del sito per un'ora. */
function firstIndex(){
if(BASES.length<2)return J("index.json");
if(C["index.json"])return C["index.json"];
function g(i){return fetch(BASES[i]+"index.json",{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).catch(function(){return null})}
var q=Promise.all([g(0),g(1)]).then(function(a){var p=a[0],r=a[1];
if(!p&&!r)throw new Error("nessuna sorgente");
if(!p){DOWN=Date.now()+600000;return r}
if(r&&String(r.updated)>String(p.updated)){DOWN=Date.now()+3600000;return r}
return p});
C["index.json"]=q;q.catch(function(){delete C["index.json"]});return q}
/* dopo un aggiornamento della pagina si resta dove eri: sezione e torneo si ricordano (solo in questa scheda del browser) */
function isReload(){try{var n=performance.getEntriesByType("navigation")[0];return n?n.type==="reload":!!(performance.navigation&&performance.navigation.type===1)}catch(e){return false}}
function navSave(){try{sessionStorage.setItem("vgcs-nav",JSON.stringify({s:S.sec,e:S.ev&&S.ev!=="tot"?S.ev:""}))}catch(e){}}
function navRestore(){if(!isReload())return;try{var n=JSON.parse(sessionStorage.getItem("vgcs-nav")||"null");if(!n)return;if(n.s==="arc"||n.s==="pok"||n.s==="swi")S.sec=n.s;if(n.e&&IDX.events.some(function(e){return e.id===n.e&&e.collected}))S.ev=n.e}catch(e){}}
/* il regionale in corso sta sempre in cima, anche se Pokedata non gli da una data */
function inCorsoPrima(a){var r=[],o=[];(a||[]).forEach(function(e){(e.status==="running"?r:o).push(e)});return r.concat(o)}
/* Formati dei vecchi tornei: [dal, al (incluso), chiave]. Si usa la data di FINE del torneo (il Masters si gioca sabato e domenica,
   anche quando il torneo inizia il venerdi' a cavallo di un cambio di formato). Regulation G e' tornato nel 2025: stesso gruppo. */
var FMT=[["2025-05-01","2025-08-31","I"],["2025-01-06","2025-04-30","G"],["2024-09-01","2025-01-05","H"],["2024-05-01","2024-08-31","G"],["2024-01-04","2024-04-30","F"],["2023-10-01","2024-01-03","E"],["2023-07-01","2023-09-30","D"],["2023-04-01","2023-06-30","C"],["2023-02-01","2023-03-31","B"],["2023-01-02","2023-01-31","A"],["2022-02-01","2022-08-31","S12"],["2020-03-01","2020-04-30","S3"],["2020-01-04","2020-02-29","S2"],["2019-04-02","2020-01-03","ULTRA"],["2019-01-08","2019-04-01","MOON"],["2018-09-04","2019-01-07","SUN"],["2017-09-01","2018-09-03","V18"]];
var FMTN={ULTRA:"Ultra Series (2019)",MOON:"Moon Series (2019)",SUN:"Sun Series (2018-19)",V18:"VGC 2018",S12:"Series 12",S3:"Series 3",S2:"Series 2"};
function fmtReg(e){var d=String(e.end||e.start||"");for(var i=0;i<FMT.length;i++)if(d>=FMT[i][0]&&d<=FMT[i][1])return"fmt-"+FMT[i][2];return"arch"}
function archCarica(x){if(!ARCH)return Promise.resolve();
function g(f){return fetch(ARCH+f,{cache:"no-cache"}).then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).catch(function(){return null})}
return Promise.all([g("index.json"),g("vincitori.json")]).then(function(a){var ix=a[0],w=a[1];if(!ix||!ix.events)return;
var have={};x.events.forEach(function(e){have[e.id]=1});
ix.events.forEach(function(e){if(!e.collected||have[e.id])return;ARCHID[e.id]=1;e.reg=fmtReg(e);e.arch=true;x.events.push(e)});
if(w&&w.events)w.events.forEach(function(e){if(ARCHID[e.id])WIN[e.id]=e})})}
var VRINFO=null,VRTM=0;
function vrCarica(){if(!VRB)return Promise.resolve();
function g(f){return fetch(VRB+f,{cache:"no-cache"}).then(function(r){if(!r.ok)throw 0;return r.json()}).catch(function(){return null})}
return Promise.all([g("index.json"),g("vincitori.json"),g("info.json")]).then(function(a){var ix=a[0],w=a[1];VRINFO=(a[2]&&typeof a[2]==="object")?a[2]:null;
if(!ix||!Array.isArray(ix.events))ix={events:[],current:(IDXR&&IDXR.current)||"M-C"};
ix.events.forEach(function(e){VRID[e.id]=1;e.vr=true});ix.events=inCorsoPrima(ix.events);IDXV=ix;
if(w&&w.events)w.events.forEach(function(e){if(VRID[e.id])WIN[e.id]=e})})}
function vrDur(ms){var m=Math.floor(ms/60000),d=Math.floor(m/1440),h=Math.floor(m%1440/60),n=m%60;return"tra "+(d?d+"g "+h+"h":h?h+"h "+n+"m":n+"m")}
function vrBanner(){if(S.sx!=="vr"||!VRINFO)return"";var p=VRINFO.prossimo||{},t=Date.parse(p.inizio||"");if(isNaN(t)||t<=Date.now())return"";
var q=new Date(t).toLocaleString(vloc(),{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"});setTimeout(vrTick,0);
return'<div class="vg-vrb" id="vg-vrb"><span class="vg-vrb-x"><b>'+E(p.nome||"Prossimo VR")+"</b> · "+E(q)+' · <span id="vg-vrc" data-t="'+t+'">'+vrDur(t-Date.now())+'</span></span><span class="vg-vrb-a">'+(p.iscrizioni?'<a href="'+E(p.iscrizioni)+'" target="_blank" rel="noopener">Iscriviti</a>':"")+(p.info?'<a href="'+E(p.info)+'" target="_blank" rel="noopener" title="Fonte: Victory Road">Info</a>':"")+"</span></div>"}
/* Regionali: banner del prossimo Regionale/Internazionale (come quello del VR). «Iscriviti» solo con le iscrizioni aperte. */
function regBanner(){if(S.sx==="vr")return"";var L=window.EVENTS||[],d=new Date(),oggi=d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2);
var p=L.filter(function(e){return e.mode==="regional"&&e.date&&e.date>oggi}).sort(function(a,b){return a.date<b.date?-1:a.date>b.date?1:0})[0];if(!p)return"";
var a=new Date(p.date+"T12:00:00"),b=new Date((p.end||p.date)+"T12:00:00"),gg=Math.round((a-new Date(oggi+"T12:00:00"))/864e5),
f=function(x,o){return x.toLocaleDateString(vloc(),o)},q=p.end&&p.end!==p.date?(a.getMonth()===b.getMonth()?a.getDate()+"–"+f(b,{day:"numeric",month:"short"}):f(a,{day:"numeric",month:"short"})+" – "+f(b,{day:"numeric",month:"short"})):f(a,{weekday:"short",day:"numeric",month:"short"}),
now=Date.now(),ap=!!p.signup&&(!p.opensAt||Date.parse(p.opensAt)<=now)&&(!p.regCloseAt||Date.parse(p.regCloseAt)>now);
return'<div class="vg-vrb vg-rgb"><span class="vg-vrb-x"><b>'+E(p.name||"Prossimo Regionale")+"</b> · "+E(q)+(p.where?" · "+E(p.where):"")+" · "+(gg===1?"domani":"tra "+gg+"g")+'</span><span class="vg-vrb-a">'+(ap?'<a href="'+E(p.signup)+'" target="_blank" rel="noopener">Iscriviti</a>':"")+(p.url?'<a href="'+E(p.url)+'" target="_blank" rel="noopener" title="Fonte: Serebii">Info</a>':"")+"</span></div>"}
function vrTick(){clearInterval(VRTM);if(!document.getElementById("vg-vrc"))return;VRTM=setInterval(function(){var el=document.getElementById("vg-vrc");if(!el){clearInterval(VRTM);return}var ms=Number(el.getAttribute("data-t"))-Date.now();el.textContent=ms>0?vrDur(ms):"sta per iniziare"},30000)}
function setSx(x){x=x==="vr"?"vr":"reg";if(S.sx===x)return;S.sx=x;IDX=x==="vr"?(IDXV||{events:[],current:(IDXR&&IDXR.current)||"M-C"}):IDXR;
S.reg=IDX.current||"all";S.treg=IDX.current;S.q="";S.msg="";S.sec="arc";S.mon=null;S.ev=firstEv();draw();window.scrollTo(0,0)}
function sxHtml(){return'<div class="vg-sx" role="group" aria-label="Regionali o VR"><button type="button" data-vg="sx" data-v="reg" aria-pressed="'+(S.sx!=="vr")+'">Regionali</button><button type="button" data-vg="sx" data-v="vr" aria-pressed="'+(S.sx==="vr")+'">VR</button></div>'}
function init(){return firstIndex().then(function(x){x.events=inCorsoPrima(x.events);IDX=x;S.treg=x.current;S.reg=x.current||"all";/* di base solo il regolamento attuale: i passati nel menu «Regolamenti passati» */return archCarica(x).then(function(){IDXR=x;return vrCarica()}).then(function(){navRestore();return J("vincitori.json").then(function(w){(w.events||[]).forEach(function(e){WIN[e.id]=e})}).catch(function(){})})}).then(function(){return J("ref.json").then(function(r){if(r&&r.t&&r.m)REF=r}).catch(function(){})}).then(function(){if(!S.ev)S.ev=firstEv();S.ready=true;goApply()}).catch(function(){S.fail=true})}
/* ---------- aggiornamento automatico (solo regionale in corso) ----------
   Pensato per tanta gente insieme: ogni controllo e' UNA richiesta a un file minuscolo (meta.json), senza numeri casuali
   nell'indirizzo (cosi' risponde la copia gia' pronta di GitHub e non il server), con tempi un po' sfalsati per ogni telefono.
   Il resto si scarica solo quando la data in meta.json cambia, e solo i file che sono davvero cambiati pesano.
   Se il server risponde male, i controlli si diradano da soli (fino a 8 volte piu' lenti). */
var LIVE_EVERY=window.VGCS_LIVE_MS||120000,LIVE_LOCK=false,LIVE_AT=0,LIVE_NEXT=0,LIVE_FAIL=0,LIVE_CHK=null,LIVE_X=0;
function liveGet(p){return dget(p,false)}
function setChk(){var t=new Date();LIVE_CHK={ev:S.ev,txt:"· controllato alle "+("0"+t.getHours()).slice(-2)+":"+("0"+t.getMinutes()).slice(-2)};var el=host&&host.querySelector(".vg-chk");if(el)el.textContent=LIVE_CHK.txt}
function liveWait(){return LIVE_EVERY*(0.8+Math.random()*0.4)*Math.pow(2,LIVE_FAIL)}
function liveTick(force){
if(LIVE_LOCK||!host||!S.ready||S.fail||document.visibilityState!=="visible"||!document.body.contains(host)||!host.getClientRects().length)return;
var x=S.ev,d=x&&x!=="tot"&&D[x];
if(!d||!d.m||d.m.complete||S.sec==="arc")return;
var now=Date.now();
if(force?now-LIVE_AT<15000:now<LIVE_NEXT)return;
LIVE_LOCK=true;LIVE_AT=now;
liveGet(x+"/meta.json").then(function(m){
if(S.ev!==x)return null;
LIVE_FAIL=0;setChk();
function piuNuovo(z){return z&&(z.updated>d.m.updated||(z.complete&&!d.m.complete))}
if(piuNuovo(m))return m;
/* niente di nuovo dalla sorgente in uso: ogni 10 minuti guardo anche l'altra; se e' piu' nuova, la prima e' rimasta indietro */
if(!LIVE_X)LIVE_X=Date.now();
if(BASES.length>1&&!ARCHID[x]&&!VRID[x]&&Date.now()>=DOWN&&Date.now()-LIVE_X>600000){LIVE_X=Date.now();
return fetch(BASES[1]+x+"/meta.json",{cache:"no-cache"}).then(function(r){return r.ok?r.json():null}).then(function(m2){if(piuNuovo(m2)){DOWN=Date.now()+3600000;return m2}return null}).catch(function(){return null})}
return null
}).then(function(m){
if(!m||S.ev!==x)return;
/* squadre: se l'impronta (tv) e' la stessa di prima non si riscaricano, si tengono quelle gia' in memoria (i giocatori hanno codici fissi) */
var tmUguali=!!(m.tv&&d.m&&d.m.tv===m.tv&&d.tm);
return Promise.all(["players","pokemon","teams","swiss"].map(function(f){return f==="teams"&&tmUguali?Promise.resolve(d.tm):liveGet(x+"/"+f+".json")})).then(function(a){
var nd={m:m,pl:a[0],pk:a[1],tm:a[2],sw:a[3],by:{}};a[0].forEach(function(p){nd.by[p[0]]=p});
Object.keys(C).forEach(function(k){if(k.indexOf(x+"/")===0)delete C[k]});
D[x]=nd;if(S.ev===x&&host&&document.body.contains(host)){drawRes();setChk()}})
}).catch(function(){LIVE_FAIL=Math.min(LIVE_FAIL+1,3)}).then(function(){LIVE_LOCK=false;LIVE_NEXT=Date.now()+liveWait()})}
setInterval(function(){liveTick(false)},15000);
document.addEventListener("visibilitychange",function(){if(document.visibilityState==="visible")liveTick(true)});

(function(){try{if(document.getElementById("vgcs-sx"))return;var st=document.createElement("style");st.id="vgcs-sx";
st.textContent=".vg-sx{display:flex;gap:0;margin:2px 0 12px;border:2px solid var(--line,#444);border-radius:999px;overflow:hidden;max-width:320px}.vg-sx button{flex:1;padding:9px 14px;font:inherit;font-weight:800;letter-spacing:.02em;border:0;background:transparent;color:inherit;cursor:pointer}.vg-sx button[aria-pressed=true][data-v=reg]{background:var(--coin,#ffd21f);color:var(--coin-ink,#4a3600)}.vg-sx button[aria-pressed=true][data-v=vr]{background:var(--vr,#86d8f0);color:#0b3a44}.vg-title{margin:0 0 6px;font-size:1.2rem}.vg-sx{margin:0 0 8px}.vg-vrb{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px 10px;border:2px solid var(--vr,#86d8f0);border-radius:12px;padding:6px 10px;margin:0 0 8px;font-size:.82rem}.vg-vrb-x{flex:1 1 190px;line-height:1.3}.vg-vrb-a{display:flex;gap:6px}.vg-vrb-a a{padding:3px 12px;border-radius:999px;font-size:.78rem;font-weight:800;text-decoration:none;background:var(--vr,#86d8f0);color:#0b3a44}.vg-rgb{border-color:#ffd21f}.vg-rgb .vg-vrb-a a{background:#ffd21f;color:#1d0b0d}";
(document.head||document.documentElement).appendChild(st)}catch(e){}})();
/* Tabella dei Pokemon: le colonne dei numeri non vanno a capo ("16,7" e "%" restavano separati); i nomi lunghi possono andare su due righe. */
(function(){try{if(document.getElementById("vgcs-fix-tab"))return;var st=document.createElement("style");st.id="vgcs-fix-tab";
st.textContent=".vgcs-host .vg-tw .vg-t td:not(:first-child){white-space:nowrap;padding-left:3px;padding-right:3px;font-size:.8rem}.vgcs-host .vg-tw .vg-t th:not(:first-child){padding-left:3px;padding-right:3px}.vgcs-host .vg-tw .vg-t th:first-child,.vgcs-host .vg-tw .vg-t td:first-child{white-space:normal;padding-left:7px}.vgcs-host .vg-tw .vg-t td .ph{margin-right:3px}.vgcs-host .vg-it{width:20px;height:20px;vertical-align:middle;margin-right:3px;flex:none}.vgcs-host .vg-bar .vg-it{width:18px;height:18px}.vgcs-host .vg-itb{display:inline-flex;align-items:center;justify-content:center;border-radius:6px;color:#fff;font:800 9px/1 system-ui,sans-serif;letter-spacing:-.3px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.25)}.vgcs-host .vg-bar .vg-itb{font-size:8px}.vgcs-host .vg-itd{position:relative;overflow:hidden;border-radius:6px;width:24px;height:24px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.28),0 1px 2px rgba(0,0,0,.35)}.vgcs-host .vg-itd i{position:absolute;left:2.5px;top:2px;font:800 10px/1 system-ui,-apple-system,sans-serif;font-style:normal;letter-spacing:0}.vgcs-host .vg-itd i.z{left:auto;top:auto;right:2.5px;bottom:2px}.vgcs-host .vg-br{padding:3px 6px}.vgcs-host .vg-brt{display:block;width:100%;background:none;border:0;color:inherit;font:inherit;font-weight:700;font-size:.9rem;line-height:1.2;padding:5px 0;text-align:center;cursor:pointer}.vgcs-host .vg-brg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;align-items:stretch;padding:0 0 5px}.vgcs-host .vg-brc{display:flex;flex-direction:column;min-width:0}.vgcs-host .vg-brm{flex:1;display:flex;flex-direction:column;justify-content:space-around;gap:3px}.vgcs-host .vg-brh{font-size:.64rem;font-weight:700;text-align:center;color:var(--mute);margin-bottom:3px;text-transform:uppercase;letter-spacing:.03em}.vgcs-host .vg-bm{border:1px solid var(--line);border-radius:6px;overflow:hidden;font-size:.66rem;line-height:1.15;background:var(--card)}.vgcs-host .vg-bp{display:block;width:100%;text-align:left;font:inherit;color:inherit;background:none;border:0;padding:1px 4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;cursor:pointer}.vgcs-host .vg-bp+.vg-bp{border-top:1px solid var(--line)}.vgcs-host .vg-bp.w{font-weight:700;box-shadow:inset 3px 0 0 var(--fill)}.vgcs-host .vg-bp.l{opacity:.6}.vgcs-host .vg-brw{text-align:center;font-size:.66rem;padding:5px 0}.vgcs-host .vg-live .btn{min-height:34px;padding:5px 12px;font-weight:700;margin-left:4px}.vgcs-host .vg-tys{display:inline-flex;gap:3px;margin-left:6px;vertical-align:middle;flex-wrap:nowrap}.vgcs-host .vg-ty{font-style:normal;font-weight:700;font-size:.55rem;line-height:1;padding:2px 4px;border-radius:7px;min-width:25px;text-align:center;letter-spacing:.02em;font-family:inherit}.vg-ty.vg-tyl{letter-spacing:0;font-size:.5rem;padding:2px 3px}.vgcs-host .vg-t td .vg-tys{display:flex;margin:3px 0 0 18px}.vgcs-host .vg-h .vg-tys{margin-left:8px}.vgcs-host .vg-ct{display:inline-block;width:15px;height:15px;vertical-align:-3px;margin-right:4px;flex:none}.vgcs-host .vg-ct svg{display:block;width:15px;height:15px}.vgcs-host .vg-mv{display:flex;flex-wrap:wrap;gap:0 6px;flex:0 0 calc(100% - 18px);margin:-4px 0 3px 18px;font-size:.65rem;line-height:1.35;color:var(--mute)}.vgcs-host .vg-mv>span{white-space:nowrap}.vgcs-host .vg-mv .vg-ct{width:10px;height:10px;margin-right:1px;vertical-align:-1px}.vgcs-host .vg-mv .vg-ct svg{width:10px;height:10px}.vgcs-host .vg-leg{margin:-2px 0 8px;font-size:.72rem;color:var(--mute)}.vgcs-host .vg-leg .vg-ct{width:13px;height:13px;margin-right:3px;vertical-align:-2px}.vgcs-host .vg-leg .vg-ct svg{width:13px;height:13px}";
(document.head||document.documentElement).appendChild(st)}catch(e){}})();
/* ---------- Ricerca giocatore (barra della home, in tutte le schede): torneo in corso (LIVE) + storico ---------- */
var INIT_P=null,PHIST=null,LIMON=false,MAPCC={};
function pn(s){return String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/\s+/g," ").trim()}
/* etichetta del tipo di torneo: usa le classi di colore che il sito ha gia' (Regionale oro, Special Event giallo, Internazionale verde, Mondiale nero, VR azzurro) */
function pTag(e){var k=String(e.kind||"");
if(e.org==="Victory Road"||e.vr||/^vr/i.test(String(e.id))||/^vr/i.test(k))return["VR","t-vr"];
if(/world/i.test(k))return["Mondiale","t-ww"];if(/international/i.test(k))return["Internazionale","t-int"];if(/special/i.test(k))return["Special Event","t-reg"];if(/national/i.test(k))return["Nazionale","t-gc"];if(/players cup/i.test(k))return["Players Cup","t-none"];if(/master ball/i.test(k))return["Master Ball","t-none"];if(/other/i.test(k))return["Torneo","t-none"];return["Regionale","t-rg"]}
function pReady(){if(S.ready)return Promise.resolve();if(S.fail)return Promise.resolve();return INIT_P||(INIT_P=init())}
function tuttiEv(){return((IDXR&&IDXR.events)||[]).concat((IDXV&&IDXV.events)||[])}
function pLive(qn){var ev=tuttiEv().filter(function(e){return e.status==="running"});
return Promise.all(ev.map(function(e){return J(e.id+"/players.json",true).then(function(rows){return{e:e,rows:rows}}).catch(function(){return null})})).then(function(a){var out=[];
a.forEach(function(x){if(!x||!Array.isArray(x.rows))return;x.rows.forEach(function(r){if(pn(r[1]).indexOf(qn)>-1)out.push({name:r[1],cc:r[2],e:x.e,live:true,pl:r[3],w:r[4],l:r[5]})})});return out})}
function pHist(){if(PHIST)return PHIST;
function g(u){return fetch(u,{cache:"no-cache"}).then(function(r){return r.ok?r.json():null}).catch(function(){return null})}
PHIST=Promise.all([g(BASE+"giocatori.json"),ARCH?g(ARCH+"giocatori.json"):Promise.resolve(null),VRB?g(VRB+"giocatori.json"):Promise.resolve(null),ARCH?g(ARCH+"limitless.json"):Promise.resolve(null)]).then(function(a){var L={};
a.forEach(function(x){if(!x)return;
if(x.t&&x.p&&!x.ids){LIMON=true;x.p.forEach(function(p){var k=pn(p[0])+"|"+p[1],o=L[k]||(L[k]={name:p[0],cc:p[1],pn:pn(p[0]),r:[]});
p[2].forEach(function(r){var t=x.t[r[0]];if(t)o.r.push({lim:{id:t[0],n:t[1],d:t[2],k:t[4]},pl:r[1]})})});return}
if(x.p&&x.ids)x.p.forEach(function(p){var k=pn(p[0])+"|"+p[1],o=L[k]||(L[k]={name:p[0],cc:p[1],pn:pn(p[0]),r:[]});
p[2].forEach(function(t){o.r.push({id:x.ids[t[0]],pl:t[1],w:t[2],l:t[3]})})});
(x.x||[]).forEach(function(m){var k=pn(m.n)+"|"+m.cc,o=L[k]||(L[k]={name:m.n,cc:m.cc,pn:pn(m.n),r:[]});o.r.push({man:m})})});/* UK e GB sono lo stesso paese (Pokedata scrive UK, gli altri GB) */
Object.keys(L).forEach(function(k){var o=L[k];if(o.cc!=="UK")return;var nk=o.pn+"|GB";if(L[nk]){L[nk].r=L[nk].r.concat(o.r)}else{o.cc="GB";L[nk]=o}delete L[k]});
/* lo stesso nome con paesi diversi (chi cambia paese di iscrizione) e' la stessa persona se non ha mai giocato lo stesso torneo: si uniscono; se hanno un torneo in comune sono due persone */
var gr={};Object.keys(L).forEach(function(k){if(L[k].cc)(gr[L[k].pn]=gr[L[k].pn]||[]).push(k)});
Object.keys(gr).forEach(function(n){var ks=gr[n];if(ks.length<2)return;ks.sort(function(a,b){return L[b].r.length-L[a].r.length});var main=L[ks[0]],ids={};main.r.forEach(function(x){if(x.id)ids[x.id]=1});
ks.slice(1).forEach(function(k){var o=L[k],cf=o.r.some(function(x){return x.id&&ids[x.id]});if(cf)return;o.r.forEach(function(x){if(x.id)ids[x.id]=1});main.r=main.r.concat(o.r);MAPCC[o.pn+"|"+o.cc]=main.cc;delete L[k]})});
var perNome={};Object.keys(L).forEach(function(k){if(L[k].cc)(perNome[L[k].pn]=perNome[L[k].pn]||[]).push(k)});
Object.keys(L).forEach(function(k){var o=L[k];if(o.cc||!perNome[o.pn]||perNome[o.pn].length!==1)return;var d=L[perNome[o.pn][0]];d.r=d.r.concat(o.r);delete L[k]});
return Object.keys(L).map(function(k){return L[k]})});return PHIST}
function pDate(d){if(!d)return"";try{var x=new Date(d+"T12:00:00");return isNaN(x.getTime())?"":x.toLocaleDateString(vloc(),{day:"numeric",month:"short",year:"numeric"})}catch(e){return""}}
function ccCanon(name,cc){cc=cc==="UK"?"GB":(cc||"");return MAPCC[pn(name)+"|"+cc]||cc}
function pRiga(r,nome,cc){var d=(r.live?'<span class="tag t-live">LIVE</span>':"")+'<span class="tag '+r.tag[1]+'">'+E(r.tag[0])+'</span><span class="pr-n">'+E(r.nome)+(r.data?" · "+E(r.data):"")+'</span><span class="pr-s">'+E(r.res)+"</span>";
return r.man?'<div class="pr-r pr-x">'+d+"</div>":r.lim?'<button type="button" class="pr-r" data-href="'+E(r.url)+'">'+d+"</button>":'<button type="button" class="pr-r" data-pid="'+E(r.id)+'" data-pn="'+E(nome)+'" data-cc="'+E(cc||"")+'" data-pl="'+E(r.pl||"")+'">'+d+"</button>"}
function cercaGiocatori(q,espandi){var qn=pn(q);if(qn.length<3)return Promise.resolve("");
var toks=qn.split(" ");
return pReady().then(function(){if(S.fail||!IDXR)return[[],[]];return Promise.all([pLive(qn),pHist()])}).then(function(a){var live=a[0],hist=a[1],EV={},P={};
tuttiEv().forEach(function(e){EV[e.id]=e});
function porta(name,cc){var k=pn(name)+"|"+cc;return P[k]||(P[k]={name:name,cc:cc,rows:[],ids:{}})}
function aggiungi(p,e,x){if(p.ids[e.id])return;p.ids[e.id]=1;var t=pTag(e);
p.rows.push({id:e.id,pl:x.pl,live:!!x.live,tag:t,nome:e.city||e.name,data:pDate(e.vr?e.start:(e.end||e.start)),d:String((e.vr?e.start:(e.end||e.start))||""),res:(x.pl?x.pl+"° · ":"")+(x.w!=null?x.w+"-"+x.l:"")})}
function vicino(p,d){var t=Date.parse(d+"T12:00:00");if(isNaN(t))return false;return p.rows.some(function(r){if(!r.d||r.approx)return false;var u=Date.parse(r.d+"T12:00:00");return!isNaN(u)&&Math.abs(u-t)<=3*86400000})}
var STOP={championships:1,championship:1,regional:1,regionals:1,special:1,event:1,national:1,nationals:1,international:1,showdown:1,pokemon:1,series:1,season:1,premier:1,challenge:1,midseason:1,world:1,worlds:1,open:1};
function parole(s){return pn(s).split(/[^a-z0-9]+/).filter(function(w){return w.length>=4&&!STOP[w]})}
/* un risultato scritto a mano con il solo anno vale per lo stesso torneo di Limitless se e' nello stesso anno e il nome ha una parola in comune (es. «roma») */
function stessoMan(p,l){var pa=parole(l.n);return p.rows.some(function(r){if(!(r.man&&r.approx&&String(l.d).slice(0,4)===String(r.d).slice(0,4)))return false;return(r.k&&r.k===l.k&&/^national/i.test(l.k))||parole(r.nome).some(function(w){return pa.indexOf(w)>-1})})}
function aggiungiLim(p,x){var l=x.lim,key="l:"+l.id;if(p.ids[key]||vicino(p,l.d)||stessoMan(p,l))return;p.ids[key]=1;
p.rows.push({id:"",lim:true,url:"https://limitlessvgc.com/tournaments/"+l.id,live:false,tag:pTag({kind:l.k}),nome:l.n,data:pDate(l.d),d:l.d||"",res:x.pl?x.pl+"°":""})}
function aggiungiMan(p,m){var key="m:"+m.t+"|"+(m.d||m.a);if(p.ids[key])return;p.ids[key]=1;var t=pTag({kind:m.k});
p.rows.push({id:"",man:true,k:m.k,approx:!m.d,live:false,tag:[m.e||t[0],m.c||t[1]],nome:m.t,data:m.d?pDate(m.d):(m.a?String(m.a):""),d:m.d||(m.a?m.a+"-07-01":""),res:m.r||(m.pl?m.pl+"°":"")})}
live.forEach(function(x){aggiungi(porta(x.name,ccCanon(x.name,x.cc)),x.e,x)});
hist.forEach(function(h){if(!toks.every(function(t){return h.pn.indexOf(t)>-1}))return;var p=null;
var lims=[];h.r.forEach(function(x){if(x.man){if(!p)p=porta(h.name,h.cc);aggiungiMan(p,x.man);return}if(x.lim){lims.push(x);return}var e=EV[x.id];if(!e)return;if(!p)p=porta(h.name,h.cc);aggiungi(p,e,x)});
if(lims.length){if(!p)p=porta(h.name,h.cc);lims.forEach(function(x){aggiungiLim(p,x)})}});
var list=Object.keys(P).map(function(k){return P[k]});
list.forEach(function(p){p.rows.sort(function(a,b){return(b.live?1:0)-(a.live?1:0)||(a.d<b.d?1:a.d>b.d?-1:0)});p.live=p.rows.some(function(r){return r.live})});
list.sort(function(a,b){return(b.live?1:0)-(a.live?1:0)||(a.rows[0].d<b.rows[0].d?1:-1)});list=list.slice(0,8);
if(!list.length)return'<div class="pr-box"><p class="pr-none">Nessun giocatore trovato per «'+E(q)+'».</p></div>';
var SCH=window.SCHEDE;window.VGCS_PR={};
return'<div class="pr-box">'+list.map(function(p){var sb=SCH?SCH.bottone(p.name,p.cc):"";if(sb){var sid=(sb.match(/data-sch="([^"]+)"/)||[])[1];if(sid)window.VGCS_PR[sid]={rows:p.rows,live:p.live,nome:p.name,cc:p.cc}}
var sid2=sb?(sb.match(/data-sch="([^"]+)"/)||[])[1]:"";
/* chi ha la scheda allenatore: piccolo pulsante «Apri scheda allenatore» tra il nome e «Scheda»; le righe restano come per tutti
   (in più una copia nascosta di tutte le righe, per i tocchi sui risultati dentro la scheda) */
var apri=sid2?'<button type="button" class="pr-sch pr-schl" data-sch="'+E(sid2)+'">Apri scheda allenatore ›</button>':"";
return'<div class="pr-p"><div class="pr-h"><b>'+E(p.name)+'</b><span class="pr-cc">'+E(p.cc)+'</span>'+apri+sb+'</div>'+
(sid2?'<div class="pr-nasc" data-sch-r="'+E(sid2)+'" hidden>'+p.rows.map(function(r){return pRiga(r,p.name,p.cc)}).join("")+'</div>':"")+
(espandi&&espandi===pn(p.name)+"|"+p.cc?p.rows:p.rows.slice(0,5)).map(function(r){return pRiga(r,p.name,p.cc)}).join("")+
(p.rows.length>5&&!(espandi&&espandi===pn(p.name)+"|"+p.cc)?'<button type="button" class="pr-more" data-k="'+E(pn(p.name)+"|"+p.cc)+'">+ '+(p.rows.length-5)+" altri tornei</button>":"")+"</div>"}).join("")+(LIMON?'<p class="pr-fonte">Storico dei giocatori: Pokédata e <a href="https://limitlessvgc.com" target="_blank" rel="noopener">Limitless VGC</a></p>':"")+"</div>"})}
function apriGiocatore(id,name,cc,pl){var vr=!!VRID[id];if(vr&&S.sx!=="vr"&&IDXV){S.sx="vr";IDX=IDXV;S.reg=IDX.current||"all";S.treg=IDX.current}else if(!vr&&S.sx==="vr"&&IDXR){S.sx="reg";IDX=IDXR;S.reg=IDX.current||"all";S.treg=IDX.current}
S.ev=id;S.sec="swi";S.sq="";S.onlyIt=false;S.mon=null;S.shown=80;S.fn={ev:id,n:pn(name),cc:String(cc||""),pl:pl?Number(pl):null};PEND=null;if(host&&S.ready)draw()}
/* Da una notifica: apre la Swiss del torneo (VR o Regionale) con il tabellone TOP 8 aperto e portato in vista. */
function slugNome(s){return String(s||"").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")}
function goApply(){var g=S.go;if(!g)return;var vr=g.sx==="vr",L=vr?IDXV:IDXR;if(!L||!L.events)return;S.go=null;
var k=String(g.key||""),sl=slugNome(k),ev=null;
if(vr)ev=L.events.filter(function(e){return String(e.id)===k||slugNome(e.name)===sl||slugNome(e.id)===sl})[0]||L.events[0];
else ev=L.events.filter(function(e){return String(e.id)===k})[0];
if(!ev)return;
if(vr){S.sx="vr";IDX=IDXV}else{S.sx="reg";IDX=IDXR}
S.reg=ev.reg||IDX.current||"all";S.treg=ev.reg||IDX.current;S.ev=ev.id;S.sec="swi";S.sq="";S.onlyIt=false;S.mon=null;S.shown=80;S.br=true;S.brGo=true;S.fn=null;PEND=null}
function vaiAlBr(){if(!S.brGo)return;S.brGo=false;setTimeout(function(){var el=host&&host.querySelector(".vg-br");if(el)el.scrollIntoView({block:"start"})},150)}
window.VGCS={cerca:cercaGiocatori,apri:apriGiocatore,vai:function(sx,key){S.go={sx:sx,key:key};if(host&&S.ready){goApply();draw()}},mount:function(h){if(host&&host!==h){host.removeEventListener("click",onClick);host.removeEventListener("input",onInput);host.removeEventListener("change",onChange)}
host=h;h.addEventListener("click",onClick);h.addEventListener("input",onInput);h.addEventListener("change",onChange);
if(S.ready||S.fail){draw();return}draw();init().then(draw)},
back:function(){if(!host||!S.ready||S.fail)return false;
if(S.sec==="swi"){for(var i=OQ.length-1;i>=0;i--){var id=OQ[i],el=document.getElementById("vgp-"+id);if(S.open[id]&&el&&host.contains(el)){setOpen(id,false);drawRes();setTimeout(function(){var e2=document.getElementById("vgp-"+id);if(e2){var r=e2.getBoundingClientRect();if(r.top<0||r.top>window.innerHeight)e2.scrollIntoView({block:"nearest"})}},60);return true}}}
if(S.mon){closeMon();return true}
if(S.sec!=="arc"){savePos();S.sec="arc";S.mon=null;draw();var y=POS.arc;toY(y!=null?y:0);return true}
return false}};
})();
