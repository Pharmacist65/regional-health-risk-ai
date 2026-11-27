// National evidence is kept separate from the subnational BRFSS/QOF lens.
const byId = (id) => document.getElementById(id);
const state = {data: null, geography: null, group: "Europe", country: "DEU", indicator: "SH.STA.DIAB.ZS", year: null, active: false};
const ns = "http://www.w3.org/2000/svg";
const node = (tag, attrs = {}) => {const el = document.createElementNS(ns, tag); Object.entries(attrs).forEach(([k,v]) => el.setAttribute(k,v)); return el;};
const text = (tag, value, attrs = {}) => {const el = node(tag, attrs); el.textContent = value; return el;};
const entity = () => state.data.entities.find(e => e.code === state.country);
const members = () => state.group === "World" ? state.data.entities : state.data.entities.filter(e => state.data.groups[state.group].includes(e.code));
const format = (v) => v == null ? "Not available" : Number(v).toLocaleString("en-US", {maximumFractionDigits: state.indicator === "SP.POP.TOTL" ? 0 : 2});
const observation = (e) => e.metrics[state.indicator].history.find(p => p.year === state.year);
function options(id, items, value) {
  const select = byId(id); select.replaceChildren();
  items.forEach(([key,label]) => {const opt=document.createElement("option"); opt.value=key; opt.textContent=label; select.append(opt);});
  select.value=String(value);
}
function countries() {
  const list=members(); if(!list.some(e=>e.code===state.country)) state.country=list[0].code;
  options("international-country", list.map(e=>[e.code,e.name]),state.country);
}
function years(reset = false) {
  const available=[...new Set(members().flatMap(e=>e.metrics[state.indicator].history.map(p=>p.year)))].sort((a,b)=>b-a);
  if(reset || !available.includes(state.year)) state.year=entity().metrics[state.indicator].latest?.year ?? available[0] ?? null;
  options("international-year",available.length ? available.map(y=>[y,y]) : [["","No observations"]],state.year ?? "");
}
function chart() {
  const target=byId("international-chart"); target.replaceChildren();
  const metric=state.data.indicators[state.indicator], history=entity().metrics[state.indicator].history;
  byId("international-trend-title").textContent=`${entity().name} · ${metric.label}`;
  target.setAttribute("aria-label",`${metric.label} observed history for ${entity().name}. ${history.length} published observations.`);
  if(!history.length) {target.textContent="No published observations in this snapshot."; byId("international-trend-note").textContent="Missing values are not estimated."; return;}
  const w=700,h=280,left=70,right=18,top=18,bottom=40;
  const minY=Math.min(...history.map(p=>p.value)), maxY=Math.max(...history.map(p=>p.value));
  const pad=Math.max((maxY-minY)*0.15,maxY*0.02,0.1), low=Math.max(0,minY-pad), high=maxY+pad;
  const first=history[0].year,last=history.at(-1).year;
  const x=y=>left+(y-first)/Math.max(1,last-first)*(w-left-right), y=v=>top+(high-v)/Math.max(0.001,high-low)*(h-top-bottom);
  const svg=node("svg",{viewBox:`0 0 ${w} ${h}`,role:"img"});
  for(let i=0;i<=4;i++){const v=low+(high-low)*i/4;svg.append(node("line",{x1:left,x2:w-right,y1:y(v),y2:y(v),stroke:"#d7dfdc"}),text("text",format(v),{x:left-10,y:y(v)+5,"text-anchor":"end",fill:"#65706d","font-size":13}));}
  // Sparse editions and missing years are points, not fabricated continuous trends.
  for(let i=1;i<history.length;i++){const a=history[i-1],b=history[i];if(b.year-a.year===1 && state.indicator!=="SH.STA.DIAB.ZS")svg.append(node("line",{x1:x(a.year),y1:y(a.value),x2:x(b.year),y2:y(b.value),stroke:"#087965","stroke-width":2}));}
  history.forEach(p=>{const dot=node("circle",{cx:x(p.year),cy:y(p.value),r:p.year===state.year?6:3.5,fill:p.year===state.year?"#f06d5c":"#087965"});dot.append(text("title",`${p.year}: ${format(p.value)} ${metric.unit}`));svg.append(dot);});
  [...new Set([first,Math.round((first+last)/2),last])].forEach(year=>svg.append(text("text",year,{x:x(year),y:h-12,"text-anchor":"middle",fill:"#65706d","font-size":14})));
  target.append(svg);
  byId("international-trend-note").textContent=`${history.length} published observations, ${first}–${last}. Unit: ${metric.unit}. Gaps remain gaps. ${state.indicator==="SH.STA.DIAB.ZS"?"IDF editions are separate estimates; no annual trend or forecast is inferred.":"Lines connect adjacent annual observations only; no forecasts are added."}`;
}
function table() {
  const search=byId("international-search").value.trim().toLowerCase(), body=byId("international-table"); body.replaceChildren();
  const list=members().filter(e=>e.name.toLowerCase().includes(search)).map(e=>({e,p:observation(e)}));
  list.sort((a,b)=>(a.p?0:1)-(b.p?0:1) || (b.p?.value??0)-(a.p?.value??0) || a.e.name.localeCompare(b.e.name));
  list.forEach(({e,p})=>{const tr=document.createElement("tr");if(e.code===state.country)tr.className="is-selected";
    const th=document.createElement("th");th.scope="row";const b=document.createElement("button");b.type="button";b.textContent=e.name;b.addEventListener("click",()=>{state.country=e.code;byId("international-country").value=e.code;render();});th.append(b);tr.append(th);
    [format(p?.value),p?String(state.year):"Missing",String(e.metrics[state.indicator].latest?.year??"No data")].forEach(v=>{const td=document.createElement("td");td.textContent=v;tr.append(td);});body.append(tr);
  });
  if(!list.length){const row=document.createElement("tr"),cell=document.createElement("td");cell.colSpan=4;cell.textContent="No countries match your search.";row.append(cell);body.append(row);}
}
function render() {
  const e=entity(),metric=state.data.indicators[state.indicator],p=observation(e),latest=e.metrics[state.indicator].latest;
  const present=members().filter(observation).length, age=p?Number(state.data.meta.retrieved_at.slice(0,4))-p.year:null;
  byId("international-value").textContent=format(p?.value);byId("international-unit").textContent=metric.unit;
  byId("international-period").textContent=state.year??"No data";
  byId("international-age").textContent=p?(age>3?`${age} years old · reporting lag`:`${age} years before retrieval`):"No observation for this country and year";
  byId("international-coverage").textContent=`${present} / ${members().length}`;
  byId("international-missing").textContent=`${members().length-present} countries missing in ${state.year??"this year"}`;
  byId("international-latest").textContent=latest?.year??"No data";
  byId("international-definition").textContent=metric.definition;
  byId("international-publisher").textContent=metric.source_name;
  byId("international-release").textContent=metric.api_last_updated??"Not supplied";
  byId("international-quality").textContent=latest?`${latest.year}: ${format(latest.value)} ${metric.unit}${Number(state.data.meta.retrieved_at.slice(0,4))-latest.year>3?". More than 3 years old; use with care.":"."}`:"No observations. Not filled or estimated.";
  byId("international-boundary").textContent=state.data.meta.comparability;
  byId("international-methodology").textContent=metric.source_note;
  byId("international-source").href=metric.source_url;
  chart();table();
  if (state.active) {
    options("area-select", members().map(e=>[e.code,e.name]), state.country);
    options("metric-select", Object.entries(state.data.indicators).map(([id,m])=>[id,m.label]),state.indicator);
    options("atlas-year-select", [...byId("international-year").options].map(o=>[o.value,o.textContent]), state.year ?? "");
    window.dispatchEvent(new CustomEvent("atlas-global-render", {detail: {
      group:state.group,entity:e,entities:members(),indicator:state.indicator,metric,year:state.year,
    }}));
  }
}
function exportCSV() {
  const quote=v=>`"${String(v??"").replaceAll('"','""')}"`;
  const rows=[["country_code","country_name","group","indicator_code","year","value","unit","source_url","retrieved_at"]];
  members().forEach(e=>Object.entries(e.metrics).forEach(([id,m])=>m.history.forEach(p=>rows.push([e.code,e.name,e.group,id,p.year,p.value,state.data.indicators[id].unit,state.data.indicators[id].source_url,state.data.meta.retrieved_at]))));
  const url=URL.createObjectURL(new Blob(["\uFEFF"+rows.map(row=>row.map(quote).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"}));
  const a=document.createElement("a");a.href=url;a.download=`health-${state.group.toLowerCase().replaceAll(" ","-")}-${state.data.meta.retrieved_at}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function init() {
  try{
    const responses=await Promise.all([fetch("assets/international_data.json"),fetch("assets/globe_geography.json")]);
    if(responses.some(r=>!r.ok))throw new Error("International data request failed");
    [state.data,state.geography]=await Promise.all(responses.map(r=>r.json()));
    options("international-group",["World",...Object.keys(state.data.groups)].map(g=>[g,g]),state.group);countries();
    options("international-indicator",Object.entries(state.data.indicators).map(([id,m])=>[id,`${m.category} · ${m.label}`]),state.indicator);years(true);
    byId("international-snapshot").textContent=`${state.data.meta.country_count} countries · ${Object.keys(state.data.indicators).length} indicators · ${state.data.meta.observation_count.toLocaleString()} observations · retrieved ${state.data.meta.retrieved_at}`;
    byId("international-group").addEventListener("change",ev=>{state.group=ev.target.value;countries();years(true);render();});
    byId("international-country").addEventListener("change",ev=>{state.country=ev.target.value;years(true);render();});
    byId("international-indicator").addEventListener("change",ev=>{state.indicator=ev.target.value;years(true);render();});
    byId("international-year").addEventListener("change",ev=>{state.year=Number(ev.target.value);render();});
    byId("international-search").addEventListener("input",table);byId("international-export").addEventListener("click",exportCSV);

    if(state.active) activate(state.group); else render();
  }catch(error){byId("international-snapshot").textContent="International data could not be loaded. Serve the site over HTTP and reload.";console.error(error);}
}
function activate(group, code = null) {
  state.active=true; state.group=group;
  if(!state.data)return;
  if(code)state.country=code;
  byId("international-group").value=group;
  countries();years(true);render();
}
window.addEventListener("atlas-global-scope",ev=>activate(ev.detail));
window.addEventListener("atlas-global-deactivate",()=>{state.active=false;});
window.addEventListener("atlas-global-country",ev=>{if(!state.data)return;state.country=ev.detail;byId("international-country").value=state.country;years(true);render();});
window.addEventListener("atlas-global-indicator",ev=>{if(!state.data)return;state.indicator=ev.detail;byId("international-indicator").value=state.indicator;years(true);render();});
window.addEventListener("atlas-global-year",ev=>{if(!state.data)return;state.year=ev.detail;byId("international-year").value=state.year;render();});
window.addEventListener("atlas-ready",()=>{if(state.active&&state.data)render();});
window.addEventListener("atlas-country-select",ev=>{
  if(!state.data)return;
  const e=state.data.entities.find(e=>e.code===ev.detail);
  if(e)activate(state.group==="World"&&state.active?"World":e.group,e.code);
});
init();
