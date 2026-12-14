const el=id=>document.getElementById(id);
let currentMode="AUTO", chart=null, isSimulation=false;
function notice(message,error=false){el("notice").textContent=message;el("notice").classList.toggle("error",error)}
function setControls(data){
  currentMode=data.mode||currentMode;
  el("autoButton").classList.toggle("active",currentMode==="AUTO");
  el("manualButton").classList.toggle("active",currentMode==="MANUAL");
  const enabled=!!data.connected&&currentMode==="MANUAL";
  el("pumpOnButton").disabled=!enabled;el("pumpOffButton").disabled=!enabled;
}
function updateChart(history){
  if(typeof Chart==="undefined")return;
  const points=Array.isArray(history)?history.slice(-60):[];
  const labels=points.map(p=>p.time),values=points.map(p=>p.moisture);
  if(!chart){chart=new Chart(el("moistureChart"),{type:"line",data:{labels,datasets:[{label:"Soil moisture",data:values,borderColor:"#75d69a",backgroundColor:"rgba(117,214,154,.12)",fill:true,tension:.35,pointRadius:2,borderWidth:2}]},options:{responsive:true,maintainAspectRatio:false,animation:false,plugins:{legend:{display:false}},scales:{x:{ticks:{color:"#9bb3a4",maxTicksLimit:6},grid:{display:false}},y:{min:0,max:100,ticks:{color:"#9bb3a4",callback:v=>v+"%"},grid:{color:"rgba(180,220,192,.10)"}}}}})}
  else{chart.data.labels=labels;chart.data.datasets[0].data=values;chart.update("none")}
}
function updateDashboard(data){
  const connected=!!data.connected;isSimulation=!!data.simulation;
  el("connection").classList.toggle("online",connected);
  el("connectionText").textContent=isSimulation?"Simulation active":connected?"Arduino connected":"Arduino disconnected";
  el("simulationBanner").hidden=!isSimulation;
  const moisture=data.moisture===null?NaN:Number(data.moisture);
  el("moistureValue").textContent=Number.isFinite(moisture)?moisture:"--";
  el("moistureBar").style.width=Number.isFinite(moisture)?Math.max(0,Math.min(100,moisture))+"%":"0%";
  el("moistureNote").textContent=!Number.isFinite(moisture)?"Waiting for sensor data":moisture<Number(data.threshold??40)?"Soil is dry — watering may be needed":"Moisture level is sufficient";
  el("temperatureValue").textContent=data.temperature==null?"--":Number(data.temperature).toFixed(1);
  el("pumpValue").textContent=data.pump||"OFF";
  el("pumpValue").style.color=data.pump==="ON"?"#75d69a":"#eef8f0";
  el("pumpNote").textContent=isSimulation?"Simulated pump state — no hardware connected":"Physical relay state";
  el("thresholdValue").textContent=(data.threshold??40)+"%";
  setControls(data);updateChart(data.history);
  el("lastUpdated").textContent="Last update: "+(data.updated||"—");
  if(isSimulation)notice("Demo is running. Controls change simulated pump behaviour only.");
  else if(!connected)notice(data.error?"Connection issue: "+data.error:"Connect Arduino and check the serial port.",true);
  else notice("Hardware connected. System is operating in "+currentMode+" mode.");
}
async function getData(){
  try{const r=await fetch("/api/data",{cache:"no-store"});if(!r.ok)throw new Error("Could not retrieve system data.");updateDashboard(await r.json())}
  catch(e){notice(e.message||"Dashboard connection error.",true)}
}
async function postJson(url,payload){
  const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
  const data=await r.json();if(!r.ok)throw new Error(data.error||"Command failed.");return data;
}
el("autoButton").addEventListener("click",async()=>{try{await postJson("/api/mode",{mode:"AUTO"});await getData()}catch(e){notice(e.message,true)}});
el("manualButton").addEventListener("click",async()=>{try{await postJson("/api/mode",{mode:"MANUAL"});await getData()}catch(e){notice(e.message,true)}});
el("pumpOnButton").addEventListener("click",async()=>{try{await postJson("/api/pump",{action:"ON"});await getData()}catch(e){notice(e.message,true)}});
el("pumpOffButton").addEventListener("click",async()=>{try{await postJson("/api/pump",{action:"OFF"});await getData()}catch(e){notice(e.message,true)}});
getData();window.setInterval(getData,2000);