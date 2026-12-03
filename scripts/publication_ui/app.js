"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="booksmith-session"]').content;
let library=[], selected=null, detail=null, draftBase="", sourceBase="", sourceText="", busy=false;
let loadedSource=null, loadedFile=null;
const text=(id,value)=>{$(id).textContent=value;};
function record(parent,title,description){
  const el=document.createElement("div");el.className="record";
  const h=document.createElement("strong");h.textContent=title;el.append(h);
  const p=document.createElement("p");p.className="muted";p.textContent=description;el.append(p);
  parent.append(el);return el;
}
function button(parent,label,fn,disabled=false){
  const b=document.createElement("button");b.type="button";b.className="secondary";b.textContent=label;b.disabled=disabled;
  b.addEventListener("click",()=>act(fn));parent.append(b);return b;
}
function query(params){return new URLSearchParams(params).toString();}
async function api(path,data){
  const headers={"X-Booksmith-Session":token};
  const options={headers,cache:"no-store"};
  if(data!==undefined){headers["Content-Type"]="application/json";options.method="POST";options.body=JSON.stringify(data);}
  const res=await fetch(path,options);
  if(!res.ok){const error=await res.json().catch(()=>({error:"Local request failed"}));throw Error(error.error||"Local request failed");}
  return res;
}
async function json(path,data){return (await api(path,data)).json();}
function draftDirty(){return detail&&$("draft-text").value!==detail.text;}
function sourceDirty(){return loadedSource!==null&&$("source-text").value!==sourceText;}
function confirmDiscard(){return !(draftDirty()||sourceDirty())||window.confirm("Discard unsaved changes? Saved revisions remain available.");}
function libraryOpen(open){
  document.body.classList.toggle("library-closed",!open);
  $("library-toggle").setAttribute("aria-expanded",String(open));
  $("library-toggle").textContent=open?"Hide library":"Library";
}
function renderLibrary(){
  const p=$("library-list");p.replaceChildren();
  const q=$("search").value.trim().toLowerCase();
  const matches=library.filter(b=>b.title.toLowerCase().includes(q));
  if(!matches.length){record(p,"No publications found","Create a local draft or open an existing project when starting the workspace.");return;}
  for(const b of matches){
    const el=button(p,b.title,async()=>{
      if(!confirmDiscard())return;
      await openProject(b.id);
      libraryOpen(false);
      $("studio").focus({preventScroll:true});
      $("studio").scrollIntoView({block:"start"});
    });
    el.className="book-button";el.setAttribute("aria-current",String(b.id===selected));
  }
}
async function refreshLibrary(){library=await json("/api/library");renderLibrary();}
function option(select,value,label){const el=document.createElement("option");el.value=value;el.textContent=label;select.append(el);}
function controls(){
  $("save-draft").disabled=busy||!draftDirty();
  $("save-source").disabled=busy||!sourceDirty();
  $("compile").disabled=busy||!detail?.compileEnabled||!!detail?.active||!loadedSource||sourceDirty();
  $("source-select").disabled=busy;
  $("file-select").disabled=busy;
  $("draft-text").readOnly=busy;
  $("source-text").readOnly=busy;
  $("title").disabled=busy;
  $("snapshot").disabled=busy||!!detail?.active;
  $("save-research").disabled=busy||!detail;
  $("propose").disabled=busy||!detail?.modelEnabled||!!detail?.active;
  $("use-draft").disabled=busy||!detail;
  $("draft-state").textContent=draftDirty()?"Unsaved changes":"Saved local draft";
}
function view(name){
  for(const b of document.querySelectorAll("[data-view]")){
    const active=b.dataset.view===name;b.setAttribute("aria-pressed",String(active));$(b.dataset.view).hidden=!active;
  }
}
async function openProject(id,preferred){
  const next=await json("/api/project?"+query({project:id}));
  if(selected!==id){for(const field of ["research-title","research-locator","research-notes","model-prompt","model-context"])$(field).value="";}
  const changed=selected!==id;
  selected=id;detail=next;draftBase=next.sha256;
  $("welcome").hidden=true;$("publication").hidden=false;
  text("book-title",next.project.title);text("book-id",next.project.id);
  $("draft-text").value=next.text;
  renderHistory();renderProofs();renderResearch();renderLibrary();
  const sel=$("source-select");sel.replaceChildren();
  const sources=next.sources.filter(x=>!x.error);
  const linked=new Set(next.proofs.filter(p=>!p.error).map(p=>p.sourceDigest));
  for(const s of sources)option(sel,s.digest,(linked.has(s.digest)?"Proof-associated source":"Draft source")+" · "+s.digest.slice(0,12));
  const chosen=preferred||sources.find(s=>linked.has(s.digest))?.digest;
  if(chosen&&sources.some(s=>s.digest===chosen))sel.value=chosen;
  text("publication-summary",sources.length+" source revision"+(sources.length===1?"":"s")+" · "+next.proofs.filter(p=>!p.error).length+" verified proof"+(next.proofs.filter(p=>!p.error).length===1?"":"s"));
  text("draft-explanation",sources.length?"These optional Markdown notes are separate from the imported LaTeX manuscript. Open Manuscript to edit the actual book.":"Your editable Markdown draft. Save revisions to preserve your writing.");
  const draftTab=document.querySelector('[data-view="draft"]');
  draftTab.textContent=sources.length?"Notes":"Draft";
  if(changed){view(sources.length?"latex":"draft");libraryOpen(false);}

  loadedSource=null;loadedFile=null;sourceText="";sourceBase="";
  await loadFiles();
  controls();
}
function renderHistory(){
  const root=$("history");root.replaceChildren();
  if(!detail.history.revisions.length)record(root,"No saved snapshots yet","Save your first revision to begin recoverable history.");
  for(const r of detail.history.revisions){
    const el=record(root,r.current?"Current revision":"Saved content snapshot",r.sha256+" · "+r.bytes+" bytes");
    if(!r.current)button(el,"Restore this revision",async()=>{
      if(draftDirty()||sourceDirty()){text("status","Save or discard pending changes before restoring.");return;}
      if(!window.confirm("Restore this exact saved draft? The current saved version is preserved."))return;
      await json("/api/restore",{project:selected,revision:r.sha256,expected:draftBase});
      await openProject(selected,loadedSource);text("status","Revision restored.");
    });
  }
}
async function loadFiles(){
  const digest=$("source-select").value;
  const s=detail?.sources.find(x=>x.digest===digest&&!x.error);
  const sel=$("file-select");sel.replaceChildren();
  const files=s?.files||[];
  const ordered=[...files].sort((a,b)=>{
    const rank=x=>x.path.startsWith("chapters/")?0:x.path==="main.tex"?1:x.path.endsWith(".tex")?2:3;
    return rank(a)-rank(b)||a.path.localeCompare(b.path);
  });
  for(const f of ordered)option(sel,f.path,f.path.replace(/^chapters\//,"").replace(/\.tex$/,"").replaceAll("-"," "));
  text("source-digest",digest||"No source snapshot");
  await loadSource();
}
async function loadSource(){
  const digest=$("source-select").value,file=$("file-select").value;
  loadedSource=null;loadedFile=null;sourceText="";sourceBase="";
  $("source-text").value="";
  if(!digest||!file){
    $("source-text").disabled=true;text("source-state","No canonical LaTeX snapshot in this publication. Import a trusted source through the local project tools.");controls();return;
  }
  const r=await json("/api/source?"+query({project:selected,digest,file}));
  loadedSource=digest;loadedFile=file;sourceBase=r.sha256;sourceText=r.text;
  $("source-text").disabled=false;$("source-text").value=r.text;
  text("source-state","Source integrity checked · "+file);controls();
}
function renderProofs(){
  const root=$("proof-list");root.replaceChildren();
  if(!detail.proofs.length)record(root,"No verified proofs yet","Select a canonical source and compile a draft.");
  for(const proof of detail.proofs){
    const counts=proof.validatorCounts;
    const desc=proof.error?"Inspect local proof records.":"SHA-256 "+proof.sha256.slice(0,12)+"…"+(proof.pages?" · "+proof.pages+" pages":"")+(counts?" · Machine checks: "+counts.passedChecks+" passed, "+counts.failedChecks+" failed":"");
    const el=record(root,proof.label,desc);
    if(!proof.error){
      const provenance=document.createElement("details");const summary=document.createElement("summary");summary.textContent="Artifact provenance";provenance.append(summary);record(provenance,"PDF SHA-256",proof.sha256);record(provenance,"Source SHA-256",proof.sourceDigest||"Not associated");el.append(provenance);
      if(proof.kind==="canonical"&&detail.accessibleEnabled)button(el,"Build accessible edition",async()=>{
        if(!window.confirm("Run the full local PDF/UA-2 and mathematical validation pipeline?"))return;
        await json("/api/compile-accessible",{project:selected,digest:proof.sourceDigest,proof:proof.key});
        await refreshProofs();text("status","Accessible compilation queued.");
      },!!detail.active);
      if(proof.reviewRequired)record(el,"Human review required","Machine validation does not establish semantic or human accessibility acceptance.");
      if(proof.editorialReview?.sparsePages?.length)record(el,"Editorial review required",proof.editorialReview.sparsePages.map(p=>"Page "+p.page+" ("+p.bodyWords+" body words)").join(", "));
      button(el,"Open PDF",async()=>{
        // Reserve a user-initiated tab before awaiting the protected local PDF.
        const tab=window.open("about:blank","_blank");
        try{
          const res=await api("/api/pdf?"+query({project:selected,kind:proof.kind,key:proof.key}));
          const url=URL.createObjectURL(await res.blob());
          if(tab){tab.opener=null;tab.location.replace(url);}
          else{const a=document.createElement("a");a.href=url;a.download="booksmith-proof.pdf";a.click();}
          setTimeout(()=>URL.revokeObjectURL(url),120000);
        }catch(e){tab?.close();throw e;}
      });
    }
  }
  const jobs=$("jobs");jobs.replaceChildren();
  if(!detail.jobs.length)record(jobs,"No compilation jobs","Jobs are recorded locally and survive application restarts.");
  for(const j of detail.jobs){
    const el=record(jobs,(j.mode?j.mode+" · ":"")+j.status.replaceAll("_"," "),j.sourceDigest+" · "+new Date(j.created*1000).toLocaleString()+(j.result?.error?" · "+j.result.error:"")+(j.message?" · "+j.message:""));
    if(j.id===detail.active&&["QUEUED","RUNNING"].includes(j.status))button(el,"Cancel supervised build",async()=>{
      if(!window.confirm("Request cancellation? Partial build evidence will be retained."))return;
      await json("/api/cancel-job",{project:selected,job:j.id});await refreshProofs();
    });
    if(j.status==="INTERRUPTED_INSPECTION_REQUIRED")button(el,"Acknowledge stopped job",async()=>{
      if(!window.confirm("Confirm you inspected the prior build and all its processes have stopped. This does not approve a proof."))return;
      await json("/api/acknowledge-job",{project:selected,job:j.id,confirmed:true});await refreshProofs();
    },!!detail.active);
  }
  if(detail.storage){const mb=n=>(n/1048576).toFixed(1)+" MiB";text("storage",mb(detail.storage.projectBytes)+" project files · "+mb(detail.storage.freeBytes)+" free");const rows=$("storage-folders");rows.replaceChildren();for(const [name,bytes] of Object.entries(detail.storage.folders).sort((a,b)=>b[1]-a[1]))if(bytes)record(rows,name,mb(bytes));}
}
function renderResearch(){
  const root=$("research-list");root.replaceChildren();
  for(const s of detail?.research?.sources||[])record(root,s.title,"UNVERIFIED · "+s.locator+"\n"+s.notes);
  if(!root.childElementCount)record(root,"No source notes","Add a citation or locator and your own research notes.");
  const list=$("proposal-list");list.replaceChildren();
  for(const p of detail?.research?.proposals||[])record(list,"Pending editorial proposal · "+p.model,p.instruction+"\n\n"+p.proposal);
  if(!list.childElementCount)record(list,"No proposals","Generated proposals will remain separate from the draft.");
  text("model-state",detail?.modelEnabled?"Local model configured at 127.0.0.1:8080; live inference requires a working server.":"Local model not configured.");
}
async function refreshResearch(){
  const next=await json("/api/project?"+query({project:selected}));
  detail.research=next.research;detail.modelEnabled=next.modelEnabled;detail.active=next.active;
  renderResearch();controls();
}
async function refreshProofs(){
  if(!selected)return;
  const next=await json("/api/project?"+query({project:selected}));
  detail.proofs=next.proofs;detail.jobs=next.jobs;detail.active=next.active;detail.compileEnabled=next.compileEnabled;detail.accessibleEnabled=next.accessibleEnabled;detail.storage=next.storage;detail.modelEnabled=next.modelEnabled;
  renderProofs();controls();
}
async function act(fn){
  if(busy)return;
  busy=true;controls();text("error","");
  try{await fn();}catch(e){text("error",String(e.message||e));}
  finally{busy=false;controls();}
}
$("library-toggle").addEventListener("click",()=>{libraryOpen(document.body.classList.contains("library-closed"));});
$("search").addEventListener("input",renderLibrary);
$("create-form").addEventListener("submit",e=>{e.preventDefault();act(async()=>{
  if(!confirmDiscard())return;
  const r=await json("/api/create",{title:$("title").value});
  $("title").value="";await refreshLibrary();await openProject(r.id);view("draft");text("status","Private draft created.");
});});
for(const b of document.querySelectorAll("[data-view]"))b.addEventListener("click",()=>view(b.dataset.view));
$("draft-text").addEventListener("input",controls);
$("source-text").addEventListener("input",controls);
$("save-draft").addEventListener("click",()=>act(async()=>{
  const value=$("draft-text").value;
  const r=await json("/api/save",{project:selected,text:value,expected:draftBase});
  draftBase=r.currentSha256;
  // Refresh history without overwriting unsaved LaTeX changes.
  const next=await json("/api/project?"+query({project:selected}));
  if(next.sha256!==r.currentSha256)throw Error("Draft changed after save; reopen before editing again.");
  detail.text=next.text;detail.sha256=next.sha256;draftBase=next.sha256;detail.history=next.history;
  renderHistory();text("status","Draft revision saved.");
}));
$("source-select").addEventListener("change",()=>act(async()=>{
  if(sourceDirty()&&!window.confirm("Discard unsaved source edits?")){$("source-select").value=loadedSource;return;}
  await loadFiles();
}));
$("file-select").addEventListener("change",()=>act(async()=>{
  if(sourceDirty()&&!window.confirm("Discard unsaved source edits?")){$("file-select").value=loadedFile;return;}
  await loadSource();
}));
$("save-source").addEventListener("click",()=>act(async()=>{
  if(draftDirty()){text("status","Save the Markdown draft before creating a source revision.");return;}
  const r=await json("/api/edit-source",{project:selected,digest:loadedSource,file:loadedFile,text:$("source-text").value,expected:sourceBase});
  const file=loadedFile;
  await openProject(selected,r.sourceDigest);
  if([...$("file-select").options].some(o=>o.value===file)){$("file-select").value=file;await loadSource();}
  text("status","Derivative source created. The original edition is preserved.");
}));
$("compile").addEventListener("click",()=>act(async()=>{
  if(sourceDirty())throw Error("Save a derivative revision before compiling.");
  if(!window.confirm("Compile the selected saved LaTeX snapshot? This runs two local builds and uses device storage."))return;
  await json("/api/compile",{project:selected,digest:loadedSource});view("proofs");await refreshProofs();text("status","Local compilation queued.");
}));
$("snapshot").addEventListener("click",()=>act(async()=>{
  if(draftDirty()||sourceDirty())throw Error("Save pending edits before exporting.");
  const r=await json("/api/snapshot",{project:selected});
  text("snapshot-result",r.path+" · "+r.files+" files · SHA-256 "+r.sha256);
  text("status","Local snapshot exported. Keep an independent copy for backup.");
}));
$("save-research").addEventListener("click",()=>act(async()=>{
  await json("/api/research-note",{project:selected,title:$("research-title").value,locator:$("research-locator").value,notes:$("research-notes").value});
  for(const field of ["research-title","research-locator","research-notes"])$(field).value="";
  await refreshResearch();text("status","Private unverified source note saved.");
}));
$("use-draft").addEventListener("click",()=>{
  const fields=[$("source-text"),$("draft-text")];
  const field=fields.find(f=>f.selectionEnd>f.selectionStart);
  const selection=field?field.value.slice(field.selectionStart,field.selectionEnd):"";
  if(!selection){text("status","Select text in Manuscript or Notes first.");return;}
  if(selection.length>24000){text("error","Select at most 24,000 characters.");return;}
  $("model-context").value=selection;text("status","Selected draft text copied to explicit context.");
});
$("propose").addEventListener("click",()=>act(async()=>{
  if(!window.confirm("Send the displayed instruction and context to the configured local model?"))return;
  await json("/api/propose",{project:selected,prompt:$("model-prompt").value,context:$("model-context").value});
  await refreshResearch();text("status","Local proposal saved for human review.");
}));
$("refresh").addEventListener("click",()=>act(refreshProofs));
setInterval(()=>{if(detail?.active&&!busy)act(refreshProofs);},4000);
window.addEventListener("beforeunload",event=>{if(draftDirty()||sourceDirty()){event.preventDefault();event.returnValue="";}});
act(async()=>{await refreshLibrary();if(library.length===1)await openProject(library[0].id);});
