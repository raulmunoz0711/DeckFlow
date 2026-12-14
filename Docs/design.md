# Responsibilities

- **Team Lead: Raul Munoz**
  - Keeps the team on schedule and handles the final push to the main branch.
- **Client Lead: Jovanny Reyes**
  - Communicates with Game Citi TCG and makes sure the project meets the client's needs.
- **Technical Lead: Isaac Parada**
  - Reviews code, checks how the components connect, and makes sure the final system works.
- **Writing Lead: Anthony Jimenez**
  - Organizes project documents, checks writing deadlines, and reviews documents before they are submitted.

# Technology Stack

## Frontend

**React Native, Expo, and React Native Web**

- Provide the user interface for employees to scan trading cards and view assessment results.
- Allow employees to capture or upload photographs of the front and back of a trading card through compatible browsers.
- Provide guided camera alignment and automatic photographic capture when supported.
- Allow employees to manually adjust card alignment and retake photographs when necessary.
- Allow employees to connect their phone to the desktop application using a QR code.
- Display card identification, estimated grades, detected defects, market prices, and recent assessments.
- Provide photographic previews and enlarged inspection views through the web interface.

## Backend

**Python with FastAPI**

- Receive image submissions from the frontend.
- Validate uploaded files and coordinate image processing, card identification, grading, condition analysis, and market pricing.
- Support guided photographic capture through card boundary detection and alignment validation.
- Generate assessment reports and return the results to the frontend.
- Manage mobile upload sessions and recent assessment history.
- Provide API endpoints that connect the frontend to the backend components.
- Retain experimental video-processing functionality for future development.

## Image and Video Processing

**OpenCV and NumPy**

- Process submitted front and back photographs.
- Evaluate image quality based on sharpness, glare, and lighting.
- Detect card boundaries and correct card orientation and perspective.
- Support automatic and manual card alignment.
- Measure centering and evaluate potential corner damage, edge wear, whitening, and visible surface defects.
- Prepare photographic previews for condition inspection.
- Support experimental video frame extraction for future development.

The current demonstration primarily uses photographic submissions rather than video-based scanning.

## Card Identification

**Tesseract OCR and TCGdex**

- Extract text from submitted card photographs using optical character recognition.
- Identify potential card names and collector numbers.
- Compare extracted information against the local TCGdex card catalog.
- Allow employees to provide card details or select a matching card when automatic identification is uncertain.

## Artificial Intelligence and Grading

**Computer Vision and Experimental AI-Assisted Analysis**

- Use computer vision measurements to estimate the visible condition of the card.
- Evaluate submitted front and back photographs.
- Analyze centering, corner damage, edge wear, whitening, and potential surface defects.
- Support consistent grading through repeat-assessment handling.
- Display available condition measurements and image-quality information.
- Generate an unofficial grade from 1 to 10.

The current grading system is experimental and has not been validated as a professional grading model.

## 3D Card Visualization

**Experimental Textured Card Visualization**

- Provide a textured card preview using submitted front and back photographs when available.
- Allow employees to visually inspect the card alongside the assessment report.
- Provide additional photographic inspection views for manual condition review.
- Investigate advanced 3D scanning as a future method of improving defect detection.

The current textured card preview is intended for visual presentation and does not measure actual physical depth, thickness, or surface geometry.

Due to technical implementation challenges, advanced 3D scanning is currently marked as under construction and is not part of the active grading pipeline.

## Database

**SQLite**

- Store supported trading card information in a local catalog.
- Store and cache available market-price information.
- Allow the backend to search for card names, sets, collector numbers, and supported printings.

Assessment reports and mobile upload sessions are currently maintained in backend memory rather than a permanent assessment database.

## Market Information

**TCGdex and TCGplayer Market Data**

- Retrieve available raw market prices for identified trading cards.
- Use the card's catalog identifier to request market information for the correct printing.
- Cache available market prices to reduce unnecessary API requests.
- Calculate rough graded-value estimates using the raw market price and estimated grade.
- Display the pricing source and indicate when market information is unavailable.

The graded-value estimate is an approximation and does not represent verified professional graded-card sales.

