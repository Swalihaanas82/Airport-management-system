const $ = (s) => document.querySelector(s);
const toast = (message, error=false) => {
  const el=$("#toast"); el.textContent=message; el.className=error?"show error":"show";
  clearTimeout(window.toastTimer); window.toastTimer=setTimeout(()=>el.className="",2800);
};
async function api(url, options={}) {
  const res=await fetch(url,{headers:{"Content-Type":"application/json"},...options});
  const data=await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(data.error || "Something went wrong.");
  return data;
}
const esc = (v) => String(v ?? "—").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = (v) => v ? v.replace("T"," ").slice(0,16) : "—";
const statusClass = s => String(s||"").toLowerCase().replaceAll(" ","-");

async function loadFlights(){
  try{
    const q=encodeURIComponent($("#flightSearch").value.trim());
    const rows=await api("/api/flights?q="+q);
    $("#flightRows").innerHTML=rows.length?rows.map(f=>`<tr>
      <td class="flight-code">${esc(f.flight_number)}</td><td>${esc(f.airline)}</td>
      <td>${esc(f.source)}</td><td>${esc(f.destination)}</td>
      <td>${esc(fmt(f.departure_time))}</td><td>${esc(fmt(f.arrival_time))}</td>
      <td><span class="status ${statusClass(f.status)}">${esc(f.status)}</span></td></tr>`).join("")
      :'<tr><td colspan="7" class="empty">No flights found.</td></tr>';
    if(!$("#dashboard").classList.contains("hidden")) renderAdminFlights(rows);
  }catch(e){$("#flightRows").innerHTML=`<tr><td colspan="7" class="empty">${esc(e.message)} Check database setup.</td></tr>`;}
}
function renderAdminFlights(rows){
  $("#adminFlightRows").innerHTML=rows.length?rows.map(f=>`<tr><td>${f.flight_id}</td><td><b>${esc(f.flight_number)}</b><br>${esc(f.airline)}</td>
  <td>${esc(f.source)} → ${esc(f.destination)}</td><td>${esc(fmt(f.departure_time))}</td><td><span class="status ${statusClass(f.status)}">${esc(f.status)}</span></td>
  <td><button class="action-btn" data-edit-flight="${f.flight_id}">Edit</button><button class="action-btn delete" data-delete-flight="${f.flight_id}">Delete</button></td></tr>`).join("")
  :'<tr><td colspan="6" class="empty">No flight records yet.</td></tr>';
  window.flightCache=rows;
}
async function loadPassengers(){
  const rows=await api("/api/passengers");
  $("#passengerRows").innerHTML=rows.length?rows.map(p=>`<tr><td>${p.passenger_id}</td><td><b>${esc(p.name)}</b><br>${esc(p.email)}</td>
  <td>${esc(p.flight_number)} <small>(#${p.flight_id})</small></td><td>${esc(p.seat_number)}</td><td><span class="status ${statusClass(p.status)}">${esc(p.status)}</span></td>
  <td><button class="action-btn" data-edit-passenger="${p.passenger_id}">Edit</button><button class="action-btn delete" data-delete-passenger="${p.passenger_id}">Delete</button></td></tr>`).join("")
  :'<tr><td colspan="6" class="empty">No passenger records yet.</td></tr>';
  window.passengerCache=rows;
}
async function loadFlightOptions(){
  const rows=await api("/api/flights");
  $("#passengerFlight").innerHTML='<option value="">Select flight</option>'+rows.map(f=>`<option value="${f.flight_id}">${esc(f.flight_number)} — ${esc(f.source)} to ${esc(f.destination)}</option>`).join("");
  renderAdminFlights(rows);
}
function dateInput(v){return v?v.replace(" ","T").slice(0,16):""}
function resetFlight(){const f=$("#flightForm");f.reset();f.elements.id.value="";$("#flightFormTitle").textContent="Add a flight";}
function resetPassenger(){const f=$("#passengerForm");f.reset();f.elements.id.value="";$("#passengerFormTitle").textContent="Add a passenger";}
async function showDashboard(){
  $("#loginPanel").classList.add("hidden");$("#dashboard").classList.remove("hidden");
  await loadFlightOptions();await loadPassengers();
}
$("#flightSearch").addEventListener("input",loadFlights);
$("#refreshFlights").addEventListener("click",loadFlights);
$("#loginForm").addEventListener("submit",async e=>{
  e.preventDefault();const d=Object.fromEntries(new FormData(e.target));
  try{await api("/api/login",{method:"POST",body:JSON.stringify(d)});e.target.reset();await showDashboard();toast("Welcome, administrator.");}
  catch(err){toast(err.message,true);}
});
$("#logoutBtn").addEventListener("click",async()=>{await api("/api/logout",{method:"POST"});$("#dashboard").classList.add("hidden");$("#loginPanel").classList.remove("hidden");toast("You have logged out.");});
document.querySelectorAll(".tab").forEach(b=>b.addEventListener("click",()=>{
  document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===b));
  document.querySelectorAll(".tab-panel").forEach(x=>x.classList.toggle("hidden",x.id!==b.dataset.tab));
}));
$("#flightForm").addEventListener("submit",async e=>{
  e.preventDefault();const f=e.target,d=Object.fromEntries(new FormData(f));const id=d.id;delete d.id;
  for(const k of ["departure_time","arrival_time"])d[k]=d[k].replace("T"," ")+":00";
  try{await api(id?`/api/flights/${id}`:"/api/flights",{method:id?"PUT":"POST",body:JSON.stringify(d)});toast(id?"Flight updated.":"Flight added.");resetFlight();await loadFlights();await loadFlightOptions();}
  catch(err){toast(err.message,true);}
});
$("#passengerForm").addEventListener("submit",async e=>{
  e.preventDefault();const f=e.target,d=Object.fromEntries(new FormData(f));const id=d.id;delete d.id;
  try{await api(id?`/api/passengers/${id}`:"/api/passengers",{method:id?"PUT":"POST",body:JSON.stringify(d)});toast(id?"Passenger updated.":"Passenger added.");resetPassenger();await loadPassengers();}
  catch(err){toast(err.message,true);}
});
$("#cancelFlightEdit").addEventListener("click",resetFlight);$("#cancelPassengerEdit").addEventListener("click",resetPassenger);
document.addEventListener("click",async e=>{
  const t=e.target;
  try{
    if(t.dataset.editFlight){const f=window.flightCache.find(x=>x.flight_id==t.dataset.editFlight);const form=$("#flightForm");form.elements.id.value=f.flight_id;for(const k of ["flight_number","airline","source","destination"])form.elements[k].value=f[k]||"";form.elements.departure_time.value=dateInput(f.departure_time);form.elements.arrival_time.value=dateInput(f.arrival_time);$("#flightFormTitle").textContent="Edit flight";form.scrollIntoView({behavior:"smooth",block:"center"});}
    if(t.dataset.deleteFlight && confirm("Delete this flight and its linked passenger records?")){await api(`/api/flights/${t.dataset.deleteFlight}`,{method:"DELETE"});toast("Flight deleted.");await loadFlights();await loadFlightOptions();await loadPassengers();}
    if(t.dataset.editPassenger){const p=window.passengerCache.find(x=>x.passenger_id==t.dataset.editPassenger);const form=$("#passengerForm");form.elements.id.value=p.passenger_id;for(const k of ["flight_id","name","email","phone","seat_number"])form.elements[k].value=p[k]||"";$("#passengerFormTitle").textContent="Edit passenger";form.scrollIntoView({behavior:"smooth",block:"center"});}
    if(t.dataset.deletePassenger && confirm("Delete this passenger record?")){await api(`/api/passengers/${t.dataset.deletePassenger}`,{method:"DELETE"});toast("Passenger deleted.");await loadPassengers();}
  }catch(err){toast(err.message,true);}
});
(async()=>{await loadFlights();try{const s=await api("/api/session");if(s.admin)await showDashboard();}catch(e){}})();
