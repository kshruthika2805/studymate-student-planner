import { Capacitor } from "@capacitor/core";
import { LocalNotifications } from "@capacitor/local-notifications";
const API_BASE = (window.STUDYMATE_API_BASE || "http://192.168.18.195:5000").replace(/\/$/, "");
const $=id=>document.getElementById(id);let me=null,allItems=[],activeFilter="all";
async function api(url,options={}){const r=await fetch(API_BASE+url,{...options,credentials:"include",headers:{"Content-Type":"application/json",...(options.headers||{})}});let d={};try{d=await r.json()}catch{}if(!r.ok)throw Error(d.error||"Request failed");return d}
function msg(id,text,bad=false){$(id).textContent=text;$(id).className="small mt-2 "+(bad?"text-danger":"text-success")}
function authMode(register){$("loginForm").hidden=register;$("registerForm").hidden=!register;$("showLogin").className=register?"btn btn-outline-primary":"btn btn-primary";$("showRegister").className=register?"btn btn-primary":"btn btn-outline-primary";$("authMessage").textContent=""}
$("showLogin").onclick=()=>authMode(false);$("showRegister").onclick=()=>authMode(true);
$("loginForm").onsubmit=async e=>{e.preventDefault();try{await api("/api/login",{method:"POST",body:JSON.stringify({email:$("loginEmail").value,password:$("loginPassword").value})});await boot()}catch(x){msg("authMessage",x.message,true)}};
$("registerForm").onsubmit=async e=>{e.preventDefault();try{await api("/api/register",{method:"POST",body:JSON.stringify({name:$("regName").value,email:$("regEmail").value,password:$("regPassword").value})});await boot()}catch(x){msg("authMessage",x.message,true)}};
$("logout").onclick=async()=>{await api("/api/logout",{method:"POST"});me=null;$("app").hidden=true;$("auth").hidden=false;$("navUser").textContent=""};
$("itemForm").onsubmit=async e=>{e.preventDefault();try{await api("/api/items",{method:"POST",body:JSON.stringify({kind:$("kind").value,title:$("title").value,subject:$("subject").value,due_date:$("date").value,due_time:$("time").value,duration:$("duration").value,priority:$("priority").value,details:$("details").value})});e.target.reset();await loadItems();msg("message","Saved and synchronized.")}catch(x){msg("message",x.message,true)}};
$("refresh").onclick=()=>loadItems();
document.querySelectorAll("[data-filter]").forEach(b=>b.onclick=()=>{activeFilter=b.dataset.filter;document.querySelectorAll("[data-filter]").forEach(x=>x.classList.toggle("active",x===b));renderItems()});
async function loadItems(){try{allItems=(await api("/api/items")).items;renderItems();renderStats()}catch(e){msg("message",e.message,true)}}
function renderItems(){let rows=allItems.filter(x=>activeFilter==="all"||x.kind===activeFilter);$("items").innerHTML=rows.length?rows.map(x=>`<div class="planner-item ${x.completed?"completed":""}"><div class="d-flex justify-content-between gap-2"><strong>${safe(x.title)}</strong><span class="badge text-bg-light">${safe(x.kind)}</span></div><div class="meta">${safe(x.subject||"")} ${x.due_date?"• "+safe(x.due_date):""} ${x.due_time?"• "+safe(x.due_time):""} ${x.priority?"• "+safe(x.priority):""}</div>${x.details?`<p class="small mt-2 mb-2">${safe(x.details)}</p>`:""}<div class="d-flex gap-2 mt-2">${x.kind==="assignment"?`<button class="btn btn-sm btn-outline-success" data-complete="${x.id}">${x.completed?"Mark pending":"Complete"}</button>`:""}<button class="btn btn-sm btn-outline-danger" data-delete="${x.id}">Delete</button></div></div>`).join(""):"<p class='text-secondary mt-3'>No items yet. Add your first planner item.</p>"}
function safe(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
document.addEventListener("click",async e=>{let del=e.target.closest("[data-delete]");let done=e.target.closest("[data-complete]");try{if(del){await api("/api/items/"+del.dataset.delete,{method:"DELETE"});await loadItems()}if(done){let x=allItems.find(i=>i.id==done.dataset.complete);await api("/api/items/"+x.id,{method:"PATCH",body:JSON.stringify({completed:!x.completed})});await loadItems()}}catch(x){msg("message",x.message,true)}});
function renderStats(){let count=k=>allItems.filter(x=>x.kind===k).length;let completed=allItems.filter(x=>x.kind==="assignment"&&x.completed).length;let total=count("assignment");$("stats").innerHTML=[["Study sessions",count("study")],["Exams",count("exam")],["Assignments",total],["Assignments completed",completed+"/"+total]].map(([a,b])=>`<div class="col-6 col-xl-3"><div class="stat"><small>${a}</small><strong>${b}</strong></div></div>`).join("")}
async function boot(){try{let d=await api("/api/me");if(!d.user){$("auth").hidden=false;$("app").hidden=true;return}me=d.user;$("auth").hidden=true;$("app").hidden=false;$("navUser").textContent=me.name+" • "+me.role;$("hello").textContent="Hello, "+me.name+" 👋";if(me.role==="admin")await loadAdmin();await loadItems();}catch(e){$("auth").hidden=false;$("app").hidden=true;msg("authMessage",e.message,true)}}
async function loadAdmin(){try{let d=await api("/api/admin/overview");$("adminPanel").hidden=false;$("adminStats").textContent=`${d.total_students} registered students • ${d.total_items} planner items`;$("adminUsers").innerHTML=d.users.map(u=>`<tr><td>${safe(u.name)}</td><td>${safe(u.email)}</td><td>${u.item_count}</td><td>${new Date(u.created_at).toLocaleDateString()}</td></tr>`).join("")}catch(e){msg("message",e.message,true)}}
async function enableReminders(){
 // Capacitor Local Notifications plugin is used when included in the native build.
 const local=Capacitor.isNativePlatform()?LocalNotifications:null;
 if(local){try{let p=await local.requestPermissions();if(p.display!=="granted"){msg("message","Please allow notifications in Android settings.",true);return}
   const future=allItems.filter(x=>(x.kind==="study"||x.kind==="exam")&&x.due_date&&new Date(x.due_date+"T"+(x.due_time||"08:00")+":00")>new Date());
   for(const x of future){await local.schedule({notifications:[{id:x.id,title:x.kind==="exam"?"Exam reminder":"Study reminder",body:x.title+(x.subject?" • "+x.subject:""),schedule:{at:new Date(x.due_date+"T"+(x.due_time||"08:00")+":00")},smallIcon:"ic_stat_icon_config_sample"}]})}
   msg("message",`Scheduled ${future.length} native reminder(s) on this device.`);return;
 }catch(e){msg("message","Native notification setup failed: "+e.message,true);return}}
 if("Notification"in window){let p=await Notification.requestPermission();if(p==="granted"){msg("message","Browser notifications enabled. For Android native reminders, build with the Capacitor Local Notifications plugin.");}else msg("message","Notification permission not granted.",true)}
 else msg("message","Notifications are not supported here.",true)
}
$("enableNative").onclick=enableReminders;
boot();
