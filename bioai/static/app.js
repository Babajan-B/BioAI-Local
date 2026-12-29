const $=id=>document.getElementById(id);
const profile=()=>$("profile").value;
const savedModel=()=>{try{return localStorage.getItem("bioai-active-model")||""}catch{return ""}};
function codeLanguageFor(text){
 // Route explicit requests to create scripts, not general questions about code.
 const q=text.trim();
 if(!/\b(?:write|generate|create|draft|produce|implement|develop|give me|provide|build)\b/i.test(q))return null;
 if(!/\b(?:script|code|program|function|commands)\b/i.test(q))return null;
 if(/\b(?:bash|shell script|sh script)\b/i.test(q))return "bash";
 if(/\b(?:R script|R code|R program|R function|in R|R programming)\b/i.test(q))return "r";
 if(/\b(?:python|biopython|py script)\b/i.test(q))return "python";
 // For unspecified language, route only explicit script/program requests, not prose about code.
 return /\b(?:script|program)\b/i.test(q)?"python":null;
}
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
let articles=[],plotURL="",codeText="",codeExt=".py",analysisData=null;
async function api(path,body,method="POST"){
 const options={method,headers:{"X-BioAI-Local":"1"}};
 if(body instanceof FormData)options.body=body;
 else if(body!==undefined){options.headers["Content-Type"]="application/json";options.body=JSON.stringify(body)}
 const res=await fetch("/api/"+path,options);
 if(!res.ok){let e;try{e=await res.json()}catch{}throw new Error(typeof e?.detail==="string"?e.detail:JSON.stringify(e?.detail||res.statusText))}
 return res.headers.get("content-type")?.includes("image/")?res.blob():res.json();
}
function show(id,...nodes){const d=$(id);d.hidden=false;d.replaceChildren(...nodes);return d}
function run(id,fn,out){$(id).onclick=async()=>{const b=$(id);b.disabled=true;try{await fn()}catch(e){show(out,el("div","Error: "+e.message,"error"))}finally{b.disabled=false}}}
function pending(id,msg){const p=el("div",undefined,"pending");p.append(el("span",undefined,"spinner"),el("span",msg));show(id,p)}
function download(blob,name){const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
function inline(parent,text){
 // Render a small Markdown subset with text nodes, never HTML or executable links.
 const parts=text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g);
 for(const p of parts){if(p.startsWith("**")&&p.endsWith("**"))parent.append(el("strong",p.slice(2,-2)));else if(p.startsWith("`")&&p.endsWith("`"))parent.append(el("code",p.slice(1,-1)));else parent.append(document.createTextNode(p))}
}
function table(headers,rows){
 const w=el("div",undefined,"table-wrap"),t=el("table"),head=el("thead"),tr=el("tr");
 for(const h of headers)tr.append(el("th",String(h)));head.append(tr);t.append(head);
 const body=el("tbody");for(const r of rows){const row=el("tr");for(const v of r)row.append(el("td",v==null?"—":String(v)));body.append(row)}t.append(body);w.append(t);return w
}
function markdown(text){
 const root=el("div",undefined,"answer-body"),lines=String(text||"").replace(/\r\n/g,"\n").split("\n");
 let i=0;while(i<lines.length){let line=lines[i];if(!line.trim()){i++;continue}
 if(line.trim().startsWith("```")){const code=[];i++;while(i<lines.length&&!lines[i].trim().startsWith("```"))code.push(lines[i++]);if(i<lines.length)i++;const pre=el("pre");pre.append(el("code",code.join("\n")));root.append(pre);continue}
 const heading=line.match(/^#{1,6}\s+(.+)/);if(heading){const h=el("h3");inline(h,heading[1]);root.append(h);i++;continue}
 if(line.includes("|")&&i+1<lines.length&&/^\s*\|?\s*:?-{3,}/.test(lines[i+1])){const split=l=>l.trim().replace(/^\||\|$/g,"").split("|").map(x=>x.trim());const headers=split(line),rows=[];i+=2;while(i<lines.length&&lines[i].includes("|")&&lines[i].trim())rows.push(split(lines[i++]));root.append(table(headers,rows));continue}
 const matched=line.match(/^\s*(?:([-*+])|(\d+\.))\s+(.+)/);if(matched){const list=el(matched[2]?"ol":"ul");while(i<lines.length){const m=lines[i].match(/^\s*(?:([-*+])|(\d+\.))\s+(.+)/);if(!m||Boolean(m[2])!==Boolean(matched[2]))break;const li=el("li");inline(li,m[3]);list.append(li);i++}root.append(list);continue}
 const p=el("p");inline(p,line);root.append(p);i++;
 }return root
}
const engineName=e=>e==="magnitude"?"Magnitude":"Ollama";
const modelLabel=m=>m.label+" · "+engineName(m.engine);
function metrics(v){const grid=el("div",undefined,"metrics");for(const [label,value] of [["Engine",v.engine?engineName(v.engine):null],["Model",v.model],["Response time",v.latency_s==null?null:v.latency_s+" s"],["Output tokens",v.tokens],["Generation speed (engine)",v.tokens_per_s==null?null:v.tokens_per_s+" tok/s"],["End-to-end tokens/s",v.wall_tokens_per_s==null?null:v.wall_tokens_per_s+" tok/s"]]){const card=el("div",undefined,"metric");card.append(el("small",label),el("strong",value??"—"));grid.append(card)}return grid}
function computed(c){const box=el("div",undefined,"computed");box.append(el("h3","Independent sequence calculation"),el("div",c.gc_percent+"% GC","gc-value"),el("p",((c.counts.G+c.counts.C)+" GC bases / "+c.length+" total bases × 100")));const grid=el("div",undefined,"base-grid");for(const b of ["A","C","G","T"]){const item=el("div",undefined,"base"),p=el("progress");p.max=c.length;p.value=c.counts[b];p.setAttribute("aria-label",b+" base count");item.append(el("strong",String(c.counts[b])),el("span",b),p);grid.append(item)}box.append(grid,el("p","Calculated directly from the input sequence, not inferred by the AI."));return box}
function sources(hits){const d=el("div");d.append(el("h3","Retrieved evidence"));if(!hits.length)d.append(el("p","No matching evidence in the local library."));for(const [i,h] of hits.entries()){const detail=el("details"),s=el("summary","[S"+(i+1)+"] "+h.source+" · p."+h.page+" · chunk "+h.chunk);detail.append(s,el("p",h.text));d.append(detail)}return d}
function renderAnswer(id,v){
 const heading=el("div",undefined,"answer-heading"),copy=el("button","Copy answer");copy.onclick=async()=>{try{await navigator.clipboard.writeText(v.answer||"");copy.textContent="Copied"}catch{download(new Blob([v.answer||""]),"bioai-answer.md")}};
 heading.append(el("h3","AI response"),copy);const d=show(id,heading);if(v.model)d.append(metrics(v));
 if(v.truncated)d.append(el("div","Output limit reached. A complete answer was not confirmed. For scripts, use Code Studio.","notice"));
 if(v.computed_check){d.append(computed(v.computed_check));if(v.computed_agreement==="mismatch")d.append(el("div","The model’s reported percentage differs from the independently calculated value.","error"));}
 d.append(markdown(v.answer));if(v.sources)d.append(sources(v.sources));
 if(v.digest){const det=el("details");det.append(el("summary","Reproducibility details"),el("pre","Model digest: "+v.digest+"\nOutput limit: "+(v.output_limit??"—")));d.append(det)}
}
let comparisonData=null;
function updateCompareButton(){
 $("compareBtn").disabled=[...$("compareChoices").querySelectorAll("input:checked")].length<2;
}
function renderModels(r){
 const select=$("profile"), previous=select.value||savedModel(), checked=new Set([...$("compareChoices").querySelectorAll("input:checked")].map(x=>x.value));
 const installed=r.catalog.filter(m=>m.installed);
 select.replaceChildren();
 for(const m of installed){const o=el("option",modelLabel(m));o.value=m.id;select.append(o)}
 if(!installed.length){const o=el("option","No approved local model installed");o.value="";select.append(o)}
 select.disabled=!installed.length;
 select.value=installed.some(m=>m.id===previous)?previous:(installed.find(m=>m.id==="lite")?.id||installed[0]?.id||"");
 for(const id of ["askBtn","codeBtn","rag"]){$(id).disabled=!installed.length}
 $("homeRuntime").textContent=Object.entries(r.engines).filter(([,v])=>v==="reachable").map(([k])=>engineName(k)).join(" + ")||"Unavailable";
 $("homeInstalled").textContent=String(installed.length);
 $("homeWeights").textContent=(installed.reduce((a,m)=>a+(m.actual_bytes||0),0)/1e9).toFixed(1)+" GB (Ollama)";
 $("homeActive").textContent=select.selectedOptions[0]?.textContent||"None selected";
 const homeModels=$("homeModelList");homeModels.replaceChildren();
 for(const m of installed){
  const chip=el("button",undefined,"home-model-chip");
  chip.append(el("span","●","dot"),el("strong",modelLabel(m)),el("small",m.actual_bytes?(m.actual_bytes/1e9).toFixed(1)+" GB":"Local catalog"));
  chip.onclick=()=>{select.value=m.id;select.dispatchEvent(new Event("change"));document.querySelector('nav button[data-tab="assistant"]').click()};
  homeModels.append(chip)
 }
 if(!installed.length)homeModels.append(el("p","No supported local models detected."));

 $("status").textContent=installed.length?"● "+installed.length+" local model / engine choices":"No local models available · Non-LLM tools remain available";
 $("engineStatus").replaceChildren(...Object.entries(r.engines).map(([key,value])=>el("div",engineName(key)+": "+value,value==="reachable"?"pill":"model-muted")));
 $("magnitudeHint").textContent=r.engines.magnitude==="disabled"?"Optional Magnitude backend is disabled. Start with --with-magnitude after installing Magnitude.":"Magnitude models are managed in the separate Magnitude app. Unload large Magnitude models before running Ollama if memory is limited. No cloud fallback.";
 const summary=$("modelSummary");summary.replaceChildren();
 for(const [label,value] of [["Installed choices",installed.length],["Ollama candidates",r.catalog.filter(m=>m.engine==="ollama").length],["Runtime pending",r.pending_models.length],["Ollama weights", (installed.reduce((a,m)=>a+(m.actual_bytes||0),0)/1e9).toFixed(1)+" GB"]]){const card=el("div",undefined,"metric");card.append(el("small",label),el("strong",String(value)));summary.append(card)}
 const setup=r.model_setup;const hw=setup?.hardware;
 const hardwareGrid=$("hardwareMetrics");hardwareGrid.replaceChildren();
 if(hw){
  for(const [label,value] of [["System",hw.os+" "+hw.architecture],["Memory",hw.ram_gib==null?"Unavailable":hw.ram_gib+" GiB"],["Free storage",hw.free_disk_gb+" GB"],["Starter download",setup.estimated_download_gb+" GB"]]){
   const c=el("div",undefined,"metric");c.append(el("small",label),el("strong",value));hardwareGrid.append(c);
  }
  $("hardwareHint").textContent=hw.acceleration_hint+". A 5 GB storage reserve is kept; memory figures are estimates, not performance guarantees.";
  const selected=setup.models.filter(m=>m.selected);
  $("recommendedModels").replaceChildren(el("strong",selected.length?"Recommended to install":"No additional starter models recommended"),el("p",selected.length?selected.map(m=>m.label+" (~"+m.download_gb+" GB)").join(" · "):"The starter set is installed, memory could not be detected, or capacity is insufficient."));
  const prefix=hw.os==="Windows"?".\\.venv\\Scripts\\bioai.exe":".venv/bin/bioai";
  async function copySetup(command){try{await navigator.clipboard.writeText(command);$("setupFeedback").textContent="Command copied. Stop the workstation before running."}catch{$("setupFeedback").textContent=command}}
  $("copySetup").onclick=()=>copySetup(prefix+" setup-models");
  $("copyExpanded").onclick=()=>copySetup(prefix+" setup-models --all-compatible");
 }
 const cards=$("modelCards");cards.replaceChildren();
 for(const m of [...installed,...r.catalog.filter(x=>!x.installed)]){
  const card=el("div",undefined,"model-card"),top=el("div",undefined,"model-top"),badge=el("span",m.installed?"Installed":"Not installed",m.installed?"pill":"model-muted");
  top.append(el("h3",modelLabel(m)),badge);card.append(top,el("p",m.role),el("code",m.model),el("p",(m.actual_bytes?(m.actual_bytes/1e9).toFixed(1)+" GB local weights":m.weights_gb?"~"+m.weights_gb+" GB download estimate":"Download size varies")+(m.context?" · "+m.context+" token context":" · context managed by Magnitude")));
  const recommendation=setup?.models.find(x=>x.id===m.id);
  if(recommendation)card.append(el("span",recommendation.reason,recommendation.selected?"pill":"model-muted"),el("small","Suggested memory: "+m.ram_gb+" GiB or more"));
  const button=el("button",m.installed?"Use model":"Copy setup command");
  if(!m.installed && recommendation && (!recommendation.compatible || hw.free_disk_gb < (recommendation.required_disk_gb||0)+5))button.disabled=true;
  button.onclick=async()=>{if(m.installed){select.value=m.id;select.dispatchEvent(new Event("change"));button.textContent="Selected"}else{const command=(hw?.os==="Windows"?".\\.venv\\Scripts\\bioai.exe":".venv/bin/bioai")+" setup-models --model "+m.id;try{await navigator.clipboard.writeText(command);button.textContent="Command copied"}catch{show("compareOut",el("pre",command))}}};
  card.append(button);if(!m.installed)card.append(el("small","Review upstream terms and compatibility. Stop the workstation before running setup."));
  cards.append(card);
 }
 const choices=$("compareChoices");choices.replaceChildren();
 for(const m of installed){const label=el("label",undefined,"compare-choice"),input=el("input");input.type="checkbox";input.value=m.id;input.checked=checked.size?checked.has(m.id):["lite","pro"].includes(m.id);input.onchange=updateCompareButton;label.append(input,document.createTextNode(modelLabel(m)));choices.append(label)}
 updateCompareButton();
 const pending=$("pendingModels");pending.replaceChildren();
 for(const m of r.pending_models){const card=el("div",undefined,"model-card"),link=el("a","Upstream documentation");link.href=m.source;link.target="_blank";link.rel="noopener noreferrer";card.append(el("h3",m.label),el("span","Integration pending","model-muted"),el("p",m.role),link);pending.append(card)}
}
async function refresh(){try{const r=await api("status",undefined,"GET");if(r.version!=="0.4.0.dev0")throw Error("Restart BioAI-Local: an older backend is running.");renderModels(r)}catch(e){$("status").textContent=e.message;$("homeRuntime").textContent="Unavailable";$("homeModelList").replaceChildren(el("p","Unable to check local models. Open Model Manager to retry."));$("profile").disabled=true;for(const id of ["askBtn","codeBtn","rag","compareBtn"])$(id).disabled=true}}
$("refreshModels").onclick=refresh;
$("profile").onchange=()=>{try{localStorage.setItem("bioai-active-model",profile())}catch{}$("homeActive").textContent=$("profile").selectedOptions[0].textContent;$("status").textContent="● Active local model · "+$("profile").selectedOptions[0].textContent};
$("compareBtn").onclick=async()=>{
 const selected=[...$("compareChoices").querySelectorAll("input:checked")].map(x=>x.value),question=$("comparePrompt").value.trim();
 if(selected.length<2||!question)return;
 $("compareBtn").disabled=true;$("compareExport").disabled=true;comparisonData={prompt:question,results:[]};
 const out=show("compareOut",el("h3","Sequential model comparison"));
 try{
 for(const id of selected){
  const label=$("profile").querySelector('option[value="'+id+'"]')?.textContent||id;
  const card=el("div",undefined,"comparison-result");const waiting=el("p","Running "+label+" locally…");card.append(el("h3",label),waiting);out.append(card);
  try{const v=await api("chat",{profile:id,prompt:question});comparisonData.results.push(v);waiting.remove();card.append(metrics(v));if(v.truncated)card.append(el("p","Output truncated.","notice"));if(v.computed_check){card.append(computed(v.computed_check));if(v.computed_agreement==="mismatch")card.append(el("div","AI percentage disagrees with the independent calculation.","error"));}card.append(markdown(v.answer))}
  catch(e){comparisonData.results.push({profile:id,error:e.message});waiting.textContent=e.message;waiting.className="error"}
 }
 const rows=comparisonData.results.map(v=>[v.engine?engineName(v.engine):"—",v.model||v.profile,v.latency_s,v.tokens,v.wall_tokens_per_s,v.error?"Failed":v.truncated?"Truncated":"Completed",v.computed_agreement||"—"]);out.prepend(table(["Engine","Model","Seconds","Tokens","End-to-end tok/s","Status","GC check"],rows));
 $("compareExport").disabled=false;
 }finally{updateCompareButton()}
};
$("compareExport").onclick=()=>{if(comparisonData)download(new Blob([JSON.stringify(comparisonData,null,2)],{type:"application/json"}),"bioai-model-comparison.json")};
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{document.querySelectorAll("nav button").forEach(x=>x.classList.toggle("active",x===b));document.querySelectorAll(".panel").forEach(x=>x.hidden=x.id!==b.dataset.tab);$("heading").textContent=b.textContent.trim().replace(/^\S+\s+/,"");if(b.dataset.tab==="library")refreshDocs()});
document.querySelectorAll("[data-open]").forEach(button=>button.onclick=()=>{document.querySelector('nav button[data-tab="'+button.dataset.open+'"]').click()});
const prompt=id=>({prompt:$(id).value,profile:profile()});
$("exampleBtn").onclick=()=>$("ask").value="Calculate the GC content of the DNA sequence ATGCGCGTAA. Show the calculation.";
run("askBtn",async()=>{
 const lang=codeLanguageFor($("ask").value);
 if(lang){
   if($("codeBtn").disabled)throw Error("Code Studio is busy. Please wait for its current request.");
   $("codePrompt").value=$("ask").value;
   $("codeLanguage").value=lang;
   document.querySelector('nav button[data-tab="coding"]').click();
   show("askOut",el("p","Your script request was sent to Code Studio using the selected model.","notice"));
   $("codeBtn").click();
   return;
 }
 pending("askOut","Generating a local response…");
 renderAnswer("askOut",await api("chat",prompt("ask")));
},"askOut");
run("codeBtn",async()=>{
 codeText="";$("downloadCode").disabled=true;pending("codeOut","Generating and validating a local script…");
 const v=await api("code",{...prompt("codePrompt"),language:$("codeLanguage").value});
 if(!v.code||v.truncated)throw Error("No complete script received. If you updated the app, restart the Terminal server and refresh the browser.");
 codeText=v.code;codeExt=v.extension;
 const heading=el("div",undefined,"answer-heading"),copy=el("button","Copy script");copy.onclick=async()=>{try{await navigator.clipboard.writeText(codeText);copy.textContent="Copied"}catch{download(new Blob([codeText]),"bioai-script"+codeExt)}};
 heading.append(el("h3","Generated "+v.language+" script"),copy);
 const d=show("codeOut",heading,metrics(v),el("p",v.syntax+" · "+v.attempts+" generation attempt(s) · Not executed; review before use.","pill"));
 for(const warning of v.review_warnings||[])d.append(el("div",warning,"notice"));
 const pre=el("pre",undefined,"script-code");pre.append(el("code",v.code));d.append(pre);
 if(v.notes){d.append(el("h3","Usage and assumptions"),markdown(v.notes))}
 $("downloadCode").disabled=false
},"codeOut");
$("downloadCode").onclick=()=>download(new Blob([codeText],{type:"text/plain"}),"bioai-script"+codeExt);
run("referenceCode",async()=>{const r=await fetch("/static/reference-vcf.py");if(!r.ok)throw Error("Reference script unavailable.");codeText=await r.text();codeExt=".py";const pre=el("pre",undefined,"script-code");pre.append(el("code",codeText));show("codeOut",el("h3","Curated VCF PASS reference script"),el("p","This is a bundled reference script, not an AI-generated answer. One row per ALT allele, with record-level QUAL."),pre,el("p","Install cyvcf2 in your analysis environment. Run: python bioai-script.py input.vcf output.csv"));$("downloadCode").disabled=false},"codeOut");
run("searchBtn",async()=>{articles=[];$("saveArticles").disabled=true;pending("articles","Searching PubMed…");articles=await api("search",{query:$("query").value,limit:10,public_query:$("public").checked});$("articles").replaceChildren();for(const a of articles){let div=el("div",undefined,"entry"),link=el("a",a.title);link.href="https://pubmed.ncbi.nlm.nih.gov/"+encodeURIComponent(a.pmid)+"/";link.target="_blank";link.rel="noopener noreferrer";div.append(link,el("p",a.journal+" | "+a.year+" | PMID "+a.pmid+"\n"+a.abstract));$("articles").append(div)}$("saveArticles").disabled=!articles.length;if(!articles.length)$("articles").textContent="No results."},"articles");
run("saveArticles",async()=>{for(const a of articles){let form=new FormData();form.append("file",new Blob([a.title+"\nPMID "+a.pmid+"\n"+a.abstract],{type:"text/plain"}),"PMID-"+a.pmid+".txt");await api("docs",form)}$("articles").prepend(el("p","Saved abstracts locally."))},"articles");
async function refreshDocs(){try{let docs=await api("docs",undefined,"GET");$("docs").replaceChildren();for(const d of docs){const div=el("div",undefined,"entry"),b=el("button","Delete");b.onclick=async()=>{if(confirm("Delete this source from the local library?")){await api("docs/"+d.id,undefined,"DELETE");refreshDocs()}};div.append(document.createTextNode(d.name+" "),b);$("docs").append(div)}}catch(e){show("docs",el("p",e.message))}}
run("upload",async()=>{const file=$("doc").files[0];if(!file)throw Error("Choose a document.");const f=new FormData();f.append("file",file);await api("docs",f);await refreshDocs()},"docs");
run("retrieve",async()=>{pending("ragOut","Finding local evidence…");const v=await api("retrieve",prompt("ragQuery"));show("ragOut",sources(v.sources))},"ragOut");
run("rag",async()=>{pending("ragOut","Generating grounded answer…");renderAnswer("ragOut",await api("rag",prompt("ragQuery")))},"ragOut");
$("seqFile").onchange=async()=>{const f=$("seqFile").files[0];if(f&&f.size<=2000000)$("seq").value=await f.text();else show("analysisOut",el("div","File limit is 2 MB.","error"))};
run("analyzeBtn",async()=>{analysisData=null;$("downloadAnalysis").disabled=true;pending("analysisOut","Calculating…");analysisData=await api("analyze",{kind:$("kind").value,text:$("seq").value});const d=show("analysisOut",el("h3","Sequence analysis results"));if(Array.isArray(analysisData)){d.append(table(["Sequence","Length","GC %","Ambiguous"],analysisData.map(r=>[r.id,r.length,r.gc_percent,r.ambiguous])))}else{const grid=el("div",undefined,"metrics");for(const [name,n] of Object.entries(analysisData.counts)){const m=el("div",undefined,"metric");m.append(el("small",name),el("strong",n));grid.append(m)}d.append(grid,el("p",analysisData.records+" total alternate alleles"),table(["Chromosome","Position","Ref","Alt","Type","Filter"],analysisData.variants.map(r=>[r.chrom,r.pos,r.ref,r.alt,r.type,r.filter])))}$("downloadAnalysis").disabled=false},"analysisOut");
$("downloadAnalysis").onclick=()=>download(new Blob([JSON.stringify(analysisData,null,2)],{type:"application/json"}),"analysis.json");
run("plotBtn",async()=>{if(plotURL)URL.revokeObjectURL(plotURL);$("plotError").textContent="";$("downloadPlot").disabled=true;$("plotImage").hidden=true;const blob=await api("plot",{csv_text:$("csv").value,x:$("x").value,y:$("y").value,kind:$("plotKind").value});plotURL=URL.createObjectURL(blob);$("plotImage").src=plotURL;$("plotImage").hidden=false;$("downloadPlot").disabled=false},"plotError");
$("downloadPlot").onclick=()=>{const a=document.createElement("a");a.href=plotURL;a.download="scientific-chart.png";a.click()};
refresh();

// Workflow artwork: offer a static alternative and respect the system motion preference.
const workflowMotion = $("workflowMotion");
const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
function setWorkflowMotion(playing) {
  $("workflowAnimated").hidden = !playing;
  $("workflowStill").hidden = playing;
  workflowMotion.textContent = playing ? "Pause animation" : "Play animation";
  workflowMotion.setAttribute("aria-pressed", String(playing));
}
workflowMotion.hidden = false;
setWorkflowMotion(!motionPreference.matches);
workflowMotion.addEventListener("click", () => setWorkflowMotion($("workflowAnimated").hidden));
motionPreference.addEventListener("change", e => setWorkflowMotion(!e.matches));
