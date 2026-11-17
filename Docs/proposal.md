# DeckFlow Consulting Proposal

**Prepared for:** Dan, Owner, Game Citi TCG  
**Prepared by:** CPSC 490 Group 5  
**Date:** November 13, 2026  
**Project:** DeckFlow Pokémon Card Pre-Grading and Market-Information Proof of Concept

## 1. Executive summary

Game Citi TCG regularly receives customers who want an opinion about a raw Pokémon card's condition and whether professional grading is worthwhile. Dan, the owner, estimates that the store receives about four to five grading-opinion requests each week. A typical visual inspection takes about five minutes and depends on experience with centering, corners, edges, whitening, scratches, print lines, creases, and surface condition. The financial consequence can be significant: Dan described a card worth about $50 raw that might sell for about $400 as a PSA 10 but only $50–$100 as a PSA 9. The business must make the grading decision before it knows the official result.

We recommend that Game Citi approve a limited DeckFlow pilot. DeckFlow is an AI-assisted decision-support application that accepts front and back card images, identifies a supported Pokémon card, reports visible condition findings, provides an experimental and confidence-aware grade estimate, and displays available market information. It is not an official grading service and will not replace PSA, CGC, TAG, Beckett, or Dan's judgment.

The immediate value is evidence: Game Citi can determine whether a repeatable scan-to-report workflow is trustworthy enough to support a future paid pre-grading service. Dan suggested a trial price of $10 per card. At the current four to five weekly inquiries, the unvalidated maximum revenue opportunity is approximately $40–$50 per week, or about $2,080–$2,600 per year, before labor and operating costs. This is a hypothesis, not a forecast, because customer willingness to pay has not been tested.

We ask Game Citi to approve a controlled proof-of-concept demonstration using supported sample cards, provide feedback on whether the findings are understandable and credible, and allow the team to compare results with professionally graded cards when available. Approval does not commit Game Citi to purchase or deploy the system.

## 2. The client's problem

Game Citi TCG is a trading-card store near Cal State Fullerton. Dan buys, evaluates, prices, and sells trading cards and advises customers about card condition and professional grading. Today, the work is primarily manual. For a card under consideration, an employee must identify the exact printing, inspect visible defects, research raw and graded values, consider grading and shipping costs, and decide whether submission is financially reasonable.

The workflow creates three costs:

1. **Time:** Dan estimates about five minutes for the visual inspection of one card. Whether this includes price research still needs to be measured.
2. **Decision risk:** A card expected to receive a 10 may return as a 9 or 8, sharply reducing the expected return after grading, shipping, and selling costs.
3. **Missed revenue:** Game Citi may pass on cards that could have been profitable to grade, or it may lack a consistent service it can charge customers for.

The need is current because customers already request this advice four to five times per week. Dan recently inspected a Mew card, found poor corners, surface condition, creases, and whitening, and advised the customer not to grade it. He also previously tested a free automated tool but stopped using it because its metrics and grade estimates were inconsistent with his own assessment. His primary concern is not whether a user interface can be built; it is whether the underlying result can be validated and trusted.

The exact annual cost of the current workflow is still missing. The team needs measured pricing-research time, labor cost, actual grading and shipping fees, the number of shop-owned cards considered for grading, and examples of realized losses or missed profits. This proposal therefore reports known activity and a revenue hypothesis without claiming unsupported savings.

## 3. Options considered

### Option A: Continue the manual workflow

This has no software purchase cost and preserves Dan's judgment. It also leaves the process dependent on one person's experience, repeated market research, and an uncertain grading decision. It does not create a standardized report or establish whether a paid assessment service can work.

### Option B: Buy or integrate existing products

Professional graders provide official grades but require shipping, fees, and turnaround time; they do not answer the pre-submission question. Marketplaces and card databases help identify cards and provide price information, while scanning or AI-grading tools attempt parts of the condition workflow. Dan has already tried one free tool and stopped using it because he did not trust its consistency. Existing products remain useful as data sources and benchmarks, but the team has not yet found one validated tool that combines the store's desired front/back capture, transparent condition findings, uncertainty, exact-card market information, and local decision workflow.

The competitive research is incomplete. Vendor-by-vendor prices, claimed accuracy, licensing terms, and integration costs still need sourced comparison before a production purchase decision.

### Option C: Build and evaluate DeckFlow

Building a limited proof of concept lets Game Citi test the highest-risk assumption before paying for a full system: whether ordinary images can produce consistent, transparent, and useful condition evidence. It also lets the workflow use legitimate card-catalog and market-data integrations while presenting uncertainty instead of inventing an answer.

