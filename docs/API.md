# API quick reference

Base: http://127.0.0.1:8000/api. Interactive OpenAPI: http://127.0.0.1:8000/docs.

| Method | Endpoint | Behavior |
|---|---|---|
| GET | /health | Service status |
| GET | /settings | Integration availability, never secrets |
| GET | /overview?mode=demo | Actual database KPIs and audit activity |
| GET | /buyers?mode=demo | List saved buyer records |
| POST | /discovery | Search by product, country, region, city, category and mode |
| POST | /buyers/import | Save list of buyers; skip duplicate identities or emails |
| POST | /buyers/csv?mode=demo | Multipart CSV import (company column required) |
| GET | /buyers/export?mode=demo | Download CSV |
| PATCH | /buyers/{id} | Review, suppress, or update contact values |
| DELETE | /buyers/{id} | Delete non-suppressed record |
| POST | /validate | Check selected IDs |
| POST | /classify | Classify selected IDs, optional use_ai |
| GET | /sample-pdf | Sample fictional catalogue |
| POST | /attachments | Multipart PDF upload |
| POST | /campaigns/preview | Generate personalized ready-to-review draft |
| POST | /campaigns/send | Consume approved draft, simulate or send |
| GET | /history?mode=demo | Outreach records |

Example discovery JSON:
```json
{"mode":"demo","product":"Singing bowls","country":"United States","region":"Texas","city":"Houston","category":"","limit":20,"extract":false}
```
Example validation JSON:
```json
{"ids":[1,2],"use_ai":false}
```
The demo workspace is seeded on first launch. API authentication is not implemented in this local MVP. Bind to localhost and do not expose externally.
