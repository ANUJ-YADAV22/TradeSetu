import os, tempfile, unittest
from pathlib import Path
from fastapi.testclient import TestClient

class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        os.environ["TRADES_DB"]=str(Path(self.tmp.name)/"test.sqlite")
        os.environ["ALLOW_LIVE_SEND"]="false"
        os.environ["GOOGLE_PLACES_API_KEY"]=""
        os.environ["GEMINI_API_KEY"]=""
        from main import app
        self.ctx=TestClient(app)
        self.client=self.ctx.__enter__()
    def tearDown(self):
        self.ctx.__exit__(None,None,None)
        self.tmp.cleanup()
    def post(self,path,data):
        r=self.client.post("/api"+path,json=data)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()
    def test_end_to_end(self):
        c=self.client
        self.assertEqual(c.get("/api/health").json()["status"],"healthy")
        self.assertEqual(c.get("/api/overview").json()["total"],12)
        self.assertEqual(c.get("/api/overview?mode=live").json()["total"],0)
        results=self.post("/discovery",dict(mode="demo",product="Singing bowls",country="United States",region="Texas",city="Houston"))["results"]
        self.assertGreater(len(results),3)
        imported=self.post("/buyers/import",{"buyers":results})
        self.assertGreater(imported["added"],0)
        self.assertGreater(imported["duplicates"],0)
        self.assertEqual(self.post("/buyers/import",{"buyers":results})["added"],0)
        ids=imported["ids"]
        self.assertEqual(len(self.post("/validate",{"ids":ids})),len(ids))
        cls=self.post("/classify",{"ids":ids})
        self.assertTrue(all(x["buyer_type"]=="Business" for x in cls))
        b=ids[0]
        self.assertEqual(c.patch(f"/api/buyers/{b}",json={"reviewed":True}).status_code,200)
        pdf=c.get("/api/sample-pdf").content
        r=c.post("/api/attachments",files={"file":("sample.pdf",pdf,"application/pdf")})
        self.assertEqual(r.status_code,200,r.text)
        attach=r.json()["id"]
        payload={"buyer_ids":[b],"subject":"Hello {{company}}","body":"Product: {{product}}","attachment_id":attach,"mode":"demo"}
        draft=self.post("/campaigns/preview",payload)
        self.assertEqual(len(draft["messages"]),1)
        self.assertNotIn("{{company}}",draft["messages"][0]["subject"])
        self.assertEqual(c.post("/api/campaigns/send",json={"draft_id":draft["draft_id"],"approved":False}).status_code,400)
        r=self.post("/campaigns/send",{"draft_id":draft["draft_id"],"approved":True})
        self.assertEqual(r["results"][0]["status"],"Simulated")
        self.assertEqual(c.post("/api/campaigns/send",json={"draft_id":draft["draft_id"],"approved":True}).status_code,404)
        self.assertFalse(self.post("/campaigns/preview",payload)["messages"])
        self.assertEqual(c.get("/api/history").json()[0]["status"],"Simulated")
        self.assertEqual(c.get("/api/overview").json()["contacted"],1)
        self.assertIn("company,contact,email",c.get("/api/buyers/export").text)
    def test_csv_validation_optout(self):
        c=self.client
        csv=b"company,email,description,product\nTest Bad,wrong,retail store,singing bowls\nTest Suppressed,sales@foo.example,singing bowls retail store,singing bowls\n"
        r=c.post("/api/buyers/csv?mode=demo",files={"file":("test.csv",csv,"text/csv")})
        self.assertEqual(r.status_code,200,r.text)
        a,b=r.json()["ids"]
        results=self.post("/validate",{"ids":[a,b]})
        self.assertEqual(results[0]["validation"],"Invalid")
        self.post("/classify",{"ids":[b]})
        c.patch(f"/api/buyers/{b}",json={"reviewed":True,"opted_out":True})
        self.assertEqual(c.delete(f"/api/buyers/{b}").status_code,409)
        attachment=c.post("/api/attachments",files={"file":("catalog.pdf",c.get("/api/sample-pdf").content,"application/pdf")}).json()["id"]
        draft=self.post("/campaigns/preview",{"buyer_ids":[b],"subject":"hello","body":"body","attachment_id":attachment})
        self.assertFalse(draft["messages"]);self.assertEqual(draft["skipped"][0]["reason"],"Opted out")
        self.assertEqual(c.post("/api/attachments",files={"file":("x.pdf",b"fake","application/pdf")}).status_code,422)
    def test_provider_config_and_mode(self):
        self.assertEqual(self.client.post("/api/discovery",json={"product":"singing bowls","mode":"live"}).status_code,502)
        self.assertEqual(self.client.post("/api/buyers/import",json={"buyers":[{"company":"Demo","email":"sales@demo.example","mode":"live"}]}).status_code,422)
        self.assertFalse(self.client.get("/api/settings").json()["live_send"])

    def test_live_send_disabled(self):
        from db import connect
        from unittest.mock import patch
        b=self.post("/buyers/import",{"buyers":[{"company":"Test Live Business","email":"sales@example.com","product":"bowls","mode":"live"}]})["ids"][0]
        # Set illustrative verification state only inside the isolated test DB.
        with connect() as con:
            con.execute("UPDATE buyers SET validation='Domain valid',buyer_type='Business',reviewed=1 WHERE id=?",(b,))
        attach=self.client.post("/api/attachments",files={"file":("catalog.pdf",self.client.get("/api/sample-pdf").content,"application/pdf")}).json()["id"]
        draft=self.post("/campaigns/preview",{"buyer_ids":[b],"subject":"test","body":"test only","attachment_id":attach,"mode":"live"})
        self.assertEqual(len(draft["messages"]),1)
        with patch("main.gmail_send") as mock:
            r=self.client.post("/api/campaigns/send",json={"draft_id":draft["draft_id"],"approved":True,"permission_confirmed":True})
            self.assertEqual(r.status_code,403)
            mock.assert_not_called()
        self.assertEqual(self.client.get("/api/history?mode=live").json(),[])

if __name__=="__main__":unittest.main()