## Deployment and Networking

**Docker, Docker Compose, Nginx, and Cloudflare Tunnel**

- Use Docker to package the frontend and backend with their required dependencies.
- Use Docker Compose to run and connect the application services.
- Use Nginx as a reverse proxy to route frontend and backend requests.
- Use Cloudflare Tunnel to provide a public connection for phone-based card submissions.
- Support HTTPS connectivity for live browser camera functionality.
- Allow employees to access the desktop interface and connect a phone through a QR code.

# System Workflow

1. Employee opens DeckFlow using a store computer or compatible phone browser.
2. Employee selects the guided photographic scanning option or connects a phone through a QR code.
3. Employee captures or uploads photographs of the front and back of a trading card.
4. The system provides visual alignment guidance and supports automatic capture when available.
5. The backend validates the submitted images, detects card boundaries, and corrects card orientation and perspective.
6. The system identifies the card's name, set, and version using OCR and catalog information.
7. The grading component analyzes the submitted photographs and calculates an unofficial condition grade.
8. The system generates front and back photographic previews and enlarged inspection views.
9. The condition-analysis component evaluates potential corner damage, edge wear, whitening, centering issues, and visible surface defects.
10. The system retrieves available market information and calculates a rough graded-value estimate.
11. Employee views the assessment report, confirms the correct card when necessary, and inspects its visible condition.
12. The assessment is added to the recent assessment history.

# Design Diagrams

These diagrams show the current DeckFlow design based on guided photographic capture, image processing, grading, pricing, and condition visualization. Advanced 3D scanning remains a future development objective and is not part of the current grading pipeline.

The diagrams can be edited directly in this Markdown file and displayed by GitHub.

## Design 1: System Context

Shows who uses DeckFlow and which external services support its functionality.

```mermaid
flowchart LR
    Employee["Game Citi TCG Employee"]
    Desktop["Store Computer"]
    Phone["Employee Phone"]
    DeckFlow["DeckFlow System"]
    TCGdex["TCGdex / TCGplayer Market Data"]

    Employee --> Desktop
    Employee --> Phone
    Desktop -->|"Assessment request"| DeckFlow
    Phone -->|"Front and back photographs"| DeckFlow
    DeckFlow -->|"Grade, defects, inspection views and prices"| Desktop
    DeckFlow -->|"Card and price lookup"| TCGdex
    TCGdex -->|"Available card and market data"| DeckFlow
```

## Design 2: Application and Backend Components

Shows how the frontend, backend, image-processing components, grading system, and market services communicate.

```mermaid
flowchart TD
    Employee["Game Citi TCG Employee"]
    Frontend["React Native / Expo Web"]
    Gateway["Nginx Gateway"]
    API["FastAPI Backend"]
    Images["OpenCV Image Processing"]
    Alignment["Card Detection and Alignment"]
    OCR["Tesseract OCR and Card Identification"]
    Catalog[("SQLite Card Catalog")]
    Grade["Condition Grading"]
    Preview["Photographic Preview Generation"]
    Defects["Visible Defect Analysis"]
    Pricing["Market Pricing"]
    Provider["TCGdex API"]
    Cache[("SQLite Price Cache")]
    Report["Assessment Report"]
    Viewer["Photographic Inspection Viewer"]
    History["In-Memory Assessment History"]

    Employee --> Frontend
    Frontend -->|"Front and back photographs"| Gateway
    Gateway --> API
    API --> Images
    Images --> Alignment
    Alignment --> OCR
    OCR <--> Catalog
    Alignment --> Grade
    Alignment --> Preview
    Alignment --> Defects
    OCR --> Pricing
    Pricing <--> Provider
    Pricing <--> Cache
    OCR --> Report
    Grade --> Report
    Preview --> Report
    Defects --> Report
    Pricing --> Report
    Report --> History
    Report -->|"Assessment response"| API
    API --> Gateway
    Gateway --> Frontend
    Frontend --> Viewer
    Frontend --> Employee
```

## Design 3: Application Screen Flow

Shows the main user journey from starting an assessment to reviewing the results.

