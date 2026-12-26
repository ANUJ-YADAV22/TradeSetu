from __future__ import annotations
import csv, io, json, os, uuid, re
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Literal
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import httpx
from db import ROOT, db_path, connect, init_db, insert_buyer, event, now
from services import validate, classify, demo_search, places_search, gmail_send

load_dotenv(ROOT / ".env", override=True)
@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app=FastAPI(title="TradeSetu API",version="1.0.0",description="Buyer discovery, verification, classification and reviewed export outreach",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=os.getenv("CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(","),allow_methods=["*"],allow_headers=["*"])

class Buyer(BaseModel):
    company: str=Field(min_length=1,max_length=200)
    contact: str=Field(default="",max_length=200)
    email: str=Field(default="",max_length=254)
    phone: str=Field(default="",max_length=50)
    website: str=Field(default="",max_length=1000)
    country: str=Field(default="",max_length=100)
    region: str=Field(default="",max_length=100)
    city: str=Field(default="",max_length=100)
    product: str=Field(default="",max_length=150)
    category: str=Field(default="Unclassified",max_length=50)
    description: str=Field(default="",max_length=2000)
    source: str=Field(default="Manual",max_length=100)
    source_url: str=Field(default="",max_length=1000)
    mode: Literal["demo","live"]="live"
class ImportBuyers(BaseModel):
    buyers: list[Buyer]=Field(min_length=1,max_length=500)
class Discover(BaseModel):
    product: str=Field(min_length=1,max_length=150)
    country: str=Field(default="United States",max_length=100)
    region: str=Field(default="",max_length=100)
    city: str=Field(default="",max_length=100)
    category: str=Field(default="",max_length=50)
    limit: int=Field(default=20,ge=1,le=20)
    mode: Literal["demo","live"]="demo"
    extract: bool=False
class Selection(BaseModel):
    ids: list[int]=Field(min_length=1,max_length=100)
    use_ai: bool=False
class UpdateBuyer(BaseModel):
    reviewed: bool|None=None
    opted_out: bool|None=None
    email: str|None=Field(default=None,max_length=254)
    contact: str|None=Field(default=None,max_length=200)
    phone: str|None=Field(default=None,max_length=50)
class Campaign(BaseModel):
    buyer_ids: list[int]=Field(min_length=1,max_length=20)
    subject: str=Field(min_length=1,max_length=160)
    body: str=Field(min_length=1,max_length=4000)
    attachment_id: str|None=None
    mode: Literal["demo","live"]="demo"
class Confirm(BaseModel):
    draft_id: str
    approved: bool
    permission_confirmed: bool=False

def rowdict(row): return dict(row)
def settings():
    token_path=Path(os.getenv("GMAIL_TOKEN_FILE","token.json"))
    if not token_path.is_absolute(): token_path=ROOT/token_path
    return {"places":bool(os.getenv("GOOGLE_PLACES_API_KEY")),"gemini":bool(os.getenv("GEMINI_API_KEY")),
            "gmail":token_path.is_file(),"live_send":os.getenv("ALLOW_LIVE_SEND","false").lower()=="true"}
def selected(con,ids):
    ids=list(dict.fromkeys(ids))
    rows=con.execute(f"SELECT * FROM buyers WHERE id IN ({','.join('?' for _ in ids)})",ids).fetchall()
    if len(rows)!=len(ids): raise HTTPException(404,"One or more buyers were not found.")
    return [dict(r) for r in rows]
def safe_err(e):
    if isinstance(e,ValueError): return str(e)[:200]
    if isinstance(e,httpx.HTTPStatusError): return f"Provider returned HTTP {e.response.status_code}. Check your API key, quota and configuration."
    return "Provider unavailable. Check configuration, connectivity and API limits."

@app.get("/api/health")
def health(): return {"status":"healthy","project":"TradeSetu"}
@app.get("/api/settings")
def config(): return settings()
@app.get("/api/buyers")
def buyers(mode:Literal["demo","live","all"]="demo"):
    with connect() as con:
        rows=con.execute("SELECT * FROM buyers "+("WHERE mode=? " if mode!="all" else "")+"ORDER BY id DESC",(mode,) if mode!="all" else ()).fetchall()
        return [rowdict(r) for r in rows]
@app.post("/api/buyers/import")
def import_buyers(req:ImportBuyers):
    with connect() as con:
        # Take write lock before checking duplicates.
        con.execute("BEGIN IMMEDIATE")
        added=[]; duplicates=0
        for b in req.buyers:
            data=b.model_dump()
            if not data["company"].strip(): raise HTTPException(422,"Company name cannot be blank.")
            if data["mode"]=="live" and data["email"].endswith(".example"):
                raise HTTPException(422,"Fictional addresses must be stored in demo mode.")
            new=insert_buyer(con,data)
            if new: added.append(new)
            else: duplicates+=1
        for mode in set(b.mode for b in req.buyers):
            event(con,"Leads imported",f"{len(added)} added • {duplicates} duplicates skipped in batch",mode)
        return {"added":len(added),"duplicates":duplicates,"ids":added}
@app.post("/api/buyers/csv")
async def upload_csv(file:UploadFile=File(...),mode:Literal["demo","live"]="demo"):
    raw=await file.read(2_000_001)
    if len(raw)>2_000_000: raise HTTPException(413,"CSV limit is 2 MB.")
    try:
        text=raw.decode("utf-8-sig")
        reader=csv.DictReader(io.StringIO(text))
        if not reader.fieldnames or "company" not in reader.fieldnames: raise ValueError("CSV requires a company column.")
        rows=[]
        for i,row in enumerate(reader):
            if i>=500: raise ValueError("Maximum 500 rows per import.")
            row={k:v or "" for k,v in row.items() if k in Buyer.model_fields}
            row.update(source="CSV import",mode=mode)
            rows.append(Buyer(**row))
        if not rows: raise ValueError("CSV has no data rows.")
    except Exception as e: raise HTTPException(422,f"Invalid CSV: {str(e)[:180]}")
    return import_buyers(ImportBuyers(buyers=rows))
@app.get("/api/buyers/export")
def export_buyers(mode:Literal["demo","live","all"]="demo"):
    records=buyers(mode)
    fields=["company","contact","email","phone","website","country","region","city","product","category","buyer_type","score","validation","source","source_url","mode","opted_out","reviewed"]
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=fields,extrasaction="ignore"); writer.writeheader()
    for b in records:
        # Prevent spreadsheet formula injection.
        writer.writerow({k:("'"+v if isinstance(v,str) and v[:1] in ("=","+","-","@","\t","\r") else v) for k,v in b.items() if k in fields})
    return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":'attachment; filename="tradesetu-buyers.csv"'})
@app.patch("/api/buyers/{buyer_id}")
def update_buyer(buyer_id:int,req:UpdateBuyer):
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        b=selected(con,[buyer_id])[0]
        updates=req.model_dump(exclude_none=True)
        if "email" in updates:
            updates["email"]=updates["email"].lower().strip()
            if updates["email"] and con.execute("SELECT 1 FROM buyers WHERE id!=? AND email=? AND mode=?",(buyer_id,updates["email"],b["mode"])).fetchone():
                raise HTTPException(409,"Another buyer already has this email.")
            updates.update(validation="Unchecked",validation_note="",reviewed=0)
        if updates: con.execute("UPDATE buyers SET "+",".join(f"{k}=?" for k in updates)+" WHERE id=?",[*updates.values(),buyer_id])
        return selected(con,[buyer_id])[0]
@app.delete("/api/buyers/{buyer_id}")
def delete_buyer(buyer_id:int):
    with connect() as con:
        b=selected(con,[buyer_id])[0]
        if b["opted_out"]: raise HTTPException(409,"Keep suppression records to prevent accidental recontact.")
        con.execute("DELETE FROM buyers WHERE id=?",(buyer_id,)); event(con,"Lead removed",b["company"],b["mode"])
    return {"deleted":True}
@app.post("/api/discovery")
def discover(req:Discover):
    try:
        args=(req.product.strip(),req.country,req.region,req.city,req.category,req.limit)
        if not args[0]: raise ValueError("Enter a product keyword.")
        results=demo_search(*args) if req.mode=="demo" else places_search(*args,req.extract)
        with connect() as con:
            event(con,"Discovery completed",f"{len(results)} results • {req.product} • {req.city or req.country}",req.mode)
        return {"results":results,"mode":req.mode,"note":"Fictional demonstration catalog. No live search." if req.mode=="demo" else "Google Places results. Review relevance, contact information and permitted use before saving."}
    except Exception as e: raise HTTPException(502,safe_err(e))
@app.post("/api/validate")
def check(req:Selection):
    with connect() as con: records=selected(con,req.ids)
    results=[]
    for b in records:
        status,note=validate(b["email"],b["mode"])
        results.append({"id":b["id"],"validation":status,"validation_note":note})
    with connect() as con:
        for r,b in zip(results,records):
            con.execute("UPDATE buyers SET validation=?,validation_note=? WHERE id=? AND email=?",(r["validation"],r["validation_note"],r["id"],b["email"]))
        for mode in set(b["mode"] for b in records): event(con,"Email validation completed",f"{sum(b['mode']==mode for b in records)} contacts checked",mode)
    return results
@app.post("/api/classify")
def classification(req:Selection):
    with connect() as con: records=selected(con,req.ids)
    if req.use_ai and any(x["mode"]=="demo" for x in records): raise HTTPException(400,"Use local rules for fictional demo contacts.")
    results=[]
    for b in records:
        try: kind,cat,score,reason,method=classify(b,req.use_ai)
        except Exception as e: raise HTTPException(502,safe_err(e))
        results.append({"id":b["id"],"buyer_type":kind,"category":cat,"score":score,"reasoning":reason,"classification_method":method})
    with connect() as con:
        for r in results: con.execute("UPDATE buyers SET buyer_type=?,category=?,score=?,reasoning=?,classification_method=? WHERE id=?",(r["buyer_type"],r["category"],r["score"],r["reasoning"],r["classification_method"],r["id"]))
        for mode in set(b["mode"] for b in records): event(con,"Buyer classification completed",f"{sum(b['mode']==mode for b in records)} buyers classified",mode)
    return results
@app.post("/api/attachments")
async def attachment(file:UploadFile=File(...)):
    raw=await file.read(5_000_001)
    if len(raw)>5_000_000: raise HTTPException(413,"PDF limit is 5 MB.")
    if not raw.startswith(b"%PDF-") or not (file.filename or "").lower().endswith(".pdf"): raise HTTPException(422,"Only PDF attachments are accepted.")
    ident=uuid.uuid4().hex
    folder=db_path().parent/"attachments"; folder.mkdir(exist_ok=True)
    path=folder/(ident+".pdf"); path.write_bytes(raw)
    name=re.sub(r"[^a-zA-Z0-9_. -]","_",Path(file.filename).name)[:100]
    with connect() as con: con.execute("INSERT INTO attachments VALUES (?,?,?,?)",(ident,name,str(path),now()))
    return {"id":ident,"name":name,"size":len(raw)}
def render(template,b):
    for key in ("company","contact","product","city","country"):
        template=template.replace("{{"+key+"}}",b[key] or ("Purchasing team" if key=="contact" else ""))
    return template
def eligibility(con,b,mode):
    if b["mode"]!=mode: return "Wrong workspace mode"
    suppressed=con.execute("SELECT 1 FROM buyers WHERE email=? AND mode=? AND opted_out=1",(b["email"],mode)).fetchone() if b["email"] else None
    if b["opted_out"] or suppressed: return "Opted out"
    if not b["email"]: return "No email"
    if b["validation"]!=("Demo valid" if mode=="demo" else "Domain valid"): return "Validate email first"
    if b["buyer_type"]!="Business": return "Classify as business first"
    if not b["reviewed"]: return "Needs human review"
    if con.execute("SELECT 1 FROM outreach WHERE email=? AND mode=? AND status IN ('Simulated','Sending','Sent','Unknown')",(b["email"],mode)).fetchone(): return "Already contacted or pending"
    return ""
@app.post("/api/campaigns/preview")
def preview(req:Campaign):
    if req.mode=="live" and len(set(req.buyer_ids))!=1: raise HTTPException(400,"Live sending requires reviewing one recipient at a time.")
    if "\n" in req.subject or "\r" in req.subject: raise HTTPException(422,"Subject must be one line.")
    if not req.attachment_id: raise HTTPException(422,"Attach a product PDF before preview.")
    with connect() as con:
        attachment=con.execute("SELECT * FROM attachments WHERE id=?",(req.attachment_id,)).fetchone()
        if not attachment: raise HTTPException(404,"Attachment not found.")
        messages=[]; skipped=[]
        for b in selected(con,req.buyer_ids):
            reason=eligibility(con,b,req.mode)
            if reason: skipped.append({"company":b["company"],"reason":reason}); continue
            messages.append({"buyer_id":b["id"],"company":b["company"],"email":b["email"],"subject":render(req.subject,b),"body":render(req.body,b),"attachment":attachment["name"]})
        if not messages: return {"draft_id":None,"messages":[],"skipped":skipped}
        draft=uuid.uuid4().hex
        payload={"mode":req.mode,"messages":messages,"attachment_id":req.attachment_id}
        con.execute("INSERT INTO drafts VALUES (?,?,?)",(draft,json.dumps(payload),now()))
    return {"draft_id":draft,"messages":messages,"skipped":skipped}
@app.post("/api/campaigns/send")
def send(req:Confirm):
    if not req.approved: raise HTTPException(400,"Explicit approval required.")
    with connect() as con:
        con.execute("BEGIN IMMEDIATE")
        draft=con.execute("SELECT * FROM drafts WHERE id=?",(req.draft_id,)).fetchone()
        if not draft: raise HTTPException(404,"Preview expired, consumed or not found.")
        if datetime.fromisoformat(draft["created_at"]) < datetime.now(timezone.utc)-timedelta(minutes=30): raise HTTPException(409,"Preview expired; create a new preview.")
        payload=json.loads(draft["payload"]); mode=payload["mode"]
        if mode=="live" and (not settings()["live_send"] or not settings()["gmail"] or not req.permission_confirmed):
            raise HTTPException(403,"Live Gmail must be configured and lawful permission confirmed.")
        attachment=dict(con.execute("SELECT * FROM attachments WHERE id=?",(payload["attachment_id"],)).fetchone())
        pending=[]; skipped=[]
        for msg in payload["messages"]:
            b=selected(con,[msg["buyer_id"]])[0]
            reason=eligibility(con,b,mode)
            if b["email"]!=msg["email"]: reason="Recipient changed since preview"
            if reason: skipped.append({"company":msg["company"],"reason":reason}); continue
            cur=con.execute("INSERT INTO outreach(buyer_id,company,email,subject,body,attachment,mode,status,created_at) VALUES (?,?,?,?,?,?,?,?,?)",
              (b["id"],b["company"],b["email"],msg["subject"],msg["body"],attachment["name"],mode,"Simulated" if mode=="demo" else "Sending",now()))
            pending.append((cur.lastrowid,msg))
        con.execute("DELETE FROM drafts WHERE id=?",(req.draft_id,))
    results=[]
    for ident,msg in pending:
        status="Simulated"; provider=""; detail="Demo only. No email was sent."
        if mode=="live":
            try: provider=gmail_send(msg["email"],msg["subject"],msg["body"],attachment); status="Sent"; detail="Accepted by Gmail; delivery not guaranteed."
            except Exception: status="Unknown"; detail="Provider acceptance uncertain or failed. Inspect Gmail before any follow-up; retry is blocked."
        with connect() as con: con.execute("UPDATE outreach SET status=?,provider_id=?,detail=? WHERE id=?",(status,provider,detail,ident))
        results.append({"company":msg["company"],"status":status,"detail":detail})
    with connect() as con: event(con,"Campaign processed",f"{len(results)} processed • {len(skipped)} skipped",mode)
    return {"results":results,"skipped":skipped}
@app.get("/api/history")
def history(mode:Literal["demo","live","all"]="demo"):
    with connect() as con: return [dict(r) for r in con.execute("SELECT * FROM outreach "+("WHERE mode=? " if mode!="all" else "")+"ORDER BY id DESC",(mode,) if mode!="all" else ()).fetchall()]
@app.get("/api/overview")
def overview(mode:Literal["demo","live"]="demo"):
    bs=buyers(mode); hs=history(mode)
    def counts(key):
        out={}
        for b in bs:
            k=b[key] or "Unknown"; out[k]=out.get(k,0)+1
        return [{"name":k,"value":v} for k,v in sorted(out.items(),key=lambda x:-x[1])]
    with connect() as con:
        events=[dict(r) for r in con.execute("SELECT * FROM events WHERE mode=? ORDER BY id DESC LIMIT 8",(mode,))]
    validated=sum(b["validation"] in ("Demo valid","Domain valid") for b in bs)
    qualified=sum(b["buyer_type"]=="Business" and b["score"]>=70 for b in bs)
    return {"total":len(bs),"validated":validated,"qualified":qualified,"contacted":sum(h["status"] in ("Simulated","Sent") for h in hs),
      "reviewed":sum(b["reviewed"] for b in bs),"categories":counts("category"),"sources":counts("source"),"regions":counts("region"),"events":events,"recent":bs[:5]}

@app.get("/api/sample-pdf")
def sample_pdf():
    return FileResponse(ROOT.parent/"sample-data"/"sample-catalogue.pdf",media_type="application/pdf",filename="sample-catalogue.pdf")

# In production/local ZIP, building the frontend enables same-origin delivery on port 8000.
dist=ROOT.parent/"frontend"/"dist"
if dist.exists():
    app.mount("/assets",StaticFiles(directory=dist/"assets"),name="assets")
    @app.get("/",include_in_schema=False)
    def home(): return FileResponse(dist/"index.html")
else:
    @app.get("/")
    def root(): return {"project":"TradeSetu","status":"running","docs":"/docs"}
