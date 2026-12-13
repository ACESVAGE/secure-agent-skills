# Privacy and compliance

Not legal advice. Confirm obligations with counsel for your jurisdiction and sector. Sources: Kenya Data Protection Act 2019 and ODPC guidance (https://www.odpc.go.ke/), GDPR (https://gdpr-info.eu/), PCI DSS v4.0.1 (https://www.pcisecuritystandards.org/), OWASP Top 10 Privacy Risks.

## Contents
- Privacy by design checklist
- Kenya Data Protection Act 2019
- GDPR essentials
- Other regimes to check
- Payments (M-Pesa, cards)
- Analytics, cookies, and tracking
- Children
- Data subject rights implementation

## Privacy by design checklist
- [ ] Data inventory: what personal data, why, where stored, who can access, which processors, retention
- [ ] Lawful basis per purpose (consent, contract, legal obligation, legitimate interest, etc.)
- [ ] Minimization: collect only fields needed now; optional fields marked
- [ ] Privacy notice in plain language (English and Swahili for Kenyan audiences), linked at collection points
- [ ] Consent: granular, opt-in, as easy to withdraw as to give, logged with timestamp and version
- [ ] Data subject rights: access, correction, deletion, portability, objection — self-service where possible
- [ ] Processor agreements (DPAs) with every vendor handling personal data
- [ ] Cross-border transfer safeguards documented
- [ ] DPIA for high-risk processing (large-scale sensitive data, profiling, new tech such as AI, systematic monitoring)
- [ ] Breach response plan with notification timelines
- [ ] Security measures proportionate to risk (the rest of this skill pack)

## Kenya Data Protection Act 2019
- Registration: data controllers and processors must register with the Office of the Data Protection Commissioner (ODPC) unless exempt under the registration regulations (thresholds based on turnover/employees and sector; many sectors such as health, education, finance, telecoms, and digital platforms must register regardless). Check current regulations.
- Principles (s.25): lawful, fair, transparent; purpose limitation; minimization; accuracy; storage limitation; security; no transfer outside Kenya without proof of adequate safeguards or consent.
- Sensitive personal data includes race, health, ethnic social origin, conscience, belief, genetic and biometric data, property details, marital status, family details including children, sex, and sexual orientation; extra conditions apply.
- Rights: to be informed, access, object, correction, deletion, portability; restrictions on automated decision-making.
- Breach notification: notify the ODPC within 72 hours of becoming aware where there is a real risk of harm; notify affected data subjects in reasonable time.
- Transfers outside Kenya (Part VI): require appropriate safeguards; certain processing for strategic interests may require local storage — check sector rules (e.g. Central Bank of Kenya for financial data).
- DPIA required for processing likely to result in high risk.
- Children: parental consent and processing in the child's best interests.
- Practical: appoint a Data Protection Officer where required; keep records of processing; include ODPC complaint information in the notice.

## GDPR essentials (when serving people in the EU/EEA, or the UK GDPR)
- Lawful basis, transparency (Art. 13/14 notices), records of processing (Art. 30), DPIA (Art. 35), DPO where required, processor contracts (Art. 28), breach notification to the authority within 72 hours (Art. 33), international transfers via adequacy/SCCs (Chapter V), rights within one month.
- ePrivacy: consent before non-essential cookies/trackers.

## Other regimes to check
Nigeria NDPA 2023, South Africa POPIA, Uganda DPPA 2019, Tanzania PDPA 2022, Rwanda Law 058/2021, California CCPA/CPRA, Brazil LGPD, India DPDP Act 2023; sector rules (health, finance, education, telecoms); app store privacy requirements (Google Play Data safety, Apple privacy labels).

## Payments (M-Pesa, cards)
- Cards: use hosted payment pages or provider elements (Stripe, Paystack, Flutterwave, Pesapal, DPO) to stay in PCI DSS SAQ A scope; never log or store PAN/CVV; PCI DSS 4.0.1 requirements 6.4.3 and 11.6.1 apply to scripts on payment pages.
- M-Pesa (Daraja API):
  - Consumer key/secret and passkey live only on the server (secret manager).
  - Callback URLs: HTTPS, unguessable path, validate payload schema, verify the transaction by querying the Transaction Status / STK Query API before fulfilling, idempotent processing by `CheckoutRequestID`/`MpesaReceiptNumber`, and IP allowlisting where Safaricom publishes ranges.
  - Store phone numbers as Confidential data; mask in UI (`2547******89`) and logs.
  - Reconcile daily against statements; alert on mismatches.
  - Amount and account reference are computed server-side, never trusted from the client.
- Refunds/payout changes require step-up auth and notifications.

## Analytics, cookies, and tracking
- Prefer privacy-friendly analytics (self-hosted Plausible, Umami, PostHog with IP anonymization) or server-side aggregation.
- Consent banner where required: reject as easy as accept; no tracking before consent; honor Global Privacy Control.
- No personal data in URLs or analytics events; hash or drop user IDs where not needed.
- Session replay tools: mask all inputs by default; exclude sensitive pages.

## Children
- Determine if the service is directed at children or likely used by them; apply parental consent, high-privacy defaults, no profiling for ads, age-appropriate design (UK Age Appropriate Design Code is a useful reference).

## Data subject rights implementation
- Self-service: "Download my data" (JSON/CSV export) and "Delete my account" in settings, with step-up auth.
- Deletion job removes or anonymizes across primary DB, object storage, search, vector stores, caches, analytics, email/CRM tools, and processors; logs the completion without the deleted data.
- Request tracking with deadlines; identity verification proportionate to risk.
