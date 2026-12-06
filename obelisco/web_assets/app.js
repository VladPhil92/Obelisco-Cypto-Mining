"use strict";

const $=id=>document.getElementById(id),token=document.querySelector('meta[name="obelisco-token"]').content;

const state={tasks:[],selected:null,report:null,busy:false};

const num=n=>typeof n==="number"&&Number.isFinite(n)?n.toLocaleString("es-CO",{maximumFractionDigits:3}):"—";

function el(tag,text,cls){const n=document.createElement(tag);
if(text!==undefined)n.textContent=text;
if(cls)n.className=cls;
return n}
async function api(path,body){const headers={"X-Obelisco-Token":token},options={headers,cache:"no-store",credentials:"same-origin"};
if(body!==undefined){options.method="POST";
headers["Content-Type"]="application/json";
options.body=JSON.stringify(body)}const response=await fetch(path,options),data=await response.json();
if(!response.ok)throw new Error(data.error||"Error local.");
return data}
function hardwareMetrics(r,target){
metric("CPU",r.cpu,target);
metric("Hilos lógicos",r.logical_cpus,target);
metric("RAM GiB",num(r.ram_gib),target);
const s=r.instrumentation;
metric("Potencia actual de pared","Sin medición",target);
if(!s){
metric("Instrumentación","Informe anterior",target);
return
}
metric("Observado UTC",s.observed_at_utc,target);
metric("Adaptadores de pantalla",s.display_adapters.map(d=>d.label+" ("+d.source+")").join(" · ")||"No disponible",target);
metric("Canales térmicos CPU",s.cpu_temperature_channels.length||"No disponible",target);
for(const c of s.cpu_temperature_channels)metric(c.driver+" / "+(c.label||c.channel),num(c.value_c)+" °C · "+c.source,target);
}
function choose(t){if(state.busy)return;
state.selected=t;
$("dashboard").hidden=true;
$("lab").hidden=false;
$("overview").setAttribute("aria-current","false");
$("title").textContent=t.label;
$("description").textContent=t.needs_input?"Analiza datos locales o un ejemplo sintético.":"Consulta información sin iniciar minería.";
$("inputs").hidden=!t.needs_input;
$("example").disabled=!t.example;
$("example").checked=t.example;
$("upload").checked=!t.example;
$("file").value="";
$("file").accept=t.id==="research"?".csv":".json";
$("file").disabled=!t.needs_input||$("example").checked;
$("run").disabled=false;
$("status").textContent="Listo.";
for(const node of $("modules").children)node.setAttribute("aria-current",node.dataset.task===t.id?"page":"false")}
function overview(){if(state.busy)return;
$("dashboard").hidden=false;
$("lab").hidden=true;
$("overview").setAttribute("aria-current","page");
for(const node of $("modules").children)node.setAttribute("aria-current","false");
}
function metric(label,value,target="metrics"){const card=el("div",undefined,"metric");
card.append(el("span",label),el("strong",String(value)));
$(target).append(card)}
function svg(tag,attrs,text){const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));
if(text!==undefined)n.textContent=text;
return n}
function bars(rows,label,target="chart"){const valid=rows.filter(r=>Number.isFinite(r.value)).slice(0,32);
if(!valid.length)return;
const max=Math.max(0,...valid.map(r=>r.value)),min=Math.min(0,...valid.map(r=>r.value)),span=max-min||1,pos=v=>120+(v-min)/span*360,height=valid.length*28+10;
const chart=svg("svg",{viewBox:"0 0 640 "+height,role:"img","aria-label":label});
chart.append(svg("line",{x1:pos(0),x2:pos(0),y1:0,y2:height,class:"axis"}));
valid.forEach((r,i)=>{const y=5+i*28;
chart.append(svg("text",{x:0,y:y+14,class:"chart-label"},r.label),svg("rect",{x:Math.min(pos(0),pos(r.value)),y,width:Math.abs(pos(r.value)-pos(0)),height:16,class:r.value<0?"negative":"bar"}),svg("text",{x:490,y:y+14,class:"chart-label"},num(r.value)))});
$(target).append(el("p",label),chart)}
function dashboardReport(report){
const r=report.result,source=report.source;
$("last-evidence").textContent=state.tasks.find(t=>t.id===report.task)?.label+" · "+source+" · "+report.app_version;
if(report.task==="hardware"){
$("hardware-caption").textContent="Último informe abierto en esta sesión · lecturas del SO, sin calibración independiente. No es monitorización en vivo.";
$("hardware-kpis").replaceChildren();
hardwareMetrics(r,"hardware-kpis");
}else if(report.task==="market"){
$("market-caption").textContent=source+" · "+r.source_label+" · "+r.as_of_utc+" UTC · no verificado";
$("market-kpis").replaceChildren();
metric(r.coin+"/"+r.currency,num(r.last_close),"market-kpis");
metric("Cambio diario",num(r.last_daily_change_pct)+" %","market-kpis");
metric("Caída máxima",num(r.max_drawdown_pct)+" %","market-kpis");
$("market-chart").replaceChildren();
const series=r.daily.slice(-60),low=Math.min(...series.map(p=>p.close)),high=Math.max(...series.map(p=>p.close));
const graph=svg("svg",{viewBox:"0 0 320 130",role:"img","aria-label":"Serie de cierres declarados"});
const y=v=>100-(v-low)/(high-low||1)*84;
for(const n of [16,58,100])graph.append(svg("line",{x1:10,x2:310,y1:n,y2:n,class:"axis"}));
graph.append(svg("polyline",{points:series.map((p,i)=>(10+300*i/(series.length-1))+","+y(p.close)).join(" "),fill:"none",stroke:"#D5A45E","stroke-width":2}));
graph.append(svg("text",{x:10,y:122,class:"chart-label"},series[0].date_utc),svg("text",{x:310,y:122,"text-anchor":"end",class:"chart-label"},series[series.length-1].date_utc));
$("market-chart").append(el("p","Cierres históricos · escala del intervalo · "+r.currency),graph);
}else if(report.task==="economics"){
$("economic-caption").textContent=source+" · "+r.days+" días · no es beneficio realizado";
$("economic-chart").replaceChildren();
bars(r.reports.map(p=>({label:p.coin,value:p.base.net_after_declared_costs_cop})),"Margen hipotético COP","economic-chart");
}else if(report.task==="rewards"){
$("rewards-caption").textContent=source+" · pagos históricos declarados, no saldo";
$("reward-kpis").replaceChildren();
metric("Reportados XMR",r.payment_totals_xmr_by_status.pool_reported,"reward-kpis");
metric("Observados XMR",r.payment_totals_xmr_by_status.wallet_observed_by_operator,"reward-kpis");
}}
function display(data){const report=data.report,r=report.result;
state.report=report;
dashboardReport(report);
$("metrics").replaceChildren();
$("chart").replaceChildren();
$("raw").open=false;
$("json").textContent="";
$("provenance").textContent="Origen: "+report.source+" · "+report.app_version+" · No autoriza minería.";
$("summary").textContent=data.summary;

switch(report.task){case "hardware":hardwareMetrics(r,"metrics");
break;
case "algorithms":metric("Algoritmos",r.algorithms.length);
break;
case "plan":metric("Bloques",r.blocks);
metric("Ensayos",r.trials.length);
break;
case "research":metric("Bloques",r.blocks);
metric("Perfil exploratorio",r.selected_threads??"Ninguno");
bars(r.profiles.map(p=>({label:p.threads+" hilos",value:p.median_hashes_per_joule})),"Eficiencia H/J");
break;
case "twin":metric("Escenarios por perfil",r.scenarios);
metric("Perfil modelado",r.modeled_best_efficiency_threads??"Ninguno");
bars(r.profiles.map(p=>({label:p.threads+" hilos",value:p.completed_efficiency_p05})),"H/J modelado · percentil 5");
break;
case "bayes":metric("Evaluaciones",r.bayesian.evaluations);
metric("Perfil sintético",r.bayesian.best?.threads??"Ninguno");
metric("Regret H/J",num(r.bayesian.simple_regret_hj));
break;
case "predictive":metric("RMSE °C",num(r.test_metrics.rmse_c));
metric("Cobertura",r.empirical_test_session_coverage===null?"—":num(r.empirical_test_session_coverage*100)+" %");
bars([{label:"Modelo RC",value:r.test_metrics.rmse_c},{label:"Persistencia",value:r.persistence_metrics.rmse_c}],"Error RMSE °C");
break;
case "unified":metric("Decisión sintética",r.decision);
metric("Perfil modelado",r.modeled_preference_threads??"Ninguno");
metric("Perfiles factibles",r.profiles.filter(p=>p.eligible).length);
bars(r.profiles.map(p=>({label:p.threads+" hilos",value:p.worst_declared_net_cop})),"Margen adverso hipotético COP");
break;
case "rewards":{const totals=r.payment_totals_xmr_by_status;
metric("Wallet · no verificada","Desconocida");
metric("Pagos reportados XMR",totals.pool_reported);
metric("Pagos observados XMR",totals.wallet_observed_by_operator);
metric("Pools con registros",r.latest_pending_by_pool.length);
if(r.schema===2)metric("Observaciones repetidas conciliadas",r.duplicate_payment_observations);
const panel=$("chart");
panel.append(el("p","Pendientes por pool · no sumar a pagos históricos"));
const list=el("ul");
for(const p of r.latest_pending_by_pool)list.append(el("li",p.pool_label+" · "+p.pending_xmr+" XMR · "+p.as_of_utc));
panel.append(list);
if(r.valuation){const v=r.valuation;
panel.append(el("p","Valoración declarada, no verificada · "+v.source_label+" · "+v.as_of_utc));
for(const [k,label] of [["pool_reported","Pagos reportados"],["wallet_observed_by_operator","Pagos observados"]])metric(label+" · valoración COP",v.historical_payments_marked_to_declared_price_cop[k]);
}break}case "evidence":metric("Pares comparables",r.comparable_pairs+" / "+r.planned_pairs);
metric("Bloqueos",r.blockers.length);
metric("Validación física","No verificada");
if(r.statistics){metric("Diferencia mediana H/J",num(r.statistics.median_gain_pct)+" %");
metric("p unilateral",num(r.statistics.one_sided_sign_p));
metric("IC nominal inferior",num(r.statistics.median_interval.lower)+" %");
metric("IC nominal superior",num(r.statistics.median_interval.upper)+" %");
bars(r.pairs.map(p=>({label:"Bloque "+p.block,value:p.gain_pct})),"Diferencias declaradas H/J · %");
}break;
case "market":metric("Par",r.coin+"/"+r.currency);
metric("Cierre declarado",num(r.last_close)+" "+r.currency);
metric("Fecha UTC",r.as_of_utc);
metric("Variación diaria",num(r.last_daily_change_pct)+" %");
metric("Volatilidad diaria",r.daily_log_volatility_pct===null?"—":num(r.daily_log_volatility_pct)+" %");
metric("Caída máxima",num(r.max_drawdown_pct)+" %");
if(r.network){metric("Altura declarada",num(r.network.height));metric("Red declarada H/s",num(r.network.hashrate_hs));}
bars(r.daily.slice(-20).map(p=>({label:p.date_utc,value:p.close})),"Últimos cierres declarados · "+r.currency);
break;
case "economics":metric("Alternativas",r.reports.length);
bars(r.reports.map(p=>({label:p.coin,value:p.base.net_after_declared_costs_cop})),"Margen base hipotético COP");
break}$("export").disabled=false}
async function refresh(){try{const data=await api("/api/history");
$("history").replaceChildren();
$("history-empty").hidden=data.reports.length>0;
$("report-count").textContent="Historial: "+data.reports.length+" informes recientes."
for(const r of data.reports){const tr=el("tr"),cell=el("td"),button=el("button","Abrir","secondary");
button.addEventListener("click",async()=>{if(state.busy)return;
try{const data=await api("/api/history/"+r.id);
const task=state.tasks.find(t=>t.id===data.report.task);
if(task)choose(task);
display(data);
$("status").textContent="Informe abierto."}catch(e){$("status").textContent=e.message}});
cell.append(button);
tr.append(el("td",r.created.slice(0,19).replace("T"," ")),el("td",state.tasks.find(t=>t.id===r.task)?.label||r.task),el("td",r.source),cell);
$("history").append(tr)}}catch(e){$("status").textContent=e.message}}
async function run(){if(state.busy||!state.selected)return;
state.busy=true;
$("run").disabled=true;
$("status").textContent="Analizando…";
try{const task=state.selected;
let mode="none",content=null;
if(task.needs_input){mode=$("example").checked?"example":"upload";
if(mode==="upload"){const file=$("file").files[0];
if(!file||file.size>2000000)throw new Error("Selecciona un archivo de máximo 2 MB.");
content=await file.text()}}display(await api("/api/run",{task:task.id,mode,content}));
$("status").textContent="Informe guardado localmente.";
await refresh()}catch(e){$("status").textContent=e.message}finally{state.busy=false;
$("run").disabled=false}}
$("overview").addEventListener("click",overview);
for(const button of document.querySelectorAll(".shortcut"))button.addEventListener("click",()=>{const task=state.tasks.find(t=>t.id===button.dataset.open);if(task)choose(task)});
$("run").addEventListener("click",run);
$("refresh").addEventListener("click",refresh);
for(const id of ["example","upload"])$(id).addEventListener("change",()=>{$("file").disabled=$("example").checked});

$("raw").addEventListener("toggle",()=>{if($("raw").open&&state.report)$("json").textContent=JSON.stringify(state.report,null,2)});

$("export").addEventListener("click",()=>{if(!state.report)return;
const url=URL.createObjectURL(new Blob([JSON.stringify(state.report,null,2)],{type:"application/json"}));
const a=el("a");
a.href=url;
a.download="obelisco-"+state.report.task+".json";
a.click();
setTimeout(()=>URL.revokeObjectURL(url),1000)});

(async()=>{try{const info=await api("/api/status");
state.tasks=info.tasks;
$("version").textContent="v"+info.version+" · LOCAL";
for(const t of state.tasks){const b=el("button",t.label);
b.dataset.task=t.id;
b.addEventListener("click",()=>choose(t));
$("modules").append(b)}$("connection-state").textContent="Conectado";
overview();
await refresh()}catch(e){$("connection-state").textContent="No disponible";$("last-evidence").textContent=e.message;$("status").textContent=e.message}})();
