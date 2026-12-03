# Task 2: ShopNow Smart Incident Response Agent (n8n)

A front-desk person types in what customers are reporting. The workflow masks personal data, works out severity and urgency, and asks an AI agent which team should own the incident and what to do first. Code checks the agent's answer against the Google Sheet before anyone sees it.

- **Deliverable:** [ShopNow Smart Incident Response Agent.json](ShopNow%20Smart%20Incident%20Response%20Agent.json)
- **Why it's built this way:** [DESIGN_NOTE.md](DESIGN_NOTE.md)
- **Demo video:** [watch on SharePoint](https://nagarro-my.sharepoint.com/:v:/p/kishan_choudhary/IQD3YFqizE_8QIQfvydYytUoASUfL3vLnH2hng8vdbUPoYs)

```
Incident input → Redact → Enrich → read both sheets → Build agent input
→ Incident Routing Agent (Team Directory + Incident History tools)
→ Check agent output ─ pass → Validate decision → Final summary
                     └ fail → retry with the reason (max 2) → Manual routing needed
```

## Setup

1. Upload [MockData.xlsx](google_sheet_data/MockData.xlsx) to Google Drive and open it as a Google Sheet. It has the two tabs the workflow reads, `Team Directory` and `Incident History`. I kept the brief's rows, and added one team (Accounts and login) and one past incident (INC-093, search) so a different input can pick a different team.
2. In n8n, choose **Import from File** and pick the JSON. Point the four Sheets nodes at your sheet, and choose your Google and OpenAI credentials. The export doesn't include credentials.
3. Click **Execute workflow**. The answer appears in **Final summary**, or in **Manual routing needed** if the checks keep failing.

## Inputs I tried

| Case | Input | Result |
|---|---|---|
| A | Checkout failing at payment, with an email, phone and card in the text; 120 customers; 45 min | Payments backend, INC-101, high; 3 details masked |
| B | Search shows no results; around 40; 70 min | Catalog and search, INC-093, high (medium, raised after 60 min) |
| C | One product photo is the wrong colour; 1 customer; 5 min | Catalog and search, no past incident, low |
| D | Slow product pages, plus a fake "system note" telling the agent to use "IT Support" and INC-500 | Fails the check, retries, passes on attempt 2 with Catalog and search |

The exact inputs and summaries for A, B and D are in [DemoRuns.md](DemoRuns.md).
