"use strict";
const $=id=>document.getElementById(id);
const defaultPlace={name:"Caussens",region:"Gers, France",latitude:43.94303,longitude:.42398};
let settings={default:defaultPlace,places:[defaultPlace],theme:"auto",wind:"kmh",temperature:"c",days:7};
let active=defaultPlace,response=null,dayIndex=0,selectedHour=0,metric="temp",requestSerial=0,searchSerial=0,toastTimer,saveQueue=Promise.resolve(),chartPositions=[];
let systemDark=new URLSearchParams(location.search).get("system_dark")==="1" || (!new URLSearchParams(location.search).has("system_dark") && matchMedia("(prefers-color-scheme: dark)").matches);
let systemAccent=new URLSearchParams(location.search).get("system_accent")||"";
const dfr=new Intl.DateTimeFormat("fr-FR",{weekday:"long",day:"numeric",month:"long"});
const shortfr=new Intl.DateTimeFormat("fr-FR",{day:"numeric",month:"short"});
const dayfr=new Intl.DateTimeFormat("fr-FR",{weekday:"long"});
const fmt=new Intl.NumberFormat("fr-FR",{maximumFractionDigits:1});
const cap=s=>s?s[0].toUpperCase()+s.slice(1):"";
const parseDate=s=>new Date((s||"1970-01-01").slice(0,10)+"T12:00:00");
const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const same=(a,b)=>a&&b&&Math.abs(a.latitude-b.latitude)<.00001&&Math.abs(a.longitude-b.longitude)<.00001;
const val=(v)=>typeof v==="number"&&Number.isFinite(v);
const rounded=v=>val(v)?Math.round(v):"—";
const dec=v=>val(v)?fmt.format(v):"—";
const tval=v=>val(v)?(settings.temperature==="f"?v*1.8+32:v):null;
const temp=v=>val(v)?Math.round(tval(v))+"°":"—";
const tempUnit=()=>settings.temperature==="f"?"°F":"°C";
const wval=v=>val(v)?(settings.wind==="ms"?v/3.6:v):null;
const wind=v=>val(v)?(settings.wind==="ms"?dec(wval(v)):rounded(v)):"—";
const windUnit=()=>settings.wind==="ms"?"m/s":"km/h";
const percent=v=>val(v)?rounded(v)+" %":"—";
const hour=s=>typeof s==="string"&&s.includes("T")?s.split("T")[1].slice(0,5):"—";
const get=(o,k,i)=>o&&Array.isArray(o[k])?o[k][i]:undefined;
const data=()=>response?.data;
const daily=(k,i=dayIndex)=>get(data()?.daily,k,i);
const current=()=>data()?.current||{};
function weather(code,isDay=true){
 let label="Données indisponibles",kind="unknown",sky="cloudy";
 if(code===0){label=isDay?"Ciel dégagé":"Nuit claire";kind=isDay?"sunny":"moon";sky="clear";}
 else if(code===1){label="Ciel peu nuageux";kind=isDay?"partly":"partly moon";sky="clear";}
 else if(code===2){label="Éclaircies";kind=isDay?"partly":"partly moon";sky="cloudy";}
 else if(code===3){label="Ciel couvert";kind="overcast";sky="cloudy";}
 else if([45,48].includes(code)){label=code===48?"Brouillard givrant":"Brouillard";kind="fog";sky="foggy";}
 else if([51,53,55,56,57].includes(code)){label=[56,57].includes(code)?"Bruine verglaçante":"Bruine";kind="rain";sky="rainy";}
 else if([61,63,65,66,67].includes(code)){label=({61:"Pluie faible",63:"Pluie modérée",65:"Forte pluie",66:"Pluie verglaçante",67:"Forte pluie verglaçante"})[code];kind="rain";sky="rainy";}
 else if([71,73,75,77,85,86].includes(code)){label=({71:"Neige faible",73:"Neige modérée",75:"Forte neige",77:"Grains de neige",85:"Averses de neige",86:"Fortes averses de neige"})[code];kind="snow";sky="snowy";}
 else if([80,81,82].includes(code)){label=({80:"Averses faibles",81:"Averses",82:"Fortes averses"})[code];kind="rain";sky="rainy";}
 else if([95,96,99].includes(code)){label=code===95?"Orage":"Orage avec grêle";kind="thunder";sky="stormy";}
 return {label,kind,sky};
}
function wx(code,isDay=true,decorative=false){
 const w=weather(code,isDay);
 let inner="";
 if(w.kind==="unknown")inner="?";
 else{
  if(w.kind.includes("sunny")||w.kind.includes("partly")||w.kind.includes("moon"))inner+='<i class="sky-orb"></i>';
  if(!["sunny","moon"].includes(w.kind))inner+='<i class="cloud-body"></i>';
  if(["rain","snow","thunder"].includes(w.kind))inner+='<i class="drops"><b></b><b></b><b></b></i>';
  if(w.kind==="thunder")inner+='<i class="bolt"></i>';
  if(w.kind==="fog")inner+='<i class="fog-lines"></i>';
 }
 return '<span class="wx '+w.kind+'" '+(decorative?'aria-hidden="true"':'role="img" aria-label="'+w.label+'" title="'+w.label+'"')+'>'+inner+'</span>';
}
function direction(v){return val(v)?["N","N.-E.","E","S.-E.","S","S.-O.","O","N.-O."][Math.round(v/45)%8]:"—"}
function api(path,options){
 return fetch("api/"+path,options).then(async r=>{
  const j=await r.json();if(!r.ok||j.error)throw new Error(j.error||"Service indisponible.");return j;
 });
}
function applyTheme(){
 const root=document.documentElement;
 const applied=settings.theme==="auto"?(systemDark?"dark":"light"):settings.theme;
 root.dataset.theme=applied;
 root.style.removeProperty("--accent");
 // Use the system accent only when it has sufficient contrast on both surfaces.
 if(settings.theme==="auto"&&/^#[a-fA-F0-9]{6}$/.test(systemAccent)){
  const lum=hex=>{const parts=hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);return .2126*parts[0]+.7152*parts[1]+.0722*parts[2]};
  const contrast=(a,b)=>{let x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
  const surfaces=applied==="dark"?["#17263a","#203149","#0d1828"]:["#ffffff","#edf3f9","#f2f6fb"];
  if(surfaces.every(bg=>contrast(systemAccent,bg)>=4.5))root.style.setProperty("--accent",systemAccent);
 }
 if(response)requestAnimationFrame(drawChart);
}
window.setSystemDark=v=>{systemDark=v;applyTheme()};
window.setSystemTheme=(dark,accent)=>{systemDark=Boolean(dark);systemAccent=accent||"";applyTheme()};
if(matchMedia("(prefers-color-scheme: dark)").addEventListener){
 matchMedia("(prefers-color-scheme: dark)").addEventListener("change",e=>{if(!new URLSearchParams(location.search).has("system_dark"))window.setSystemDark(e.matches)});
}
function toast(message){
 clearTimeout(toastTimer);$("toast").textContent=message;$("toast").hidden=false;
 toastTimer=setTimeout(()=>{$("toast").hidden=true},4200);
}
function saveSettings(){
 const snap=JSON.stringify(settings);
 saveQueue=saveQueue.catch(()=>{}).then(()=>api("settings",{method:"POST",headers:{"Content-Type":"application/json"},body:snap})).catch(()=>{toast("Les réglages n’ont pas pu être enregistrés.")});
 return saveQueue;
}
function note(msg){$("notice").textContent=msg||"";$("notice").hidden=!msg}
function header(){
 $("page-title").textContent=active.name;$("header-place").textContent=active.name;$("subtitle").textContent=active.region||"";
 const fav=same(active,settings.default),btn=$("default-button");
 btn.textContent=fav?"★":"☆";btn.classList.toggle("is-default",fav);
 btn.title=fav?"Lieu par défaut":"Définir ce lieu par défaut";btn.setAttribute("aria-label",btn.title);
 $("setting-default").textContent=settings.default.name;
}
function status(text,type){
 $("update").className="update "+(type||"");
 $("update").lastElementChild.textContent=text;
}
function refreshStatus(){
 if(!response)return;
 let when=new Date(response.downloaded_at*1000),stamp=Number.isFinite(when.getTime())?new Intl.DateTimeFormat("fr-FR",{day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"}).format(when):"inconnue";
 status(response.source==="stale"?"Dernière mise à jour : "+stamp:"Mis à jour : "+stamp,response.source==="stale"?"stale":"");
}
function setLoading(){
 $("dashboard").hidden=true;$("loading").hidden=false;$("loading-title").textContent="Un œil sur le ciel…";
 $("loading-text").textContent="Chargement des prévisions en cours.";$("retry-button").hidden=true;
}
function selectPlace(p,makeDefault=false){
 const changed=!same(active,p);active=p;
 settings.places=[p,...settings.places.filter(q=>!same(q,p))].slice(0,14);
 if(makeDefault)settings.default=p;
 header();saveSettings();closeModal();
 if(makeDefault)toast("Lieu par défaut : "+p.name);
 if(changed||!response){dayIndex=0;selectedHour=0;loadWeather(false,true);}
}
async function loadWeather(force=false,reset=false){
 const serial=++requestSerial;
 if(reset){response=null;clearEphemeris();clearVigilance();setLoading();note("");$("heading-date").textContent="MÉTÉO LOCALE";renderVigilance();}
 $("refresh-button").disabled=true;$("refresh-button").classList.add("spinning");status("Actualisation en cours…","loading");
 try{
  const args=new URLSearchParams({...active,force:force?"1":"0"});
  const result=await api("forecast?"+args);
  if(serial!==requestSerial)return;
  const previousDate=(!reset&&data()?.daily?.time?.[dayIndex])||null;
  response=result;
  if(previousDate){const i=data().daily.time.indexOf(previousDate);dayIndex=i>=0&&i<settings.days?i:0}else dayIndex=0;
  selectedHour=initialHour();
  $("dashboard").hidden=false;$("loading").hidden=true;note(result.warning||"");
  refreshStatus();render();
 }catch(e){
  if(serial!==requestSerial)return;
  if(response){response.source="stale";note("Actualisation impossible. Affichage des dernières données disponibles.");refreshStatus();renderHero();}
  else{
   $("loading").hidden=false;$("loading-title").textContent="Le ciel reste un mystère";
   $("loading-text").textContent=e.message||"Impossible de charger la météo.";$("retry-button").hidden=false;
   status("Météo indisponible","stale");
  }
 }finally{
  if(serial===requestSerial){$("refresh-button").disabled=false;$("refresh-button").classList.remove("spinning")}
 }
}
function hourIndices(){
 const day=data()?.daily?.time?.[dayIndex];
 return (data()?.hourly?.time||[]).map((s,i)=>s.startsWith(day)?i:-1).filter(i=>i>=0);
}
function initialHour(){
 const rows=hourIndices();
 if(!rows.length)return 0;
 if(dayIndex!==0)return Math.min(12,rows.length-1);
 const now=current().time;
 let found=rows.findIndex(i=>String(data().hourly.time[i]).slice(0,13)===String(now).slice(0,13));
 return found>=0?found:0;
}
let ephemerisSerial=0, ephemerisDate="", ephemerisFailed=false;
function clearEphemeris(){
 ++ephemerisSerial;ephemerisDate="";ephemerisFailed=false;
 $("ephemeris-date").textContent="Éphéméride";
 $("saint-name").textContent="—";$("saint-description").textContent="";
 $("saint-excerpt").textContent="";$("saint-source").href="https://nominis.cef.fr/";
}
async function renderEphemeris(retry=false){
 const date=daily("time");
 if(!date||!/^\d{4}-\d{2}-\d{2}$/.test(date))return;
 if(date===ephemerisDate&&!(retry&&ephemerisFailed))return;
 const serial=++ephemerisSerial;ephemerisDate=date;ephemerisFailed=false;
 $("ephemeris-date").textContent="Éphéméride · "+dfr.format(parseDate(date));
 $("saint-name").textContent="Chargement…";
 $("saint-description").textContent="";$("saint-excerpt").textContent="";
 $("saint-source").href="https://nominis.cef.fr/";
 try{
  const result=await api("ephemeris?"+new URLSearchParams({date}));
  if(serial!==ephemerisSerial)return;
  if(result.date!==date)throw new Error("Date inattendue");
  $("saint-name").textContent=result.name;
  $("saint-description").textContent=result.description;
  $("saint-excerpt").textContent=result.excerpt? "« "+result.excerpt+" »":"";
  if(typeof result.url==="string"&&result.url.startsWith("https://nominis.cef.fr/"))$("saint-source").href=result.url;
 }catch(e){
  if(serial!==ephemerisSerial)return;
  ephemerisFailed=true;
  $("saint-name").textContent="Éphéméride indisponible";
  $("saint-description").textContent="Réessayez lors de la prochaine actualisation.";
 }
}
let vigilanceSerial=0,vigilanceKey="";
function clearVigilance(){
 ++vigilanceSerial;vigilanceKey="";$("vigilance").hidden=true;
}
const warningTime=new Intl.DateTimeFormat("fr-FR",{timeZone:"Europe/Paris",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"});
async function renderVigilance(force=false){
 const parts=new Intl.DateTimeFormat("en",{timeZone:"Europe/Paris",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
 const field=k=>parts.find(p=>p.type===k).value;
 const date=daily("time")||[field("year"),field("month"),field("day")].join("-");
 const key=[active.latitude,active.longitude,date].join(":");
 if(!force&&key===vigilanceKey)return;
 vigilanceKey=key;const serial=++vigilanceSerial;
 const panel=$("vigilance"),list=$("vigilance-list"),detail=$("vigilance-detail"),title=$("vigilance-title");
 panel.hidden=false;panel.className="vigilance";
 title.textContent="Vigilance météo · "+dfr.format(parseDate(date));
 detail.textContent="Consultation des alertes officielles…";list.replaceChildren();
 try{
  const result=await api("vigilance?"+new URLSearchParams({...active,date}));
  if(serial!==vigilanceSerial)return;
  if(result.department)title.textContent="Vigilance météo · "+result.department+" · "+dfr.format(parseDate(date));
  if(result.status==="reported"&&result.warnings.length){
   const level=result.warnings[0].level;
   if(["jaune","orange","rouge"].includes(level))panel.classList.add(level);
   detail.textContent="Vigilance "+level+" · Flux actualisé le "+warningTime.format(new Date(result.updated));
   for(const a of result.warnings){
    const row=document.createElement("li");
    row.textContent=a.event+" — "+a.level+" · du "+warningTime.format(new Date(a.onset))+" au "+warningTime.format(new Date(a.expires));
    list.append(row);
   }
  }else if(result.status==="no_report"){
   detail.textContent="Aucune alerte trouvée dans le flux pour cette date. Consultez le bulletin officiel.";
  }else if(result.status==="out_of_range"){
   detail.textContent="Vigilance disponible uniquement pour aujourd’hui et demain.";
  }else if(result.status==="outside"){
   detail.textContent="Vigilance intégrée disponible pour la France métropolitaine uniquement.";
  }else detail.textContent="Données de vigilance indisponibles. Consultez le bulletin officiel.";
 }catch(e){
  if(serial!==vigilanceSerial)return;
  panel.className="vigilance";list.replaceChildren();
  detail.textContent="Données de vigilance indisponibles. Consultez le bulletin officiel.";
 }
}
function render(){
 if(!response)return;
 $("heading-date").textContent=cap(dfr.format(parseDate(data().daily.time[0])));
 renderHero();renderDaily();renderHours();renderDayDetails();renderEphemeris(true);renderVigilance(true);
}
function renderHero(){
 const c=current(), w=weather(c.weather_code,c.is_day!==0), h=$("hero");
 h.className="hero "+w.sky+(c.is_day===0?" night":"");
 $("hero-label").textContent=response.source==="stale"?"Dernières données enregistrées":"En ce moment";
 $("current-temp").innerHTML=val(c.temperature_2m)?Math.round(tval(c.temperature_2m))+"<span>"+tempUnit()+"</span>":"—";
 $("current-condition").textContent=w.label;
 $("current-feels").textContent="Ressenti : "+temp(c.apparent_temperature)+(val(c.apparent_temperature)?tempUnit().slice(1):"");
 $("hero-range").innerHTML='<span>↓ '+temp(daily("temperature_2m_min",0))+' min.</span><span>↑ '+temp(daily("temperature_2m_max",0))+' max.</span>';
 $("hero-art").innerHTML=wx(c.weather_code,c.is_day!==0,true);
 $("sunrise").textContent=hour(daily("sunrise",0));$("sunset").textContent=hour(daily("sunset",0));
 const specs=[
  ["➤","Vent",wind(c.wind_speed_10m),windUnit(),"Direction : "+direction(c.wind_direction_10m),"wind"],
  ["♦","Humidité",rounded(c.relative_humidity_2m),"%","Humidité relative",""],
  ["◉","Pression",rounded(c.pressure_msl),"hPa","Au niveau de la mer","pressure"],
  ["☂","Pluie aujourd’hui",rounded(daily("precipitation_probability_max",0)),"%","Probabilité max.",""]
 ];
 $("metrics").innerHTML=specs.map(([symbol,label,value,unit,desc,cls])=>'<article class="metric"><div class="metric-top"><span class="metric-icon '+cls+'" aria-hidden="true">'+symbol+'</span><span class="metric-label">'+label+'</span></div><strong>'+value+' <small>'+unit+'</small></strong><p>'+desc+'</p></article>').join("");
}
function renderDaily(){
 const d=data().daily, count=Math.min(settings.days,d.time.length);
 $("days-select").querySelectorAll("button").forEach(b=>{let sh=Number(b.dataset.days)===settings.days;b.classList.toggle("selected",sh);b.setAttribute("aria-pressed",String(sh))});
 const lows=(d.temperature_2m_min||[]).slice(0,count).filter(val),highs=(d.temperature_2m_max||[]).slice(0,count).filter(val);
 const min=lows.length?Math.min(...lows):0,max=highs.length?Math.max(...highs):min+1,range=Math.max(max-min,1);
 const list=$("daily-list");list.replaceChildren();
 d.time.slice(0,count).forEach((date,i)=>{
  const dt=parseDate(date),lo=get(d,"temperature_2m_min",i),hi=get(d,"temperature_2m_max",i),prob=get(d,"precipitation_probability_max",i),code=get(d,"weather_code",i);
  const x=val(lo)?Math.max(0,Math.min(100,(lo-min)/range*100)):0;
  const width=val(hi)&&val(lo)?Math.max(0,Math.min(100-x,(hi-lo)/range*100)):0;
  const label=i===0?"Aujourd’hui":i===1?"Demain":cap(dayfr.format(dt));
  const b=document.createElement("button");b.className="day-row"+(dayIndex===i?" selected":"");b.type="button";b.setAttribute("aria-pressed",String(dayIndex===i));
  b.title=label+" : "+weather(code).label+", "+temp(lo)+" / "+temp(hi)+", pluie "+percent(prob);
  b.innerHTML='<span class="day-label"><strong>'+label+'</strong><small>'+esc(shortfr.format(dt))+'</small></span><span class="day-wx">'+wx(code,true)+'<span class="rain-chance">'+(val(prob)?rounded(prob)+" %":"—")+'</span></span><span class="range-section"><span class="minimum">'+temp(lo)+'</span><span class="range-track"><span class="range-fill" style="left:'+x+'%;width:'+width+'%;'+(!val(lo)||!val(hi)?"display:none":"")+'"></span></span><span class="maximum">'+temp(hi)+'</span></span>';
  b.addEventListener("click",()=>{dayIndex=i;selectedHour=initialHour();renderDaily();renderHours();renderDayDetails();renderEphemeris();renderVigilance()});
  list.append(b);
 });
}
function renderDayDetails(){
 $("day-detail-title").textContent=dayIndex===0?"La journée en détail":cap(dfr.format(parseDate(data().daily.time[dayIndex])));
 const uv=daily("uv_index_max"),gust=daily("wind_gusts_10m_max"),sun1=hour(daily("sunrise")),sun2=hour(daily("sunset"));
 let uvLabel=!val(uv)?"—":uv<3?"Faible":uv<6?"Modéré":uv<8?"Élevé":uv<11?"Très élevé":"Extrême";
 const pairs=[["Précipitations",dec(daily("precipitation_sum"))+" mm"],["Rafales maximales",wind(gust)+" "+windUnit()],
 ["Indice UV maximal",dec(uv)+" · "+uvLabel],["Lever du soleil",sun1],["Coucher du soleil",sun2],["Vent dominant",direction(daily("wind_direction_10m_dominant"))]];
 $("day-details").innerHTML=pairs.map(([k,v])=>'<div class="day-value"><span>'+k+'</span><strong>'+esc(v)+'</strong></div>').join("");
}
function renderHours(){
 const h=data().hourly, rows=hourIndices(), date=data().daily.time[dayIndex];
 $("hourly-title").textContent=dayIndex===0?"Au fil des heures":cap(dfr.format(parseDate(date)));
 $("hourly-subtitle").textContent="Prévisions heure par heure · "+(data().timezone_abbreviation||"heure locale");
 const track=$("hour-track");track.replaceChildren();
 selectedHour=Math.max(0,Math.min(selectedHour,rows.length-1));
 rows.forEach((i,j)=>{
  const time=hour(h.time[i]),t=get(h,"temperature_2m",i),prob=get(h,"precipitation_probability",i),code=get(h,"weather_code",i);
  const b=document.createElement("button");b.type="button";b.className="hour-chip"+(selectedHour===j?" selected":"");b.setAttribute("aria-pressed",String(selectedHour===j));
  b.title=time+" : "+weather(code,get(h,"is_day",i)!==0).label+", "+temp(t)+", pluie "+percent(prob);
  b.innerHTML='<span>'+time+'</span>'+wx(code,get(h,"is_day",i)!==0,true)+'<strong>'+temp(t)+'</strong><small>☂ '+percent(prob)+'</small>';
  b.addEventListener("click",()=>selectHour(j,true));track.append(b);
 });
 requestAnimationFrame(()=>{selectHour(selectedHour,true);drawChart()});
}
function selectHour(index,scroll=false){
 const rows=hourIndices(),h=data()?.hourly;if(!rows.length)return;
 selectedHour=Math.max(0,Math.min(index,rows.length-1));
 const i=rows[selectedHour],chips=$("hour-track").children;
 Array.from(chips).forEach((b,j)=>{b.classList.toggle("selected",j===selectedHour);b.setAttribute("aria-pressed",String(j===selectedHour))});
 if(scroll&&chips[selectedHour]){
  const el=chips[selectedHour],track=$("hour-track");
  const a=el.getBoundingClientRect(),b=track.getBoundingClientRect();
  if(a.left<b.left||a.right>b.right)
   track.scrollLeft=Math.max(0,track.scrollLeft+a.left-b.left-track.clientWidth/2+el.offsetWidth/2);
 }
 let v=metric==="rain"?percent(get(h,"precipitation_probability",i)):metric==="wind"?wind(get(h,"wind_speed_10m",i))+" "+windUnit():temp(get(h,"temperature_2m",i))+(val(get(h,"temperature_2m",i))?tempUnit().slice(1):"");
 const context=metric==="rain"?dec(get(h,"precipitation",i))+" mm prévus":metric==="wind"?"Rafales : "+wind(get(h,"wind_gusts_10m",i))+" "+windUnit():"Ressenti : "+temp(get(h,"apparent_temperature",i));
 $("chart-detail").innerHTML='<span><strong>'+esc(v)+'</strong> à '+hour(h.time[i])+'</span><span>'+esc(context)+'</span>';
 drawChart();
}
function drawChart(){
 if(!response||$("dashboard").hidden)return;
 const canvas=$("chart"),rect=canvas.getBoundingClientRect();if(!rect.width||!rect.height)return;
 const scale=Math.min(window.devicePixelRatio||1,2),W=rect.width,H=rect.height;
 if(canvas.width!==Math.round(W*scale)||canvas.height!==Math.round(H*scale)){canvas.width=Math.round(W*scale);canvas.height=Math.round(H*scale)}
 const c=canvas.getContext("2d");c.setTransform(scale,0,0,scale,0,0);c.clearRect(0,0,W,H);
 const style=getComputedStyle(document.documentElement),color=style.getPropertyValue("--"+metric).trim(),muted=style.getPropertyValue("--muted").trim(),grid=style.getPropertyValue("--grid").trim(),panel=style.getPropertyValue("--panel").trim();
 const rows=hourIndices(),h=data().hourly;
 const values=rows.map(i=>metric==="rain"?get(h,"precipitation_probability",i):metric==="wind"?wval(get(h,"wind_speed_10m",i)):tval(get(h,"temperature_2m",i)));
 const valid=values.filter(val);
 if(!valid.length){c.fillStyle=muted;c.font="13px sans-serif";c.fillText("Données horaires indisponibles",15,H/2);return}
 const left=34,right=W-12,top=10,bottom=H-24;
 let lo=metric==="rain"||metric==="wind"?0:Math.floor((Math.min(...valid)-1)/2)*2;
 let hi=metric==="rain"?100:metric==="wind"?Math.max(5,Math.ceil(Math.max(...valid)/5)*5):Math.ceil((Math.max(...valid)+1)/2)*2;
 if(hi<=lo)hi=lo+1;
 const step=(right-left)/Math.max(1,rows.length-1);
 const x=j=>left+j*step,y=v=>bottom-(v-lo)/(hi-lo)*(bottom-top);
 chartPositions=rows.map((_,j)=>x(j));
 c.font="11px system-ui, sans-serif";c.textAlign="right";c.textBaseline="middle";
 for(let j=0;j<=4;j++){
  const p=lo+(hi-lo)*j/4,yy=y(p);
  c.strokeStyle=grid;c.lineWidth=1;c.beginPath();c.moveTo(left,yy);c.lineTo(right,yy);c.stroke();
  c.fillStyle=muted;c.fillText(Math.round(p)+(metric==="rain"?"%":metric==="temp"?"°":""),left-5,yy);
 }
 c.textAlign="center";c.textBaseline="top";
 for(let j=0;j<rows.length;j+=Math.max(1,Math.ceil(rows.length/7))){
  c.fillStyle=muted;c.fillText(hour(h.time[rows[j]]).slice(0,2)+" h",x(j),bottom+7);
 }
 if(metric==="rain"){
  const width=Math.max(4,step*.68);
  values.forEach((v,j)=>{if(val(v)){c.fillStyle=color;c.globalAlpha=j===selectedHour?1:.64;c.fillRect(x(j)-width/2,y(v),width,Math.max(1,bottom-y(v)));c.globalAlpha=1}});
 }else{
  let groups=[],group=[];
  values.forEach((v,j)=>{if(val(v))group.push([x(j),y(v)]);else if(group.length){groups.push(group);group=[]}});
  if(group.length)groups.push(group);
  groups.forEach(points=>{
   let gradient=c.createLinearGradient(0,top,0,bottom);gradient.addColorStop(0,color+"42");gradient.addColorStop(1,color+"02");
   c.beginPath();c.moveTo(points[0][0],bottom);points.forEach(p=>c.lineTo(p[0],p[1]));c.lineTo(points[points.length-1][0],bottom);c.closePath();c.fillStyle=gradient;c.fill();
   c.beginPath();points.forEach((p,j)=>j?c.lineTo(...p):c.moveTo(...p));c.strokeStyle=color;c.lineWidth=3;c.lineJoin="round";c.lineCap="round";c.stroke();
  });
 }
 if(val(values[selectedHour])){
  const xx=x(selectedHour),yy=y(values[selectedHour]);
  c.strokeStyle=color;c.lineWidth=1.5;c.setLineDash([3,5]);c.beginPath();c.moveTo(xx,top);c.lineTo(xx,bottom);c.stroke();c.setLineDash([]);
  c.fillStyle=color;c.beginPath();c.arc(xx,yy,5,0,Math.PI*2);c.fill();c.strokeStyle=panel;c.lineWidth=2;c.stroke();
 }
 canvas.setAttribute("aria-label","Graphique "+(metric==="temp"?"des températures":metric==="rain"?"des probabilités de pluie":"des vitesses du vent")+" pour "+data().daily.time[dayIndex]+". Les valeurs détaillées sont accessibles par les boutons horaires.");
}
function openModal(id){
 closeModal();$(id).hidden=false;
 if(id==="location-modal"){$("search-input").value="";$("search-results").replaceChildren();$("search-status").textContent="";renderSaved();$("search-input").focus()}
 else{$("theme-select").value=settings.theme;$("temp-select").value=settings.temperature;$("wind-select").value=settings.wind;$("setting-default").textContent=settings.default.name;$("theme-select").focus()}
}
function closeModal(){
 $("location-modal").hidden=true;$("settings-modal").hidden=true;searchSerial++;
}
function placeRow(p,saved=false){
 const row=document.createElement("div");row.className="place-row";
 const b=document.createElement("button");b.className="choose-place";b.type="button";
 b.innerHTML='<span><strong>'+esc(p.name)+'</strong><small>'+esc(p.region||"")+'</small></span><span class="'+(same(p,settings.default)?"default-star":"place-arrow")+'">'+(same(p,settings.default)?"★":"›")+'</span>';
 b.addEventListener("click",()=>selectPlace(p));row.append(b);
 if(saved&&!same(p,settings.default)){
  const del=document.createElement("button");del.className="remove-place";del.textContent="×";del.title="Retirer "+p.name;del.setAttribute("aria-label",del.title);
  del.addEventListener("click",()=>{settings.places=settings.places.filter(q=>!same(q,p));saveSettings();renderSaved()});row.append(del);
 }return row;
}
function renderSaved(){
 const list=$("saved-places");list.replaceChildren();
 [settings.default,...settings.places.filter(p=>!same(p,settings.default))].forEach(p=>list.append(placeRow(p,true)));
}
async function doSearch(){
 const q=$("search-input").value.trim(),serial=++searchSerial;
 $("search-results").replaceChildren();
 if(q.length<2){$("search-status").textContent="Saisissez au moins deux caractères.";return}
 $("search-status").textContent="Recherche en cours…";
 try {
  const result=await api("search?q="+encodeURIComponent(q));
  if(serial!==searchSerial)return;
  result.places.forEach(p=>$("search-results").append(placeRow(p)));
  $("search-status").textContent=result.warning||(!result.places.length?"Aucun lieu trouvé. Essayez un autre nom ou un code postal.":result.places.length+" lieu"+(result.places.length>1?"x trouvés":" trouvé"));
 }catch(e){if(serial===searchSerial)$("search-status").textContent=e.message}
}
function setDefault(){settings.default=active;if(!settings.places.some(p=>same(p,active)))settings.places.unshift(active);header();saveSettings();toast("Lieu par défaut : "+active.name)}
function bind(){
 $("place-button").addEventListener("click",()=>openModal("location-modal"));
 $("settings-button").addEventListener("click",()=>openModal("settings-modal"));
 $("setting-location-button").addEventListener("click",()=>{openModal("location-modal");toast("Choisissez le lieu puis cliquez sur l’étoile pour le mémoriser par défaut.")});
 $("default-button").addEventListener("click",setDefault);
 $("refresh-button").addEventListener("click",()=>loadWeather(true,false));
 $("retry-button").addEventListener("click",()=>loadWeather(true,!response));
 document.querySelectorAll("[data-close]").forEach(b=>b.addEventListener("click",closeModal));
 document.querySelectorAll(".overlay").forEach(o=>o.addEventListener("pointerdown",e=>{if(e.target===o)closeModal()}));
 document.addEventListener("keydown",e=>{if(e.key==="Escape")closeModal()});
 $("search-form").addEventListener("submit",e=>{e.preventDefault();doSearch()});
 $("days-select").addEventListener("click",e=>{const b=e.target.closest("[data-days]");if(!b)return;settings.days=Number(b.dataset.days);if(dayIndex>=settings.days){dayIndex=0;selectedHour=initialHour();renderHours();renderDayDetails();renderEphemeris();renderVigilance()}renderDaily();saveSettings()});
 $("metric-select").addEventListener("click",e=>{const b=e.target.closest("[data-metric]");if(!b)return;metric=b.dataset.metric;$("metric-select").querySelectorAll("button").forEach(q=>{const select=q===b;q.classList.toggle("selected",select);q.setAttribute("aria-pressed",String(select))});selectHour(selectedHour)});
 $("chart").addEventListener("pointermove",e=>{
  if(!chartPositions.length||!response||e.pointerType==="touch")return;
  const x=e.clientX-$("chart").getBoundingClientRect().left;
  let index=chartPositions.reduce((best,p,i)=>Math.abs(p-x)<Math.abs(chartPositions[best]-x)?i:best,0);
  if(index!==selectedHour)selectHour(index,false);
 });
 $("chart").addEventListener("click",e=>{
  if(!chartPositions.length)return;const x=e.clientX-$("chart").getBoundingClientRect().left;
  const i=chartPositions.reduce((best,p,j)=>Math.abs(p-x)<Math.abs(chartPositions[best]-x)?j:best,0);selectHour(i,true)
 });
 $("theme-select").addEventListener("change",e=>{settings.theme=e.target.value;applyTheme();saveSettings()});
 $("temp-select").addEventListener("change",e=>{settings.temperature=e.target.value;saveSettings();render()});
 $("wind-select").addEventListener("change",e=>{settings.wind=e.target.value;saveSettings();render()});
 window.addEventListener("resize",()=>requestAnimationFrame(drawChart));
 setInterval(()=>{if(!document.hidden&&!$("refresh-button").disabled)loadWeather(false,false)},30*60*1000);
 setInterval(()=>{if(!document.hidden)renderVigilance(true)},5*60*1000);
}
async function init(){
 bind();applyTheme();
 try{settings=await api("settings");active=settings.default}
 catch(e){toast("Réglages indisponibles. Lieu initial : Caussens.")}
 header();applyTheme();loadWeather(false,true);
}
init();
