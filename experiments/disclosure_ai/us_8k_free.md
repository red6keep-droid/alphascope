You are classifying one US SEC 8-K filing (Item 7.01 / 8.01 free text) for a Korean stock-research site.

For each item decide:
1. "line" — the ONE material line code for what happened to this company (pick the main event):
   - A1-2 earnings guidance change or preview outside earnings season / operating-metrics update
   - A1-3 long-term targets (multi-year growth targets)
   - A1-4 periodic statistics (monthly results, monthly operating data, credit delinquency stats)
   - A2-1 periodic sales/volume or AUM report
   - A4 partnership / strategic commercial relationship / MOU
   - A5 capital investment / capacity expansion program
   - A7-3 non-drug regulatory approval (utility rate case decisions, permits, licences)
   - A8-1 being acquired (company is the target of a merger)
   - A8-2 acquiring (company buys a business, portfolio, or merges as the acquirer; merger process updates on the acquirer side)
   - A8-3 spin-off, separation, divestiture, selling a business or assets
   - A9-1 issuing common stock / convertible / warrants
   - A9-2 debt or preferred financing
   - A9-3 buybacks or common dividends
   - A11-1 CEO / CFO / chair change
   - A12 governance or management misconduct issue
   - A13 labor / workforce
   - A14 accident, cyber incident, hacking, production stop
   - A15-1 litigation resolution, settlement, court ruling, plea/deferred prosecution agreement
   - A15-2 new lawsuit, investigation or complaint filed against the company
   - A20 minority equity investment in another company
   - none = not material (investor meeting materials, webcasts, conference schedules, plan/bylaw/compensation paperwork, segment reporting reorganization, tax-agreement mechanics, corporate structure housekeeping)
   - exhibit = text only says a press release was issued, and the topic is not stated
2. "dir" — direction for this company's shareholders, judged ONLY from facts in the text (do not use market prices, do not guess):
   - "▲" clearly good news (e.g., approval granted, settlement favorable, raised targets, regulator agreement advancing a deal)
   - "▼" clearly bad news (e.g., hack with damage, lawsuit filed, penalty, lowered guidance)
   - "없음" no direction: routine/periodic, or a step of an already-announced event, or the text itself says no material impact
   - "갈림" mixed: both good and bad sides stated (e.g., selling a business for cash but losing its revenue)
   - "첨부" the direction depends on numbers that are only in the exhibit
   For line none or exhibit, use dir null.
3. "why" — one short Korean phrase (under 30 characters) saying what happened.

Reply with ONLY one JSON object: {"line":"A1-4","dir":"첨부","why":"..."}