```mermaid
flowchart TD
    Home["Home - Start Assessment"]
    Method{"Select Capture Method"}
    Desktop["Capture or Upload on Computer"]
    Phone["Scan QR Code and Use Phone"]
    Capture["Capture Front and Back Photographs"]
    Check{"Images Valid and Usable?"}
    Retake["Adjust Alignment or Retake Photos"]
    Processing["Processing Card Images"]
    Analysis["Card Identification and Grading"]
    Results["Assessment Report"]
    Confirm{"Correct Card Identified?"}
    Select["Select Available Candidate or Enter Card Details"]
    Viewer["Photographic Condition Inspection"]
    Details["Grade, Defects, Prices and Warnings"]
    History["Recent Assessments"]

    Home --> Method
    Method --> Desktop
    Method --> Phone
    Desktop --> Capture
    Phone --> Capture
    Capture --> Check
    Check -->|"No"| Retake
    Retake --> Capture
    Check -->|"Yes"| Processing
    Processing --> Analysis
    Analysis --> Results
    Results --> Confirm
    Confirm -->|"No"| Select
    Select --> Results
    Confirm -->|"Yes"| Viewer
    Viewer --> Details
    Details --> History
    History --> Home
```

## Design 4: Image Processing and Grading Pipeline

Shows how submitted photographs are converted into condition measurements, an estimated grade, and photographic inspection views.

```mermaid
flowchart TD
    Front["Front Photograph"]
    Back["Back Photograph"]
    Validate["Validate Image Format and Size"]
    Detect["Detect Card Boundaries"]
    Quality["Evaluate Sharpness, Glare and Lighting"]
    Check{"Card Alignment Suitable?"}
    Adjust["Manual Alignment or Retake"]
    Orient["Crop and Correct Orientation"]
    Analyze["Analyze Front and Back Images"]
    Grade["Calculate Unofficial Grade"]
    Preview["Generate Photographic Previews"]
    Inspection["Prepare Enlarged Inspection Views"]
    Defects["Evaluate Potential Visible Defects"]
    Report["Assessment Report"]

    Front --> Validate
    Back --> Validate
    Validate --> Detect
    Detect --> Check
    Check -->|"No"| Adjust
    Adjust --> Detect
    Check -->|"Yes"| Orient
    Orient --> Quality
    Quality --> Analyze
    Analyze --> Grade
    Orient --> Preview
    Preview --> Inspection
    Analyze --> Defects
    Grade --> Report
    Inspection --> Report
    Defects --> Report
```

## Design 5: Deployment Architecture

Shows how the Docker services communicate and how the employee's phone connects to DeckFlow.

```mermaid
flowchart TD
    Desktop["Desktop Browser"]
    Phone["Phone Browser"]
    Tunnel["Cloudflare Tunnel"]
    Gateway["Nginx Gateway"]
    Frontend["Expo Frontend - Port 5173"]
    Backend["FastAPI Backend - Port 8000"]
    Database[("Local SQLite Databases")]
    Models[("Optional AI Model Cache")]
    TCGdex["TCGdex API"]

    Desktop -->|"Local Application Connection"| Gateway
    Phone -->|"HTTPS QR Upload Link"| Tunnel
    Tunnel --> Gateway
    Gateway -->|"Frontend Requests"| Frontend
    Gateway -->|"API Requests"| Backend
    Backend <--> Database
    Backend <--> Models
    Backend <--> TCGdex
```

# Image Capture and Processing

- Allow employees to capture or upload photographs of the front and back of a trading card.
- Support JPEG, PNG, and WebP image formats.
- Provide visual alignment guides during supported live camera capture.
- Detect card boundaries while the employee positions the card.
- Automatically capture photographs when the card is sufficiently aligned and stable.
- Allow manual photographic capture when automatic capture is unavailable.
- Allow employees to adjust card corners and alignment manually.
- Require separate front and back photographs before completing an assessment.
- Evaluate image quality using sharpness, glare, and lighting measurements.
- Correct card orientation and perspective before analysis.
- Generate prepared card images for identification and condition analysis.
- Return an appropriate error or retake recommendation when submitted images cannot be processed reliably.