We recommend Option C for a limited evaluation, not an immediate production deployment. It produces client-specific evidence and preserves the option to integrate or purchase an existing service later if that proves more reliable or economical.

## 4. Proposed solution

### Objectives and success measures

The CPSC 490 proof of concept will demonstrate one complete scan-to-report workflow. The intended checks are:

- A supported card can be captured from the front and back.
- The correct printing appears among the identification candidates for the prepared demo cards.
- A visibly damaged prepared card receives a worse condition result than a clean prepared card under the same capture setup.
- Repeating the same prepared input produces the same result.
- A report is produced within 30 seconds for at least 90% of valid prepared demo attempts.
- Poor or incomplete images produce a retake or uncertainty message instead of a confident grade.
- Market information is shown only when it is available for the confirmed card printing.

The PRD's longer-term targets of 90% identification accuracy, 85% of grade estimates within one grade of a professional result, and 95% repeatability are not yet proven. They require a larger labeled evaluation set and belong to future validation, not a claim about the current PoC.

### What the PoC will build

1. A browser-based card-assessment flow that accepts front and back images from the laptop or phone-upload session.
2. Image preparation that crops and orients the card and rejects unusable inputs.
3. Card identification using OCR and the TCGdex catalog, with a candidate-confirmation fallback.
4. An experimental condition estimate based on visible centering, edge, corner, surface, and image-quality cues.
5. Available raw market information for the confirmed printing and a clearly labeled rough graded-value model when the required inputs exist.
6. A result report that shows card identity, findings, estimate, confidence or warnings, and price-source information.
7. A Docker-based demonstration that can run on a clean MacBook.

### How it works

The employee captures the card's front and back. The backend validates and prepares the images, identifies likely card records, and asks the user to confirm a candidate when confidence is insufficient. The condition component measures visible features and produces an experimental estimate with reasons and warnings. The pricing component retrieves available data for the confirmed catalog record. The interface combines the results into one report.

### Out of scope

- Official grading, authentication, counterfeit detection, or a guarantee of a PSA/CGC/TAG/Beckett result
- Automatic submission to a grading company or automatic sale of a card
- Support for every trading-card game, every Pokémon printing, or every language in the PoC
- A production payment system, customer accounts, inventory system, or permanent storage of customer images
- A production-grade selling-window prediction when reliable historical data is unavailable
- Claims of financial return that have not been measured with Game Citi

## 5. Evidence so far

The PoC has shown that the team can run a browser application through Docker, accept card images, maintain a local TCGdex catalog, display identification candidates, retrieve some market information, and generate an experimental report. A phone QR upload session and repeated uploads have also been demonstrated during development.

The negative results are more important than the interface progress:

- Early grading output behaved like a placeholder and repeatedly showed the same value.
- A damaged card once scored better than a cleaner card, showing that the grading logic was not calibrated.
- Card images were sometimes cropped incorrectly, rotated, or mirrored.
- Automatic identification sometimes selected the wrong Pokémon or wrong printing.
- Pricing was absent or attached to the wrong candidate in some runs.
- Docker caching and old local folders made updates appear missing.
- The current system has not been evaluated against a statistically meaningful set of professionally graded cards.

These results mean the team has demonstrated integration feasibility but has not demonstrated professional grading accuracy. The live demo will present the system as an experimental decision-support PoC and will show failure handling rather than hide uncertainty.

Dan confirmed that a scan-to-report workflow would be a reasonable minimum. He values consistency, visible defect findings, uncertainty, and comparison with professionally graded cards. He would consider a $10-per-card assessment trial, but customer willingness to pay remains untested. His strongest objection is that he has not seen automated grading software convincing enough to trust and sell.

## 6. Value and cost

At four to five customer inquiries per week and Dan's suggested $10 trial price, DeckFlow's initial gross-revenue hypothesis is $40–$50 per week. If the rate continued for 52 weeks, that would be approximately $2,080–$2,600 in annual gross revenue before labor, taxes, payment fees, software costs, and equipment. The team should not present this range as guaranteed revenue.

There may also be value from avoiding poor grading submissions and identifying profitable opportunities, but the team does not yet have enough client data to assign a dollar amount. A single card can have a large value difference between a PSA 9 and PSA 10, yet this does not prove that DeckFlow can predict that difference reliably.

