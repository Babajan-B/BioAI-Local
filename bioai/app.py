import io, csv, math, os, threading
from pathlib import Path
from fastapi import FastAPI, Request, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from . import core, setup_models, magnitude, __version__
import re

PROFILE_PATTERN=r"^(?:"+"|".join(re.escape(k) for k in core.PROFILES)+"|"+magnitude.PROFILE_PATTERN+r")$"
class Prompt(BaseModel):
    prompt: str=Field(min_length=1,max_length=12000)
    profile: str=Field(default="pro",pattern=PROFILE_PATTERN)
class CodePrompt(Prompt):
    language: Literal["python","r","bash"]="python"
class Search(BaseModel):
    query:str=Field(min_length=1,max_length=500)
    limit:int=Field(default=10,ge=1,le=50)
    public_query:bool=False
class Analyze(BaseModel):
    text:str=Field(min_length=1,max_length=2_000_000)
    kind:Literal["fasta","vcf"]
class Plot(BaseModel):
    csv_text:str=Field(min_length=1,max_length=200000)
    x:str
    y:str
    kind:Literal["bar","scatter","line"]="bar"

def make_app(path=None):
    app=FastAPI(title="BioAI-Local",version=__version__,docs_url=None,redoc_url=None)
    store=core.Store(path or Path(os.getenv("BIOAI_DATA_DIR",str(Path.home()/".bioai-local")))/"library.sqlite")
    app.state.store=store
    static=Path(__file__).parent/"static"
    app.mount("/static",StaticFiles(directory=static),name="static")
    @app.middleware("http")
    async def guard(req:Request,call_next):
        host=req.headers.get("host","").split(":")[0]
        origin=req.headers.get("origin")
        allowed={"127.0.0.1","localhost","testserver"}
        if host not in allowed or (origin and origin not in {f"http://{req.headers.get('host')}", f"https://{req.headers.get('host')}"}):
            return JSONResponse({"detail":"Local requests only"},status_code=403)
        if req.method in {"POST","DELETE"} and req.headers.get("x-bioai-local")!="1":
            return JSONResponse({"detail":"Missing local request header"},status_code=403)
        res=await call_next(req)
        res.headers["Cache-Control"]="no-store"
        res.headers["Content-Security-Policy"]="default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'"
        res.headers["X-Content-Type-Options"]="nosniff"
        return res
    @app.exception_handler(ValueError)
    async def value_error(req,exc):
        return JSONResponse({"detail":str(exc)},status_code=400)
    @app.exception_handler(OSError)
    async def network_error(req,exc):
        return JSONResponse({"detail":"Local model or public literature service unavailable. Check the selected local runtime, model installation, and connectivity."},status_code=503)
    @app.get("/")
    def home():return FileResponse(static/"index.html")
    @app.get("/api/status")
    def status():
        try:
            installed=core.installed_models()
            reachable=True
        except (OSError,ValueError):
            installed={}; reachable=False
        models=sorted(m for m,v in installed.items() if m in core.MODELS and core.is_local_weight(v))
        mag_status="disabled"; mag_models={}
        if magnitude.enabled():
            try:
                mag_models=magnitude.discover(core.http_json); mag_status="reachable"
            except (OSError,ValueError):
                mag_status="unreachable"
        return {"version":__version__,"profiles":core.PROFILES,"models":models,
                "engines":{"ollama":"reachable" if reachable else "unreachable","magnitude":mag_status},
                "catalog":core.model_catalog(installed)+list(mag_models.values()),"model_setup":setup_models.model_plan(setup_models.hardware(),installed),"pending_models":core.PENDING_MODELS,
                "ollama":"reachable" if reachable else "unreachable"}
    @app.post("/api/chat")
    def chat(p:Prompt):
        result=core.chat(p.profile,p.prompt)
        check=core.gc_check(p.prompt)
        if check:
            result["computed_check"]=check
            result["computed_agreement"]=core.gc_answer_agreement(result["answer"],check)
        return result
    @app.post("/api/code")
    def code(p:CodePrompt):
        return core.draft_code(p.profile,p.prompt,p.language)
    @app.post("/api/search")
    def search(p:Search):
        if not p.public_query:raise HTTPException(400,"Confirm this is a public, non-identifying search query.")
        return core.pubmed(p.query,p.limit)
    @app.get("/api/docs")
    def documents():return store.list()
    @app.post("/api/docs")
    async def ingest(file:UploadFile=File(...)):
        return store.ingest(file.filename or "document.txt",await file.read(core.MAX_BYTES+1))
    @app.delete("/api/docs/{docid}")
    def delete(docid:str):store.delete(docid);return {"deleted":True}
    @app.post("/api/retrieve")
    def retrieve(p:Prompt):return {"sources":store.retrieve(p.prompt)}
    @app.post("/api/rag")
    def rag(p:Prompt):return core.grounded_answer(store,p.prompt,p.profile)
    @app.post("/api/analyze")
    def analyze(p:Analyze):return core.fasta_summary(p.text) if p.kind=="fasta" else core.vcf_summary(p.text)
    @app.post("/api/plot")
    def plot(p:Plot):return Response(plot_csv(p),media_type="image/png")
    return app

_lock=threading.Lock()
def plot_csv(p):
    reader=csv.DictReader(io.StringIO(p.csv_text))
    if not reader.fieldnames or p.x not in reader.fieldnames or p.y not in reader.fieldnames:raise ValueError("Column names must match CSV header")
    rows=list(reader)
    if not 1<=len(rows)<=2000:raise ValueError("Plot supports 1–2000 rows")
    try:
        y=[float(r[p.y]) for r in rows]
        x=[r[p.x] for r in rows] if p.kind=="bar" else [float(r[p.x]) for r in rows]
    except (ValueError,TypeError):raise ValueError("Numeric columns required for plotted values")
    if not all(math.isfinite(n) for n in y) or (p.kind!="bar" and not all(math.isfinite(n) for n in x)):raise ValueError("Nonfinite numeric values")
    if p.kind=="bar" and len(rows)>50:raise ValueError("Bar chart limit is 50 rows")
    with _lock:
        from matplotlib.figure import Figure
        fig=Figure(figsize=(8,4.5),layout="constrained"); ax=fig.subplots()
        if p.kind=="bar":
            ax.bar(range(len(x)),y,color="#087e8b");ax.set_xticks(range(len(x)),x,rotation=30,ha="right")
        elif p.kind=="scatter":ax.scatter(x,y,color="#087e8b")
        else:ax.plot(x,y,marker="o",color="#087e8b")
        ax.set(xlabel=p.x,ylabel=p.y);ax.grid(axis="y",alpha=.2)
        buf=io.BytesIO();fig.savefig(buf,format="png",dpi=200);return buf.getvalue()
