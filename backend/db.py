import os, sqlite3
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def db_path():
    return Path(os.environ.get("TRADES_DB", ROOT / "data" / "tradesetu.sqlite")).resolve()

@contextmanager
def connect():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS buyers (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          company TEXT NOT NULL, contact TEXT DEFAULT '', email TEXT DEFAULT '',
          phone TEXT DEFAULT '', website TEXT DEFAULT '', country TEXT DEFAULT '',
          region TEXT DEFAULT '', city TEXT DEFAULT '', product TEXT DEFAULT '',
          category TEXT DEFAULT 'Unclassified', description TEXT DEFAULT '',
          source TEXT DEFAULT 'Manual', source_url TEXT DEFAULT '', mode TEXT NOT NULL,
          validation TEXT DEFAULT 'Unchecked', validation_note TEXT DEFAULT '',
          buyer_type TEXT DEFAULT 'Unclassified', score INTEGER DEFAULT 0,
          reasoning TEXT DEFAULT '', classification_method TEXT DEFAULT '',
          opted_out INTEGER DEFAULT 0, reviewed INTEGER DEFAULT 0,
          identity TEXT UNIQUE NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_buyers_email ON buyers(email);
        CREATE TABLE IF NOT EXISTS outreach (
          id INTEGER PRIMARY KEY AUTOINCREMENT, buyer_id INTEGER REFERENCES buyers(id) ON DELETE SET NULL,
          company TEXT NOT NULL, email TEXT NOT NULL, subject TEXT NOT NULL,
          body TEXT NOT NULL, attachment TEXT DEFAULT '', mode TEXT NOT NULL,
          status TEXT NOT NULL, provider_id TEXT DEFAULT '', detail TEXT DEFAULT '',
          created_at TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS unique_outreach ON outreach(email,mode)
          WHERE status IN ('Simulated','Sending','Sent','Unknown');
        CREATE TABLE IF NOT EXISTS attachments (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, path TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS drafts (
          id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT NOT NULL, detail TEXT DEFAULT '',
          mode TEXT DEFAULT 'demo', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        if not con.execute("SELECT 1 FROM meta WHERE key='initialized'").fetchone():
            for item in demo_catalog()[:12]:
                insert_buyer(con, item)
            con.execute("INSERT INTO meta VALUES ('initialized','1')")
            event(con, "Demo workspace initialized", "12 fictional leads loaded for assignment demonstration.", "demo")

def event(con, label, detail="", mode="demo"):
    con.execute("INSERT INTO events(label,detail,mode,created_at) VALUES (?,?,?,?)",(label,detail,mode,now()))

def identity(b):
    # Distinguish demo from live, normalize business email and company/location.
    name = " ".join(b["company"].casefold().split())
    location = "|".join(str(b.get(k,"")).casefold().strip() for k in ("city","region","country"))
    return f'{b["mode"]}|{name}|{location}'

FIELDS = ("company","contact","email","phone","website","country","region","city","product","category",
          "description","source","source_url","mode","validation","validation_note","buyer_type","score",
          "reasoning","classification_method","reviewed","identity","created_at")
def insert_buyer(con, data):
    b={k:data.get(k,"") for k in FIELDS}
    b["company"]=str(b["company"]).strip()[:200]
    if not b["company"]: return None
    b["email"]=str(b["email"]).strip().lower()
    b["mode"]=data.get("mode","live")
    b["category"]=data.get("category") or "Unclassified"
    b["source"]=data.get("source") or "Manual"
    b["validation"]=data.get("validation") or "Unchecked"
    b["buyer_type"]=data.get("buyer_type") or "Unclassified"
    b["score"]=int(data.get("score",0))
    b["reviewed"]=int(bool(data.get("reviewed",False)))
    b["identity"]=identity(b)
    b["created_at"]=now()
    if b["email"] and con.execute("SELECT 1 FROM buyers WHERE mode=? AND email=?",(b["mode"],b["email"])).fetchone():
        return None
    cur=con.execute(f"INSERT OR IGNORE INTO buyers ({','.join(FIELDS)}) VALUES ({','.join('?' for _ in FIELDS)})",tuple(b[k] for k in FIELDS))
    return cur.lastrowid if cur.rowcount else None

def demo_catalog():
    data=[
      ("Stillwater Studio","Houston","Texas","Wellness store","singing bowls, sound healing and meditation supplies",92),
      ("Cedar & Clay","Austin","Texas","Retailer","artisan home decor and singing bowls",87),
      ("Lotus Harbor Imports","Los Angeles","California","Importer","imported brass singing bowls and wellness goods",96),
      ("Morrow Home Wholesale","Dallas","Texas","Wholesaler","home decor wholesale singing bowls",89),
      ("Quiet Arc Wellness","Houston","Texas","Wellness store","sound therapy, singing bowls and mindfulness",91),
      ("Juniper Trading House","New York","New York","Distributor","homeware distribution, brass decor and singing bowls",83),
      ("Hearthline Collective","Seattle","Washington","Retailer","home accessories, singing bowls and gift items",78),
      ("Golden Hour Home","Houston","Texas","Retailer","handmade home decor and meditation products",74),
      ("Northwind Imports","Chicago","Illinois","Importer","wholesale decorative vessels and imported singing bowls",94),
      ("Sage & Slate","San Diego","California","Wellness store","yoga, meditation and singing bowls",86),
      ("Elmstone Distribution","Houston","Texas","Distributor","home decor and gift distribution",70),
      ("Blue Mesa Merchants","Phoenix","Arizona","Wholesaler","home furnishings and wellness accessories",65),
      ("Willow Compass Imports","Houston","Texas","Importer","imports singing bowls and handicrafts",88),
      ("Moonlit Grove","Houston","Texas","Retailer","singing bowls and artisan home decor",81),
      ("Riverstone Sound Supply","Houston","Texas","Wholesaler","wholesale singing bowls and meditation goods",90),
      ("Olive Branch Living","Toronto","Ontario","Retailer","singing bowls, home decor and gifts",78),
      ("Azure Nest Trading","London","England","Importer","singing bowls and brass home decor",85),
    ]
    out=[]
    for i,(company,city,region,category,desc,score) in enumerate(data):
        slug=''.join(c.lower() for c in company if c.isalnum())
        out.append(dict(company=company,contact="Purchasing team",email=f"sales@{slug}.example" if i!=10 else "",
          phone="",website=f"https://{slug}.example",country={"Toronto":"Canada","London":"United Kingdom"}.get(city,"United States"),region=region,city=city,
          product="Singing bowls",category=category,description=desc,source=["Demo directory","Demo search","Demo trade data"][i%3],
          mode="demo",validation="Demo valid" if i<8 else ("Missing" if i==10 else "Unchecked"),
          validation_note="Fictional .example email; no live delivery." if i<8 else "",
          buyer_type="Business" if i<7 else "Unclassified",score=score if i<7 else 0,
          reasoning="Illustrative relevance based on sample description." if i<7 else "",
          classification_method="Demo rules" if i<7 else "",reviewed=i<5))
    return out
