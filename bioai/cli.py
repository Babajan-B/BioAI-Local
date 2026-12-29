import argparse,json, tempfile,time,platform,os
from pathlib import Path
from .core import PROFILES,Store,fasta_summary,chat
def main():
    parser=argparse.ArgumentParser(prog="bioai")
    sub=parser.add_subparsers(dest="command",required=True)
    serve=sub.add_parser("serve");serve.add_argument("--port",type=int,default=8765)
    setup=sub.add_parser("setup-models",help="Install a hardware-appropriate local starter bundle");setup.add_argument("--all-compatible",action="store_true");setup.add_argument("--dry-run",action="store_true");setup.add_argument("--model",choices=PROFILES)
    workstation=sub.add_parser("workstation",help="Start isolated Ollama and the workstation");workstation.add_argument("--port",type=int,default=8765)
    b=sub.add_parser("benchmark");b.add_argument("--profile",default="pro");b.add_argument("--live",action="store_true");b.add_argument("--output",type=Path)
    models=sub.add_parser("models",help="List model/engine choices for API and benchmarks")
    for command in (serve,workstation,b,models):
        command.add_argument("--with-magnitude",action="store_true",help="Enable experimental local Magnitude endpoint")
    args=parser.parse_args()
    if getattr(args,"with_magnitude",False): os.environ["BIOAI_ENABLE_MAGNITUDE"]="1"
    if args.command=="models":
        from . import core,magnitude
        try: installed=core.installed_models()
        except (OSError,ValueError): installed={}
        catalog=core.model_catalog(installed)
        try: catalog+=list(magnitude.discover(core.http_json).values())
        except (OSError,ValueError): print("Magnitude unavailable",file=__import__("sys").stderr)
        print(json.dumps(catalog,indent=2));return
    if args.command in {"setup-models","workstation"}:
        from . import setup_models
        try:
            if args.command=="setup-models": setup_models.provision(Path.cwd(),args.all_compatible,args.dry_run,args.model)
            else: raise SystemExit(setup_models.launch(Path.cwd(),args.port))
        except (OSError,ValueError,RuntimeError) as exc:
            parser.exit(1,str(exc)+"\n")
        return
    if args.command=="serve":
        import uvicorn
        from .app import make_app
        uvicorn.run(make_app(),host="127.0.0.1",port=args.port,access_log=False)
    else:
        result={"platform":platform.platform(),"profile":args.profile,"live":args.live}
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/"test.sqlite");s.ingest("synthetic.txt",b"BRCA1 is a DNA repair gene.")
            start=time.perf_counter();hits=s.retrieve("DNA repair")
            result["retrieval"]={"pass":bool(hits),"seconds":time.perf_counter()-start}
            result["fasta_gc_correct"]=fasta_summary(">a\nACGT")[0]["gc_percent"]==50
        if args.live:
            try:
                result["llm"]=chat(args.profile,"Return only the integer number of nucleotides in ACGTACGT.")
                result["llm"]["exact_answer"]=result["llm"]["answer"].strip()=="8"
            except (OSError,ValueError) as e:result["llm_error"]=str(e)
        out=json.dumps(result,indent=2)
        if args.output:args.output.write_text(out+"\n")
        print(out)
        if args.live and "llm_error" in result:raise SystemExit(1)
if __name__=="__main__":main()