The CPSC 490 PoC has no software-development charge to Game Citi. Expected operating costs for a pilot include employee time, ordinary phone or laptop equipment, hosting if the system moves beyond local Docker, and any paid market-data or model service. The exact production cost is missing because hosting, data licensing, retention, and support requirements have not been selected.

A future 30-day pilot should measure paid assessments, gross revenue, employee minutes per assessment, incremental operating cost, error/retake rate, and net contribution. Game Citi should continue only if the measured benefit exceeds operating cost and Dan considers the reports trustworthy.

## 7. Risks and responsible use

| Risk | Impact | Handling |
|---|---|---|
| Inaccurate grade estimate | A poor grading or pricing decision could lose money. | Label all estimates unofficial, show reasons and uncertainty, request human confirmation, and prevent use as an official appraisal. |
| Insufficient labeled data | Accuracy claims cannot be validated. | Limit the scope, build a controlled evaluation set, record model/rules versions, and report negative results. |
| Poor image quality | Glare, sleeves, angle, blur, or shadows can hide defects. | Validate both images, provide a card-shaped guide, detect failed crops, and request a retake. |
| Wrong card or variant | The displayed market value may be incorrect. | Present ranked candidates and require confirmation when confidence is low; key prices by exact catalog ID and language. |
| Missing or stale market data | The user may rely on an outdated or invented price. | Display source, variant, currency, and availability; cache responsibly; never invent a price. |
| Privacy and retention | Card or customer images could be retained unnecessarily. | Do not require personal information for the PoC, use temporary upload sessions, restrict access, and define deletion before a pilot. |
| Security | Upload endpoints and stored data may be abused. | Validate file types and sizes, use random session identifiers, restrict origins and access, avoid exposing API keys, and log errors without sensitive images. |
| Licensing and terms | Catalog images, pricing data, or training images may not permit reuse. | Use documented APIs, retain source attribution, review terms before production, and do not scrape restricted marketplaces. |
| Automation bias | Employees may treat a confident-looking result as fact. | Keep Dan or an employee as the decision maker and show limitations beside the result. |
| Financial interpretation | A modeled graded value could be mistaken for a verified sale. | Label modeled values clearly and separate them from observed raw-market quotes. |

## 8. Plan and team

### CPSC 490 milestones

| Milestone | Result |
|---|---|
| November 13 | Complete proposal draft on `main` and reviewable GitHub issues for the PoC |
| November 20 | Working PoC evidence, test results, and updated issue status |
| November 30 | Live demo and documented client reaction |
| December 4 | Final proposal and revised CPSC 491 recommendation based on evidence |
| December 7 | Readiness review and rehearsal |

## Github Issues

## DF-01 — Improve Automatic Card Identification Accuracy
**GitHub Issue:** #8

### Why
DeckFlow sometimes identifies the wrong Pokémon card or printing, resulting in incorrect card information and market prices. Improving identification accuracy will help Game Citi TCG obtain more reliable assessment reports.

### What to Do
Improve the existing identification process to match Pokémon cards using their name, set, and collector number.

- Improve matching using available card details.
- Return possible matches when identification is uncertain.
- Allow users to confirm or correct the identified card.
- Ensure the confirmed card information is used in the assessment report.

### Acceptance Criteria
- [ ] Given a clear image of a supported Pokémon card, when identification runs, the correct card appears among the suggested matches.
- [ ] Given two cards with the same name but different sets, when identification runs, the system distinguishes them using available card details.
- [ ] Given multiple possible matches, when the results appear, the user can select the correct card.
- [ ] Given a confirmed card, when the report is generated, the correct name, set, and collector number are displayed.
- [ ] Given no reliable match, when identification fails, the application displays an uncertainty message rather than an incorrect confirmed result.

### Test
1. Prepare 10 supported Pokémon cards from different sets.
2. Include at least two cards with the same name but different printings.
3. Upload each card and record the identification results.
4. Verify that the correct card appears among the suggested matches.
5. Test manual selection and an unsupported card.
6. Record the number of successful identifications.