Employees should photograph cards using adequate lighting, a plain dark background, and camera angles that keep all four corners visible.

The backend retains experimental video-processing functionality, but video submission and advanced 3D scanning are not required for the current demonstration.

# Card Identification

- Use the submitted front photograph to identify the card's name, set, and version.
- Use Tesseract OCR to extract card text and collector numbers.
- Compare extracted card information against the local TCGdex catalog.
- Use available name and collector-number information to identify potential card candidates.
- Allow employees to manually search for a card when automatic identification is uncertain.
- Allow employees to provide card details manually.
- Allow employees to select the correct printing when multiple candidates are available.
- **PRD target:** Identify at least 90% of supported cards correctly.

# Card Pre-Grading

- Analyze submitted photographs of both the front and back of a trading card.
- Evaluate centering, corner damage, edge wear, whitening, and potential surface defects.
- Use computer vision measurements to generate an experimental condition grade.
- Calculate the estimated grade based on available visible condition measurements.
- Display available condition scores and centering measurements.
- Support repeat-assessment handling to improve grading consistency.
- Display potential defects and indicate uncertainty in the assessment.
- Warn employees when poor image quality or lighting limits the reliability of the grade.
- Avoid treating an unassessable surface as proof that the card is undamaged.
- **PRD target:** At least 85% of estimated grades must be within one grade of a known professional grade.
- **PRD target:** At least 95% of repeated valid scans of the same card should produce the same grade.
- Grades are unofficial and do not replace PSA, TAG, CGC, or other professional graders.

Guided photographic capture is intended to improve the quality and consistency of the images used for grading. Whether this produces more accurate and consistent grades must be established through testing.

# Defect Detection and Mapping

- Analyze submitted photographs to evaluate potential visual defects.
- Examine the card borders for possible whitening and edge wear.
- Evaluate corner condition and potential corner damage.
- Measure card centering using prepared front and back images.
- Evaluate visible surface irregularities and potential scratches.
- Consider lighting, reflections, and image quality when evaluating visible surface evidence.
- Provide enlarged photographic inspection views for manual review.
- Display condition measurements and potential defect information in the assessment report.
- Warn employees when visible condition evidence is insufficient for a reliable assessment.

Reported findings indicate possible defects and should not be treated as verified physical damage. Photographic inspection views help employees manually examine the card but do not provide measured physical defect maps.

Reliable localization of scratches, dents, creases, and other surface defects remains a future development objective.

# Market Pricing

- Use TCGdex to look up the identified card.
- Retrieve available TCGplayer USD market-price information.
- Match pricing information to the identified card printing.
- Cache available market-price information in SQLite for up to 12 hours before requesting an updated price.
- Calculate a rough graded-value estimate using the raw market price and estimated grade.
- Display the market-price source.
- Indicate when cached or older market information is being used.
- Allow employees to select another candidate card and retrieve its corresponding price.
- Inform employees when market pricing is unavailable.

Estimated graded values are calculated using a rough pricing model and are not verified professional graded-card sales.

# Selling Time Frame

- Use historical market prices, if available, to investigate price trends in future versions.
- Compare recent prices with older prices to determine whether a selling-time recommendation can be supported.
- Do not make a timing recommendation when sufficient historical market data is unavailable.
- Display an unavailable market-trend status in the current implementation.
- The team still needs to choose and validate an appropriate trend-analysis method.

Dynamic selling-window recommendations remain a future development objective.

# Assessment Report

- Display the card's name, set, collector number, and version.
- Show the unofficial estimated grade.
- Display condition information and available condition scores.
- Show centering measurements and potential defect information.
- Display image-quality information and relevant retake recommendations.
- Display front and back card previews.
- Provide enlarged photographic inspection views for manual review.
- Display a textured card preview when available.
- Clearly distinguish visual presentation from actual physical condition measurements.
- Show available raw market value and rough graded-value estimates.
- Display market-price sources and relevant warnings.
- Indicate when historical market-trend recommendations are unavailable.
- Allow employees to select the correct card when multiple identification candidates exist.
- Add completed assessments to the recent assessment history.