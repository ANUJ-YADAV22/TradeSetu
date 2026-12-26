# Summary of the reference video
**Project: TradeSetu — Global Buyer Discovery & Export Outreach Platform**  
**Prepared by: Anuj Yadav**  
**Reference:** https://youtu.be/_ixy46sPpmY

## 1. Export fundamentals and target market (00:00–04:40)

The video introduces export as the international sale of goods or services produced in one country to customers in another. The presenter describes manufacturers, foreign buyers and intermediaries. An intermediary can connect domestic manufacturers with buyers without manufacturing goods itself. Product selection and understanding international demand are the first steps. The example is Indian home decor, particularly singing bowls, with the United States as the initial target market. The strategy is intended to generalize to different products and regions.

## 2. Identifying and collecting buyer information (04:40–08:25)

Exporters need businesses that purchase or sell the selected product, such as importers, retailers, showrooms, wholesalers, distributors and wellness stores. The presenter explains that scattered information from search engines, business directories, professional networks and company websites can be organized into a single outreach-ready list. A technical dashboard should automate research using available APIs and sources, recording company name, business contact details, email, phone number and other useful information.

## 3. Dashboard workflow and data quality (08:25–12:40)

The presenter outlines the core technical modules for an export dashboard:

- Buyer discovery and contact extraction using multiple suitable sources.
- Email formatting and validation to identify invalid records before sending.
- Gemini AI classification to distinguish business buyers from individuals and improve the relevance of B2B leads.
- Gmail-based personalized marketing email to selected contacts, including a product presentation or PDF.
- Persistent buyer records and email history so that the team can maintain data for future outreach.
- Duplicate prevention to avoid repeatedly collecting or emailing the same buyer.
- A web interface for uploading lead files, reviewing contacts, running classification and reporting.

The most important overall requirement is a unified workflow that converts a product/location query into organized, relevant buyer contacts and reviewed marketing outreach. Automation should avoid excessive or repetitive email activity.

## 4. Manual buyer discovery using LinkedIn (12:40–17:40)

The second part of the video explains how people can research buyers even without a technical dashboard. LinkedIn searches can combine product terms and professional roles such as buyer, purchaser, purchasing manager or business owner. The presenter demonstrates broader or alternative keywords when the first search produces few results. A professional profile and thoughtful business connections help establish credibility. Authorized contact discovery tools may be evaluated, but researchers should confirm whether their access and data use are permitted.

## 5. Narrowing searches with Google and Maps (17:40–24:20)

The presenter moves from a broad Google search for home decor showrooms in the United States to more specific regional searches. Texas is used as an example state, and Houston as an example city. Narrowing the location produces more focused business results. Company websites, especially contact pages, may contain business phone numbers and general contact email addresses. These can be recorded in a structured database. The video also discusses professional cold calling as a possible way to establish communications where email contacts are not available. The key insight is that good keyword combinations and a systematic geographic strategy make manual research more efficient.

## 6. Trade intelligence and alternative platforms (24:20–31:42)

The presenter explores additional buyer-research methods, including ImportYeti, where shipment activity and company/supplier relationships may help identify businesses engaged in international trade. The video does not establish that every company listed is a buyer or that its contact data is available, so companies still need verification. Other suggested channels include trade shows and exhibitor directories, Thomasnet, Faire, Alibaba, IndiaMART, US business directories, Yellow Pages, Yelp and Chamber of Commerce listings. Each source must be evaluated for effectiveness, access, reliability and cost; some portals might require payment or restrict access. Once a reliable database is available, the export team can conduct professional outreach.

## 7. My understanding and proposed solution

The video demonstrates that export development is not just about finding large numbers of contacts. A useful process begins with product and market selection, follows with geographic and keyword research, and then converts information to accurate and relevant business leads. The dashboard reduces repetitive effort by joining discovery, data cleaning, classification, review, email sending and reporting.

I developed TradeSetu as a local React and FastAPI application with SQLite storage. Its dashboard allows users to choose product and geographic filters, discover businesses, save contacts, remove duplicates, validate emails, classify potential business buyers and send a reviewed email with a PDF attachment. The demo uses clearly fictional data so the workflow can be tested without credentials or contacting real businesses. The live workflow supports Google Places, permitted public website extraction, Gemini and Gmail when appropriately configured. Manual research sources and CSV import provide alternatives to automated discovery.

In my view, human review is essential because validation does not guarantee an individual mailbox exists, AI scoring is only an estimate, and company relevance may change. Maintaining opt-out and outreach history helps avoid repeated unwanted contact. The combination of useful automation, a clean database and responsible human approval can make international buyer discovery more practical and scalable.

## Conclusion

The main takeaway is that successful export marketing depends on identifying the right product, finding relevant international businesses, maintaining structured and accurate contact information, and communicating professionally. The proposed dashboard implements the foundational technical process described in the video while preserving manual research and verification as important parts of the export workflow.
