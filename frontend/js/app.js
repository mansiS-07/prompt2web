const $ = id => document.getElementById(id);
const code = {html:"", css:"", js:""};
let lang = "html", busy = false;

/* ---------- helpers ---------- */
function toast(msg, type="info"){
  const t=$("toast"); t.textContent=msg; t.className="toast "+type;
  clearTimeout(toast.t); toast.t=setTimeout(()=>t.classList.add("hidden"),4000);
}
function loading(on, text="Generating…"){
  busy=on; $("lt").textContent=text; $("loader").classList.toggle("hidden",!on);
  ["gen","ref","fix"].forEach(i=>$(i).disabled=on);
}
function saveEditor(){ code[lang]=$("ed").value; }

/* ---------- preview (sandboxed iframe) ---------- */
function render(){
  saveEditor();
  const js=(code.js||"").replace(/<\/script/gi,"<\\/script");
  $("frame").srcdoc='<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+code.css+'</style></head><body>'+code.html+'<script>try{'+js+'}catch(e){console.error(e)}<\/script></body></html>';
}
function setCode(c){
  code.html=c.html||""; code.css=c.css||""; code.js=c.js||"";
  $("ed").value=code[lang]; render();
  $("ws").classList.remove("hidden");
}

/* ---------- editor tabs ---------- */
document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{
  saveEditor(); lang=b.dataset.l; $("ed").value=code[lang];
  document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("on",x===b));
});
let deb; $("ed").addEventListener("input",()=>{clearTimeout(deb);deb=setTimeout(render,600)});
$("ed").addEventListener("keydown",e=>{
  if(e.key==="Tab"){e.preventDefault();const t=$("ed");t.setRangeText("  ",t.selectionStart,t.selectionEnd,"end")}
});
$("run").onclick=render;
document.querySelectorAll(".d").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".d").forEach(x=>x.classList.toggle("on",x===b));
  $("frame").style.width=b.dataset.w;
});

/* ---------- prompt box ---------- */
$("prompt").addEventListener("input",()=>$("cc").textContent=$("prompt").value.length);
document.querySelectorAll(".chip").forEach(c=>c.onclick=()=>{
  $("prompt").value=c.dataset.p; $("prompt").dispatchEvent(new Event("input")); $("prompt").focus();
});

/* ---------- Backend API ---------- */
// API_BASE comes from js/config.js
async function api(path, body){
  let res;
  try{
    res = await fetch(API_BASE + path, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(body)
    });
  }catch{
    throw new Error("Cannot reach the server. Is the backend running?");
  }
  let data;
  try{ data = await res.json(); }
  catch{ throw new Error("The server sent an invalid response."); }
  if(!res.ok || !data.success) throw new Error(data.error || "Request failed (" + res.status + ")");
  return data;
}

async function run(label, fn){
  if(busy) return;
  saveEditor(); loading(true, label);
  try{ await fn(); }
  catch(e){ toast(e.message || "Something went wrong.", "error"); }
  finally{ loading(false); }
}
function showNote(t){ const n=$("note"); n.textContent=t; n.classList.toggle("hidden",!t); }

/* ---------- generate / refine / fix ---------- */
$("gen").onclick=()=>{
  const prompt=$("prompt").value.trim();
  if(prompt.length<10) return toast("Please describe your website in at least 10 characters.","error");
  run("Generating your website… (the first request can take ~30s if the server was asleep)", async()=>{
    const d=await api("/generate",{prompt});
    setCode(d.code); showNote(d.message);
    $("ws").scrollIntoView({behavior:"smooth"}); toast("Website generated!","success");
  });
};
$("ref").onclick=()=>{
  const instruction=$("ri").value.trim();
  if(instruction.length<3) return toast("Type an instruction first.","error");
  run("Applying your changes…", async()=>{
    saveEditor();
    const d=await api("/refine",{code:{...code},instruction});
    setCode(d.code); showNote(d.message); $("ri").value=""; toast("Changes applied.","success");
  });
};
$("fix").onclick=()=>{
  const error_message=$("fi").value.trim();
  if(error_message.length<3) return toast("Paste an error or describe the bug.","error");
  run("Fixing the code…", async()=>{
    saveEditor();
    const d=await api("/fix",{code:{...code},error_message});
    setCode(d.code); showNote(d.explanation); $("fi").value=""; toast("Code corrected.","success");
  });
};

/* ---------- downloads ---------- */
const FILES={html:"index.html",css:"style.css",js:"script.js"};
function fullHtml(){
  return '<!DOCTYPE html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>My Website</title>\n  <link rel="stylesheet" href="style.css">\n</head>\n<body>\n'+code.html+'\n  <script src="script.js"><\/script>\n</body>\n</html>\n';
}
function download(filename, data, type){
  const blob = data instanceof Blob ? data : new Blob([data], {type});
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(()=>URL.revokeObjectURL(url), 1000);
}
$("dlFile").onclick=()=>{
  saveEditor();
  download(FILES[lang], lang==="html" ? fullHtml() : code[lang], "text/plain");
};
$("dlZip").onclick=async()=>{
  saveEditor();
  if(typeof JSZip==="undefined") return toast("ZIP library failed to load (check internet).","error");
  const z=new JSZip();
  z.file("index.html", fullHtml()); z.file("style.css", code.css); z.file("script.js", code.js);
  download("prompt2web-site.zip", await z.generateAsync({type:"blob"}));
};
