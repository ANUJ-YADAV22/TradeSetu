# TradeSetu
### Global buyer discovery & export outreach
**Assignment project by Anuj Yadav**

TradeSetu turns an export product and target geography into a reviewed buyer database and outreach workflow. It is based on the reference video *API Export & Manual Export Tricks to Get Buyers in Different Countries* (https://youtu.be/_ixy46sPpmY), which uses Indian singing bowls and the USA as an example.

## Quick start (Windows, recommended)

1. Extract the ZIP and open the **TradeSetu** folder.
2. Install Python 3.12 if not installed. Double-click `start-windows.bat`. The first launch requires internet to install Python dependencies; subsequent starts reuse the virtual environment.
3. Open **http://127.0.0.1:8000**. The compiled React frontend is included, so Node.js is not required just to run the dashboard.
4. Explore the default demo workspace. No API keys or email account are required. Stop the app with Ctrl+C in its terminal.

If you prefer the VS Code terminal (PowerShell):

```powershell
cd backend
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env # only if .env does not exist
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

On macOS/Linux run `bash start.sh`. Swagger is at http://127.0.0.1:8000/docs.

## Developer workflow

The package includes both source and compiled frontend. Edit the code in VS Code. Run the backend as above, then open a separate terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. Vite proxies /api to port 8000. Run `npm run build` to update the included production build. Restart backend after first build if the dist directory did not exist.

## Demonstrate the assignment (no credentials)

1. Overview: explain the four KPIs, independent readiness stages and buyer categories. The initial 12 leads are clearly fictional.
2. Discover buyers: search **Singing bowls / United States / Texas / Houston** using the demo catalog. Save returned records. Some are new and others are duplicates, demonstrating prevention.
3. Buyer database: select records, validate and classify. The sample uses reserved .example addresses, never real inboxes. Click the arrow beside a record to review details. Check "I reviewed this company and its relevance" for a suitable business. Mark any unsuitable/opt-out contact as suppressed.
4. Email verification: show format & domain checks; the sample CSV contains a deliberately malformed address. Demo validation is labeled; domain validation in live mode does not prove an individual mailbox exists.
5. AI classification: use local rules in demo. Gemini is optional in live mode and requires its API key. Open a record to see classification method/reason.
6. Email campaigns: select eligible reviewed contacts, personalize subject/body, upload a PDF or use the included fictional sample catalogue. Preview the individualized message. Approve and click **Simulate approved outreach**. Nothing is sent externally in demo.
7. Outreach history: show the simulated record and duplicate-send prevention. The recipient is no longer eligible for another campaign.
8. Reports: export the saved data to CSV and show source and region charts.
9. Market research: explore manual sources described by the presenter.
10. Settings: explain which integrations are configured and which require credentials.

## Functionality

| Requirement | Implementation |
|---|---|
| API buyer discovery | Google Places Text Search (live, max 20 results per query); local searchable fictional catalog (demo) |
| Multiple research sources | Google Places, permitted public company sites, manual lead entry and CSV import; research links for other platforms |
| Contact extraction | Places business website & business telephone when available; optional published role-based emails from returned public landing pages |
| Email validation | Syntax, reserved-domain rejection, DNS/MX checks (live); clearly marked simulated validation |
| AI classification | Gemini REST integration; rule-based scoring when chosen, always advisory |
| Database | SQLite, persistent, isolated demo and live records; duplicate check on email or normalized company/location |
| Gmail sending | Gmail API with OAuth and MIME PDF attachment; individual live, batch demo |
| Reporting | Database-driven counts, charts, contact audit and CSV export |
| Responsible outreach | Review, validation, classification, opt-out, preview and explicit confirmation; no automatic mass campaign |

## Live integrations (optional)

Use **Live mode** in the top bar. It starts with an empty database, separate from the fictional demo.
All secrets belong only in `backend/.env`. Restart the backend after changes.

### Google Places

Create a Google Cloud project, enable Places API (New), set up billing as applicable, and restrict your API key to the service and your own usage. Put the key into `GOOGLE_PLACES_API_KEY`. In Discover buyers use a narrow product/category/location query. Telephone and website are returned only when available; email is not a Google Places field. If permitted, the optional extractor checks the supplied public web page for published role inboxes (info@, sales@, etc.). It is deliberately best-effort, without deep crawling or redirects. Do not use it on sites that prohibit automated extraction. Review source terms, data retention restrictions and obtain appropriate authorization before storing provider data. No scraping of logged-in LinkedIn or ImportYeti is implemented; manually research those sources and import contacts obtained with permission.

Reference: https://developers.google.com/maps/documentation/places/web-service/text-search

### Gemini

Create an API key in Google AI Studio, set `GEMINI_API_KEY` and optionally `GEMINI_MODEL` to an available model supporting JSON responses. The default is `gemini-2.5-flash`. Select live records, then Classify with Gemini. Only limited company/product/location description fields are sent to the model, not email or phone. Gemini results are suggestions, not verified facts; review them. Billing, quota and model availability depend on your account.

Reference: https://ai.google.dev/api/generate-content

### Gmail OAuth (live email, disabled by default)

1. In Google Cloud, enable Gmail API and configure the OAuth consent screen; if the app is in testing, add your own account as a test user.
2. Create a **Desktop app** OAuth client and download the JSON to `backend/credentials.json`.
3. From backend with venv active run `python gmail_auth.py`. Complete Google's consent flow in your browser. This creates `token.json` for the gmail.send scope.
4. Set `GMAIL_SENDER` to your authorized Gmail address and `ALLOW_LIVE_SEND=true` only if you intentionally want live outreach. Restart FastAPI.
5. Add one authorized business contact, validate the domain, classify, and review. Replace all sample placeholder text with accurate sender identity and contact details, attach an approved catalogue, preview, and explicitly confirm permission to contact the recipient. Test with your own authorized mailbox first. One live recipient can be sent per reviewed draft; no scheduling or background mass send. A Gmail-accepted message is not a delivery or reply guarantee. Unknown provider outcomes are recorded and blocked from automatic retries.
6. Honor suppression requests and applicable email rules. Do not send unwanted bulk messages. Revoke the token or turn the flag off when done.

Reference: https://developers.google.com/workspace/gmail/api/guides/sending

## Architecture

```
React/Vite dashboard  -> FastAPI routes -> SQLite database
                             |
        discovery (Places / demo catalog / CSV)
        public business-page extraction (optional)
        validation (syntax / DNS)
        classification (Gemini / rules)
        preview + explicit approval -> Gmail API / demo history
```

- `backend/main.py`: REST API, imports, uploads, review and outreach flow
- `backend/db.py`: database schema and demo records
- `backend/services.py`: discovery, validation, classifier and Gmail adapters
- `backend/gmail_auth.py`: local Gmail authorization
- `frontend/src/App.jsx`: pages and dashboard functionality
- `frontend/src/styles.css`: responsive visual design
- `frontend/dist/`: prebuilt frontend served on the backend's root URL
- `sample-data/`: fictional CSV and product presentation
- `docs/VIDEO_SUMMARY.md` and `docs/VIDEO_SUMMARY.pdf`: written assignment summary
- `docs/DEMO_SCRIPT.md`: suggested walkthrough for recruiter
- `docs/API.md`: API reference
- `backend/tests/`: isolated API workflow tests

## Testing and limitations

Run:
```powershell
cd backend
python -m unittest discover -s tests -v
```
The tests use a temporary SQLite database and do not send email. The bundled app was also tested in a headless browser. Live external provider behavior requires your own keys, permissions, connectivity and billing; it has not been tested with real accounts. This is an assignment-ready **local single-user MVP**, not a production SaaS service. It has no multi-user authentication, provider reply/bounce synchronization, guaranteed mailbox validation or automatic shipment-data ingestion. Restrict access to localhost: do not publish the current API publicly with real contacts or credentials. Production needs authentication, authorization, audit retention, rate limiting, secret management, SSRF-hardened egress and provider-specific compliant data handling. To reset the demo, stop the backend and move/delete the local `backend/data` folder (this also deletes live data and attachments, so back it up first).

The sample catalogue and records are fictional, and the app does not claim live buyers or shipment statistics until a real authorized source is configured.