### Blocked By
DF-02 (#9) — Crop and orient the card before analysis.

### Assignee
TBD

---

## DF-02 — Crop and Orient the Card Before Analysis
**GitHub Issue:** #9

### Why
DeckFlow sometimes processes card images that are incorrectly cropped or rotated. These errors can interfere with card identification and condition grading.

### What to Do
Improve image preprocessing to detect card boundaries, remove unnecessary background, and correct card orientation.

- Detect the card's boundaries.
- Remove unnecessary background.
- Correct the card's orientation.
- Preserve all four corners and edges.
- Request another image when the card cannot be detected.

### Acceptance Criteria
- [ ] Given an image with background surrounding the card, when processed, the application crops the image to the card boundaries.
- [ ] Given a rotated card image, when processed, the application corrects its orientation.
- [ ] Given a card with four visible corners, when cropped, all four corners remain visible.
- [ ] Given an image where the card cannot be detected, when processing runs, the application requests another image.
- [ ] Given the same input image twice, when processed, the resulting crop and orientation are consistent.

### Test
1. Upload a correctly oriented card image.
2. Upload the same card rotated 90 degrees.
3. Upload an image containing additional background.
4. Upload an image where part of the card is missing.
5. Compare the processed images and verify that the card is correctly cropped and oriented.

### Blocked By
None.

### Assignee
TBD

---

## DF-03 — Calibrate the Experimental Condition Grade
**GitHub Issue:** #10

### Why
Previous DeckFlow tests showed that visibly damaged cards sometimes received better condition estimates than cleaner cards. This reduces the reliability of the grading results for Game Citi TCG.

### What to Do
Improve the existing grading calculation so visible defects negatively affect the condition estimate.

- Evaluate available centering, corner, edge, and surface information.
- Adjust the grading calculation to account for detected defects.
- Ensure significant damage negatively affects the condition estimate.
- Make repeated assessments of the same images consistent.
- Display uncertainty when image quality prevents reliable evaluation.

### Acceptance Criteria
- [ ] Given a clean card and a visibly damaged card photographed under comparable conditions, when graded, the damaged card receives a worse condition estimate.
- [ ] Given identical input images, when graded repeatedly, the application produces consistent results.
- [ ] Given detected defects, when grading completes, the report identifies the relevant condition concerns.
- [ ] Given insufficient image quality, when grading runs, the application displays uncertainty rather than a confident estimate.
- [ ] Given a completed assessment, when the grade appears, it is labeled as experimental and unofficial.

### Test
1. Prepare one clean card and one visibly damaged card.
2. Photograph both under the same lighting conditions.
3. Run each card through DeckFlow five times.
4. Record and compare the condition estimates.
5. Verify that the damaged card receives the worse assessment.
6. Confirm that repeated evaluations produce consistent results.

### Blocked By
DF-02 (#9) — Crop and orient the card before analysis.

### Assignee
TBD

---

## DF-04 — Show a Rough Graded Value When Raw Pricing Exists
**GitHub Issue:** #11

### Why
Game Citi TCG needs to understand whether professional grading could potentially increase a card's market value. DeckFlow should provide a rough graded-value estimate while clearly distinguishing it from verified market prices.

### What to Do
Use the existing pricing and grading information to display an estimated graded value when sufficient information is available.

- Use the confirmed card printing.
- Calculate a rough graded-value estimate using the existing estimation logic.
- Display the estimated value separately from raw pricing.
- Clearly label the result as an estimate.
- Handle missing pricing information.

### Acceptance Criteria
- [ ] Given a confirmed card with valid raw pricing and required estimation inputs, when the report loads, a rough graded-value estimate is displayed.
- [ ] Given an estimated graded value, when displayed, the application clearly labels it as an estimate.
- [ ] Given missing required pricing information, when the report loads, the application displays "Estimate unavailable."
- [ ] Given both raw and estimated graded values, when displayed, the two values are clearly distinguishable.
- [ ] Given an unconfirmed card identity, when the report loads, no card-specific graded-value estimate is displayed.

### Test
1. Select a supported Pokémon card with available raw pricing.
2. Generate its assessment report.
3. Verify that the rough graded-value estimate appears.
4. Confirm that the estimate is clearly labeled.
5. Test a card with missing pricing information.
6. Verify that the application displays an unavailable message instead of an unsupported value.

### Blocked By
- DF-03 (#10) — Calibrate the experimental condition grade.
- DF-05 (#12) — Return the correct raw market price and variant.

### Assignee
TBD

---

## DF-05 — Return the Correct Raw Market Price and Variant
**GitHub Issue:** #12

### Why
DeckFlow sometimes returns incorrect or missing market prices, including prices associated with the wrong card printing. Accurate raw pricing is important for Game Citi TCG when evaluating a card's potential value.

### What to Do
Improve the existing pricing lookup so it retrieves market information using the confirmed card's catalog identifier and available variant information.

- Retrieve pricing using the confirmed card's catalog identifier.
- Match the correct card printing and variant.
- Display the pricing source and currency.
- Prevent unrelated card prices from appearing.
- Handle unavailable pricing information.

### Acceptance Criteria
- [ ] Given a confirmed Pokémon card, when pricing is requested, the application uses the correct catalog identifier.
- [ ] Given multiple variants of the same card, when a variant is selected, the corresponding price is displayed.
- [ ] Given available pricing information, when displayed, the report includes the price source and currency.
- [ ] Given unavailable pricing information, when requested, the application displays "Market price unavailable."
- [ ] Given a user changes the confirmed card, when pricing refreshes, the previous card's price is removed.

### Test
1. Select three supported Pokémon cards with available market prices.
2. Record their catalog identifiers.
3. Compare DeckFlow's displayed prices with the corresponding source records.
4. Switch between different cards and variants.
5. Verify that prices update correctly.
6. Test a card without available pricing information.

### Blocked By
DF-01 (#8) — Improve automatic card identification accuracy.

### Assignee
TBD

---

## DF-06 — Keep the Phone QR Upload Session Available
**GitHub Issue:** #13

### Why
DeckFlow allows users to upload card photographs from their phones through a QR-code session. If the session becomes unavailable during an assessment, users may need to restart the upload process.

### What to Do
Improve the existing QR upload functionality so active sessions remain available during an assessment.

- Maintain the active upload session.
- Allow front and back images to be uploaded.
- Associate uploaded images with the correct session.
- Display an understandable message when a session expires.
- Allow the user to create a new session.

### Acceptance Criteria
- [ ] Given an active QR session, when the QR code is scanned, the phone opens the correct upload page.
- [ ] Given an active session, when front and back images are uploaded, both images appear in the correct assessment.
- [ ] Given a user temporarily switches away from the phone browser, when they return within the valid session period, the upload page remains usable.
- [ ] Given an expired session, when an upload is attempted, the application displays a session-expiration message.
- [ ] Given an expired session, when the user requests another QR code, a new upload session is created.

### Test
1. Start DeckFlow on a computer.
2. Generate a QR code.
3. Scan the code using a phone.
4. Upload front and back card images.
5. Temporarily leave the phone browser and return.
6. Verify that the active session remains usable.
7. Test session expiration and renewal.

### Blocked By
None.

### Assignee
TBD

---

## DF-07 — Start the Catalog Automatically on a Clean Computer
**GitHub Issue:** #14

### Why
DeckFlow uses a local Pokémon card catalog for identification. A fresh installation may fail if the catalog has not been initialized. Automating this process will make the application easier to deploy and demonstrate.

### What to Do
Update the application startup process to check whether the local catalog exists and initialize it when necessary.

- Check whether valid catalog data exists.
- Initialize the catalog automatically when required.
- Reuse existing valid catalog data.
- Report catalog initialization failures.
- Document the startup procedure.

### Acceptance Criteria
- [ ] Given a clean installation without catalog data, when DeckFlow starts, the catalog initializes automatically.
- [ ] Given an existing valid catalog, when DeckFlow restarts, the application reuses the available data.
- [ ] Given a catalog initialization failure, when startup runs, the application reports the error.
- [ ] Given successful initialization, when a supported card is searched, its catalog record can be retrieved.
- [ ] Given the documented startup instructions, when followed on a clean supported computer, the application starts without requiring manual catalog initialization.

### Test
1. Prepare a clean Docker environment.
2. Remove previously generated local catalog data.
3. Start DeckFlow using the documented startup command.
4. Verify that the catalog initializes automatically.
5. Restart the application.
6. Confirm that existing catalog data is reused.
7. Simulate a catalog initialization failure and verify the error message.

### Blocked By
None.

### Assignee
TBD

---

## DF-08 — Prevent Stale Containers and Browser Assets From Hiding Updates
**GitHub Issue:** #15

### Why
During development, DeckFlow sometimes displayed outdated application behavior because of Docker caching or stale browser assets. This can create confusion during testing and demonstrations.

### What to Do
Improve the build and deployment workflow so updated application code appears after rebuilding.

- Review Docker build and startup configuration.
- Ensure updated application files are included in new builds.
- Prevent stale frontend assets from hiding changes.
- Document the correct rebuild procedure.
- Verify the application runs the expected version.

### Acceptance Criteria
- [ ] Given a frontend code change, when the application is rebuilt and refreshed, the updated interface appears.
- [ ] Given a backend code change, when the application is rebuilt, the updated behavior is available.
- [ ] Given an outdated container, when the documented rebuild procedure runs, the latest application version starts.
- [ ] Given a clean computer, when the documented deployment instructions are followed, the expected application version loads.
- [ ] Given a build failure, when startup is attempted, the failure is reported rather than silently displaying an outdated application.

### Test
1. Make a small visible frontend change.
2. Rebuild the Docker application.
3. Refresh the browser and verify the change appears.
4. Make a small backend change.
5. Rebuild and verify the updated backend behavior.
6. Repeat the process in a clean Docker environment.

### Blocked By
None.

### Assignee
TBD

---

## DF-09 — Keep One Clear Grading Workflow in the Interface
**GitHub Issue:** #16

### Why
Game Citi TCG needs a simple and consistent process for evaluating Pokémon cards. Multiple grading paths or confusing interface elements can make DeckFlow difficult to use.

### What to Do
Organize the existing interface around one primary assessment workflow:

**Upload Images → Identify Card → Confirm Printing → Analyze Condition → Display Pricing → Generate Report**

- Remove or clearly separate duplicate grading actions.
- Guide users through each step.
- Display errors and uncertainty messages.
- Present identification, condition, and pricing information together.
- Allow users to begin another assessment.

### Acceptance Criteria
- [ ] Given the DeckFlow home screen, when a user begins an assessment, one clear primary grading action is available.
- [ ] Given valid front and back images, when uploaded, the user can proceed to card identification.
- [ ] Given identification candidates, when displayed, the user can confirm the correct printing.
- [ ] Given a confirmed card, when analysis completes, the report displays available condition and pricing information.
- [ ] Given a processing error, when it occurs, the interface displays an understandable message.
- [ ] Given a completed report, when the user starts another assessment, the previous card's results do not carry over.

### Test
1. Open DeckFlow in a fresh browser session.
2. Begin a new card assessment.
3. Upload front and back images.
4. Confirm the identified card.
5. Generate the assessment report.
6. Verify that available grading and pricing information appears.
7. Start another assessment and verify that previous results are cleared.
8. Repeat with invalid images to verify error handling.

### Blocked By
- DF-01 (#8) — Improve automatic card identification accuracy.
- DF-03 (#10) — Calibrate the experimental condition grade.
- DF-05 (#12) — Return the correct raw market price and variant.
- DF-06 (#13) — Keep the phone QR upload session available, if phone capture is used.

### Assignee
TBD

### Team ownership

- **Raul Munoz, Team Lead:** schedule, integration, Docker demo readiness, and final merge to `main`.
- **Jovanny Reyes, Client Lead:** client communication, demo feedback, and business-value evidence.
- **Isaac Parada, Technical Lead:** backend integration, image processing, identification, condition-estimate tests, and technical evidence.
- **Anthony Jimenez, Writing Lead:** proposal coordination, source review, issue/document consistency, and final proofreading.

The GitHub issues are the detailed CPSC 490 work plan. Each issue identifies one result, owner, acceptance criteria, test, and failure cases. Work counts as done only when every acceptance item has evidence attached to the issue or linked pull request. Work that cannot be completed or validated in 490 will be reported as a finding, not silently moved into the PoC definition of done.

## 9. Sources and authorship

### Project sources

- [Product Requirements Document](prd.md)
- [System Design](design.md)
- [Competitive Brief](competitive_brief.md)
- [Domain and Decision Memo](memo.md)
- [Client Discovery Interview](ClientConversation.md)
- [Project Brief and Open Questions](brief.md)
- Game Citi TCG website: <https://www.gamecititcg.com/>

The proposal uses client figures only when they appear in the interview notes. The $2,080–$2,600 annual range is an arithmetic scenario based on four to five weekly inquiries at $10 each; it is not a validated forecast. External market-size, vendor-price, professional-grading-fee, and marketplace-fee claims require source verification before the final proposal.

### Authorship and AI use

- **Executive summary and value/cost:** proposed owner is Jovanny Reyes, with Raul Munoz review.
- **Client problem and evidence:** proposed owner is Jovanny Reyes.
- **Options and competitive discussion:** proposed owner is Anthony Jimenez.
- **Solution, risks, and technical plan:** proposed owner is Isaac Parada.
- **Final integration and approval request:** proposed owner is Raul Munoz.

The team must confirm these assignments and replace this note with the final authorship record. AI tools were used to organize existing repository evidence, convert requirements into an initial proposal structure, and edit wording. Team members remain responsible for checking every claim, source, calculation, acceptance criterion, and technical statement. AI-generated text is not treated as client evidence and no unsupported metric is presented as fact.
