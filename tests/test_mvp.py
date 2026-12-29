import io, tempfile, unittest
from PIL import Image
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from bioai import core, setup_models
from bioai.app import make_app

ROOT=Path(__file__).resolve().parents[1]
class MVP(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.client=TestClient(make_app(Path(self.tmp.name)/"test.sqlite"),headers={"X-BioAI-Local":"1"})
    def tearDown(self):
        self.client.close();self.tmp.cleanup()
    def test_frontend(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/static/app.js").status_code,200)
    def test_animated_workflow(self):
        home=self.client.get("/").text
        for layout, size in (("wide",(1500,900)),("compact",(1020,1350))):
            for ext, frames in (("webp",24),("png",1)):
                name=f"workflow-{layout}.{ext}"
                self.assertIn(name,home)
                response=self.client.get("/static/"+name)
                self.assertEqual(response.status_code,200)
                with Image.open(io.BytesIO(response.content)) as img:
                    self.assertEqual(img.size,size)
                    self.assertEqual(img.n_frames,frames)
        self.assertIn('id="workflowMotion"',home)
        self.assertIn("prefers-reduced-motion",self.client.get("/static/app.js").text)
    def test_origin(self):
        self.assertEqual(self.client.post("/api/chat",headers={"Origin":"https://example.org"},json={"prompt":"x"}).status_code,403)
        self.assertEqual(self.client.get("/",headers={"Host":"evil.example"}).status_code,403)
    def test_no_header(self):
        self.assertEqual(TestClient(self.client.app).post("/api/chat",json={"prompt":"x"}).status_code,403)
    def test_public_gate(self):
        with patch("bioai.core.pubmed") as call:
            self.assertEqual(self.client.post("/api/search",json={"query":"BRCA1"}).status_code,400)
            call.assert_not_called()
    def test_public_query(self):
        with patch("bioai.core.pubmed",return_value=[]) as call:
            self.assertEqual(self.client.post("/api/search",json={"query":"BRCA1","public_query":True}).status_code,200)
            call.assert_called_once_with("BRCA1",10)
    def test_doc_retrieval(self):
        txt=b"The fictional treatment mean was 4.4."
        a=self.client.post("/api/docs",files={"file":("note.txt",txt)}).json()
        self.client.post("/api/docs",files={"file":("note.txt",txt)})
        self.assertEqual(len(self.client.get("/api/docs").json()),1)
        hits=self.client.post("/api/retrieve",json={"prompt":"treatment mean"}).json()["sources"]
        self.assertEqual(hits[0]["source"],"note.txt")
        with patch("bioai.core.chat",return_value={"answer":"4.4 [S1]"}) as mock:
            result=self.client.post("/api/rag",json={"prompt":"treatment mean"}).json()
            self.assertEqual(result["answer"],"4.4 [S1]")
            self.assertIn("[S1]",mock.call_args.args[1])
        self.assertEqual(self.client.delete("/api/docs/"+a["id"]).status_code,200)
        self.assertEqual(self.client.post("/api/retrieve",json={"prompt":"treatment"}).json()["sources"],[])
    def test_no_evidence(self):
        with patch("bioai.core.chat") as call:
            self.assertEqual(self.client.post("/api/rag",json={"prompt":"nothing"}).json()["sources"],[])
            call.assert_not_called()
    def test_fasta(self):
        r=self.client.post("/api/analyze",json={"kind":"fasta","text":(ROOT/"examples/synthetic.fasta").read_text()})
        self.assertEqual(r.json()[0]["gc_percent"],50)
        self.assertEqual(r.json()[0]["ambiguous"],2)
        self.assertEqual(self.client.post("/api/analyze",json={"kind":"fasta","text":"bad"}).status_code,400)
    def test_vcf(self):
        r=self.client.post("/api/analyze",json={"kind":"vcf","text":(ROOT/"examples/synthetic.vcf").read_text()})
        self.assertEqual(r.json()["counts"],{"SNV":3,"indel":1})
    def test_plot(self):
        r=self.client.post("/api/plot",json={"csv_text":"group,value\nA,2\nB,4","x":"group","y":"value","kind":"bar"})
        self.assertEqual(r.status_code,200);self.assertTrue(r.content.startswith(b"\x89PNG"))
    def test_hardware_plan_18_gib(self):
        hw={"ram_gib":18,"free_disk_gb":100}
        plan=setup_models.model_plan(hw,{})
        self.assertEqual(plan["selected"],["lite","spark","pro"])
        self.assertAlmostEqual(plan["estimated_download_gb"],11.2)
        self.assertNotIn("gemma4-12b",setup_models.model_plan(hw,{},True)["selected"])
        self.assertIn("qwen35-4b",setup_models.model_plan(hw,{},True)["selected"])
        self.assertNotIn("qwen4",setup_models.model_plan(hw,{},True)["selected"])
    def test_hardware_plan_disk_and_memory_guards(self):
        self.assertEqual(setup_models.model_plan({"ram_gib":None,"free_disk_gb":100},{})["selected"],[])
        self.assertEqual(setup_models.model_plan({"ram_gib":18,"free_disk_gb":5},{})["selected"],[])
        small=setup_models.model_plan({"ram_gib":8,"free_disk_gb":10},{})
        self.assertEqual(small["selected"],["lite"])
        self.assertNotIn("pro",small["selected"])
    def test_hardware_plan_reuses_local_weights(self):
        existing={core.PROFILES[k]["model"]:{"size":100} for k in ("lite","spark","pro")}
        plan=setup_models.model_plan({"ram_gib":18,"free_disk_gb":100},existing)
        self.assertEqual(plan["selected"],[])
        self.assertTrue(all(r["installed"] for r in plan["models"] if r["id"] in ("lite","spark","pro")))
        existing[core.PROFILES["lite"]["model"]]["remote_host"]="remote"
        self.assertEqual(setup_models.model_plan({"ram_gib":18,"free_disk_gb":100},existing)["selected"],["lite"])
    def test_hardware_api_and_developer_credit(self):
        hw={"os":"Darwin","architecture":"arm64","ram_gib":18,"free_disk_gb":100,"acceleration_hint":"test"}
        with patch("bioai.setup_models.hardware",return_value=hw),patch("bioai.core.installed_models",return_value={}):
            data=self.client.get("/api/status").json()["model_setup"]
        self.assertEqual(data["hardware"],hw)
        self.assertEqual(data["selected"],["lite","spark","pro"])
        self.assertIn("Dr Babajan Banaganapalli",self.client.get("/").text)
    def test_model_allowlist(self):
        with self.assertRaises(ValueError):core.require_model("cloud-model")
        with patch("bioai.core.installed_models",return_value={"qwen3:8b":{"size":123,"remote_host":"remote"}}):
            with self.assertRaises(ValueError):core.require_model("qwen3:8b")
    def test_multimodel_catalog(self):
        installed={"qwen3:4b":{"size":2500000000,"digest":"4b"}, "qwen3:8b":{"size":5200000000,"digest":"8b"},
                   "gemma4:12b":{"size":8000000000,"remote_host":"remote"}, "arbitrary:latest":{"size":123}}
        with patch("bioai.core.installed_models",return_value=installed):
            r=self.client.get("/api/status").json()
        self.assertEqual(r["version"],"0.4.0.dev0")
        self.assertEqual(r["models"],["qwen3:4b","qwen3:8b"])
        self.assertEqual({m["id"] for m in r["catalog"] if m["installed"]},{"lite","pro"})
        self.assertEqual(len(r["pending_models"]),3)
        self.assertEqual(len(r["catalog"]),9)
    def test_model_selection_routes_correctly(self):
        for profile,tag in (("lite","qwen3:4b"),("pro","qwen3:8b"),("gemma4-12b","gemma4:12b")):
            with patch("bioai.core.installed_models",return_value={tag:{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value={"message":{"content":"50%"}}) as call:
                r=self.client.post("/api/chat",json={"prompt":"GC","profile":profile})
                self.assertEqual(r.status_code,200)
                self.assertEqual(r.json()["model"],tag)
                self.assertEqual(call.call_args.args[1]["model"],tag)
    def test_catalog_does_not_allow_unknown_profiles(self):
        with patch("bioai.core.http_json") as call:
            r=self.client.post("/api/chat",json={"prompt":"GC","profile":"cloud"})
            self.assertEqual(r.status_code,422)
            call.assert_not_called()
    def test_8b_code_routes_correctly(self):
        with patch("bioai.core.installed_models",return_value={"qwen3:8b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value={"message":{"content":'{"code":"print(42)","notes":"example"}'}}) as call:
            r=self.client.post("/api/code",json={"prompt":"Write code","profile":"pro"})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["model"],"qwen3:8b")
            self.assertEqual(call.call_args.args[1]["model"],"qwen3:8b")
    def test_chat_loopback(self):
        with patch("bioai.core.installed_models",return_value={"qwen3:8b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value={"message":{"content":"8"},"eval_count":2,"eval_duration":1000000000}) as call:
            result=core.chat("pro","count")
            self.assertEqual(result["tokens_per_s"],2)
            self.assertEqual(call.call_args.args[0],"http://127.0.0.1:11434/api/chat")
    def test_clean_think_tags(self):
        self.assertEqual(core.clean_answer("<think>hidden</think>\n**50%**"),"**50%**")
        self.assertEqual(core.clean_answer("legacy reasoning</think>\n50%"),"50%")
        self.assertEqual(core.clean_answer("<think>unfinished"),"")
        self.assertEqual(core.clean_answer("Result: 50%"),"Result: 50%")
    def test_truncation_and_no_think(self):
        with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value={"message":{"content":"reasoning</think>50%","thinking":"ignored"},"done_reason":"length","eval_count":1536}) as call:
            out=core.chat("lite","GC")
            self.assertEqual(out["answer"],"50%")
            self.assertTrue(out["truncated"])
            self.assertFalse(call.call_args.args[1]["think"])
            self.assertTrue(call.call_args.args[1]["messages"][-1]["content"].endswith("/no_think"))
    def test_unmarked_truncated_answer_is_not_shown(self):
        with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123}}),patch("bioai.core.http_json",return_value={"message":{"content":"Unfinished model deliberation"},"done_reason":"length","eval_count":1536}):
            result=core.chat("lite","write a script")
        self.assertTrue(result["truncated"])
        self.assertNotIn("Unfinished model deliberation",result["answer"])
        self.assertIn("Code Studio",result["answer"])
    def test_gc_visual_verified(self):
        with patch("bioai.core.chat",return_value={"answer":"50%"}):
            r=self.client.post("/api/chat",json={"prompt":"Calculate GC content of ATGCGCGTAA.","profile":"lite"})
        self.assertEqual(r.json()["computed_check"]["gc_percent"],50)
        self.assertEqual(r.json()["computed_agreement"],"matches")
        self.assertEqual(core.gc_answer_agreement("GC content is 70%",r.json()["computed_check"]),"mismatch")
        self.assertEqual(core.gc_answer_agreement("50% or 60%",r.json()["computed_check"]),"unclear")
        self.assertEqual(r.json()["computed_check"]["counts"],{"A":3,"C":2,"G":3,"T":2})
        self.assertIsNone(core.gc_check("What is GC content?"))
        self.assertIsNone(core.gc_check("GC content of AAAA and CCCC"))
    def test_code_structured_and_syntax(self):
        import json
        with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value={"message":{"content":json.dumps({"code":"import csv\nprint(42)","notes":"Example only"})},"done_reason":"stop","eval_count":90}) as call:
            r=self.client.post("/api/code",json={"prompt":"Write a Python script","profile":"lite","language":"python"})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.json()["extension"],".py")
            self.assertEqual(r.json()["syntax"],"Python syntax passed")
            self.assertEqual(call.call_args.args[1]["format"],core.CODE_SCHEMA)
    def test_spark_code_budget_and_no_thinking(self):
        import json
        tag=core.PROFILES["spark"]["model"]
        with patch("bioai.core.installed_models",return_value={tag:{"size":123}}),patch("bioai.core.http_json",return_value={"message":{"content":json.dumps({"code":"print(42)","notes":"review"})},"done_reason":"stop","eval_count":2200}) as call:
            out=core.draft_code("spark","FASTA GC content")
            self.assertEqual(out["output_limit"],4096)
            payload=call.call_args.args[1]
            self.assertFalse(payload["think"])
            self.assertGreaterEqual(payload["options"]["num_ctx"],8192)
            self.assertIn("Count every character outside A,C,G,T",payload["messages"][0]["content"])
    def test_truncated_code_retry_grows_budget(self):
        import json
        requests=[]
        def model_response(url,payload,timeout=120):
            requests.append(payload["options"]["num_predict"])
            if len(requests)==1:return {"done_reason":"length","eval_count":2048}
            return {"message":{"content":json.dumps({"code":"print(42)","notes":"review"})},"done_reason":"stop","eval_count":2300}
        with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123}}),patch("bioai.core.http_json",side_effect=model_response):
            out=core.draft_code("lite","Write code")
        self.assertEqual(requests,[2048,4096])
        self.assertEqual(out["attempts"],2)
    def test_code_rejects_unfinished_output(self):
        for data in [{"message":{"content":"thinking only"},"done_reason":"length"},{"message":{"content":"not json"},"done_reason":"stop"},{"message":{"content":'{"code":"def broken(","notes":""}'},"done_reason":"stop"}]:
            with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value=data):
                r=self.client.post("/api/code",json={"prompt":"Write code","profile":"lite"})
                self.assertEqual(r.status_code,400)
    def test_code_repair_attempt(self):
        import json
        responses=[{"message":{"content":"not a script"}},{"message":{"content":json.dumps({"code":"print(42)","notes":"review"})},"done_reason":"stop"}]
        with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",side_effect=responses) as call:
            r=core.draft_code("lite","Write a script")
            self.assertEqual(r["attempts"],2)
            self.assertEqual(call.call_count,2)
            self.assertIn("failed validation",call.call_args.args[1]["messages"][-1]["content"])
    def test_code_vcf_guidance(self):
        import json
        with patch("bioai.core.installed_models",return_value={"qwen3:4b":{"size":123,"digest":"test"}}),patch("bioai.core.http_json",return_value={"message":{"content":json.dumps({"code":"for v in vcf:\n    if v.FILTERS == ['PASS']:\n        print(v.ALT)","notes":""})}}) as call:
            core.draft_code("lite","cyvcf2 strict PASS VCF","python")
            self.assertIn("FILTERS",call.call_args.args[1]["messages"][0]["content"])
    def test_pubmed_parser(self):
        x=b'<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123</PMID><Article><ArticleTitle>Test <i>title</i></ArticleTitle><Abstract><AbstractText>Text</AbstractText></Abstract></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>'
        self.assertEqual(core.parse_pubmed(x)[0]["title"],"Test title")
if __name__=="__main__":unittest.main()
