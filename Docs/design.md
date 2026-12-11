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
- Allow employees to record or upload videos of the front and back of a trading card through compatible browsers.
- Allow employees to connect their phone to the desktop application using a QR code.
- Display card identification, estimated grades, detected defects, market prices, and recent assessments.
- Support interactive 3D card visualization through the web interface.

## Backend

**Python with FastAPI**

- Receive video and image submissions from the frontend.
- Validate uploaded files and coordinate video processing, card identification, grading, defect mapping, and market pricing.
- Generate assessment reports and return the results to the frontend.
- Manage mobile upload sessions and recent assessment history.
- Provide API endpoints that connect the frontend to the backend components.

## Image and Video Processing

**OpenCV and NumPy**

- Extract individual frames from submitted videos.
- Evaluate frame quality based on sharpness, glare, and lighting.
- Detect card boundaries and correct card orientation and perspective.
- Select suitable frames from different moments in each video.
- Measure centering and evaluate potential corner damage, edge wear, whitening, and visible surface defects.
- Analyze multiple frames to generate a more representative condition estimate.

## Card Identification

**Tesseract OCR and TCGdex**

- Extract text from selected video frames using optical character recognition.
- Identify potential card names and collector numbers.
- Compare extracted information against the local TCGdex card catalog.
- Allow employees to provide card details or select a matching card when automatic identification is uncertain.

## Artificial Intelligence and Grading

**Computer Vision and Experimental CLIP Integration**

- Use computer vision measurements to estimate the physical condition of the card.
- Evaluate selected front and back frames instead of relying on a single photograph.
- Calculate a median grade from the selected frame assessments.
- Support experimental AI-assisted condition analysis through the optional CLIP model.
- Generate an unofficial grade from 1 to 10.

The current grading system is experimental and has not been validated as a professional grading model.

## 3D Card Visualization

**Three.js and WebGL**

- Generate an interactive 3D representation of the scanned trading card.
- Apply textures extracted from the submitted front and back videos.
- Allow employees to rotate and zoom in on the card.
- Display highlighted regions of potential back-border whitening.
- Provide an additional way for employees to inspect the card and understand the assessment results.

The current model uses standard trading card dimensions of 63 mm by 88 mm and a nominal thickness of 0.3 mm. These dimensions are not measured directly from the physical card.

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
- Allow employees to access the desktop interface and connect a phone through a QR code.

# System Workflow

1. Employee opens DeckFlow using a store computer or compatible phone browser.
2. Employee records or uploads separate videos of the front and back of a trading card.
3. Backend validates the submitted videos.
4. OpenCV extracts frames and evaluates their quality.
5. The system detects card boundaries, corrects orientation, and selects suitable frames.
6. The system identifies the card's name, set, and version using OCR and catalog information.
7. The grading component analyzes the selected frames and calculates an unofficial condition grade.
8. The system generates a textured 3D representation of the card using captured front and back images.
9. The defect-mapping component identifies potential back-border whitening regions.
10. The system retrieves available market information and calculates a rough graded-value estimate.
11. Employee views the assessment report, confirms the correct card when necessary, and interacts with the 3D representation.
12. The assessment is added to the recent assessment history.

# Design Diagrams

These diagrams show the current DeckFlow design based on the video-processing, grading, pricing, and 3D visualization components. The diagrams can be edited directly in this Markdown file and displayed by GitHub.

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
    Phone -->|"Front and back videos"| DeckFlow
    DeckFlow -->|"Grade, defects, 3D model and prices"| Desktop
    DeckFlow -->|"Card and price lookup"| TCGdex
    TCGdex -->|"Available card and market data"| DeckFlow
```

## Design 2: Application and Backend Components

Shows how the frontend, backend, video-processing components, grading system, and market services communicate.

```mermaid
flowchart TD
    Employee["Game Citi TCG Employee"]
    Frontend["React Native / Expo Web"]
    Gateway["Nginx Gateway"]
    API["FastAPI Backend"]
    Video["OpenCV Video Processing"]
    Frames["Selected Card Frames"]
    OCR["Tesseract OCR and Card Identification"]
    Catalog[("SQLite Card Catalog")]
    Grade["Multi-Frame Grading"]
    Model["Textured 3D Model Generation"]
    Defects["Defect Mapping"]
    Pricing["Market Pricing"]
    Provider["TCGdex API"]
    Cache[("SQLite Price Cache")]
    Report["Assessment Report"]
    Viewer["Three.js 3D Viewer"]
    History["In-Memory Assessment History"]

    Employee --> Frontend
    Frontend -->|"Front and back videos"| Gateway
    Gateway --> API
    API --> Video
    Video --> Frames
    Frames --> OCR
    OCR <--> Catalog
    Frames --> Grade
    Frames --> Model
    Frames --> Defects
    OCR --> Pricing
    Pricing <--> Provider
    Pricing <--> Cache
    OCR --> Report
    Grade --> Report
    Model --> Report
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
    Desktop["Record or Upload on Computer"]
    Phone["Scan QR Code and Use Phone"]
    Capture["Submit Front and Back Videos"]
    Check{"Videos Valid and Usable?"}
    Retake["Show Error or Request New Videos"]
    Processing["Processing Video Frames"]
    Analysis["Card Identification and Grading"]
    Results["Assessment Report"]
    Confirm{"Correct Card Identified?"}
    Select["Select Available Candidate or Retry with Card Hint"]
    Viewer["Interactive 3D Card Viewer"]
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

## Design 4: Video Processing and Grading Pipeline

Shows how submitted videos are converted into condition measurements, an estimated grade, and a textured 3D model.

```mermaid
flowchart TD
    Front["Front Video"]
    Back["Back Video"]
    Validate["Validate Video Format and Size"]
    Extract["Extract Video Frames"]
    Detect["Detect Card Boundaries"]
    Quality["Evaluate Sharpness, Glare and Lighting"]
    Select["Select Suitable Frames"]
    Orient["Crop and Correct Orientation"]
    Analyze["Analyze Selected Front and Back Frames"]
    Grade["Calculate Median Grade"]
    Texture["Extract Front and Back Textures"]
    Model["Generate Nominal 3D Card Model"]
    Defects["Identify Possible Whitening Regions"]
    Report["Assessment Report"]

    Front --> Validate
    Back --> Validate
    Validate --> Extract
    Extract --> Detect
    Detect --> Quality
    Quality --> Select
    Select --> Orient
    Orient --> Analyze
    Analyze --> Grade
    Orient --> Texture
    Texture --> Model
    Orient --> Defects
    Grade --> Report
    Model --> Report
    Defects --> Report
```

## Design 5: Deployment Architecture

Shows how the Docker services communicate and how the employee's phone connects to DeckFlow.

```mermaid
flowchart TD
    Desktop["Desktop Browser"]
    Phone["Phone Browser"]
    Tunnel["Cloudflare Tunnel"]
    Gateway["Nginx Gateway - Port 8080"]
    Frontend["Expo Frontend - Port 5173"]
    Backend["FastAPI Backend - Port 8000"]
    Database[("Local SQLite Databases")]
    Models[("AI Model Cache")]
    TCGdex["TCGdex API"]

    Desktop -->|"localhost:5173"| Gateway
    Phone -->|"Public QR Upload Link"| Tunnel
    Tunnel --> Gateway
    Gateway -->|"Frontend Requests"| Frontend
    Gateway -->|"API Requests"| Backend
    Backend <--> Database
    Backend <--> Models
    Backend <--> TCGdex
```

# Video Capture and Processing

- Allow employees to record or upload separate videos of the front and back of a trading card.
- Support MP4, MOV, and WebM video formats, subject to available browser and backend decoding support.
- Limit each uploaded video to 30 MB.
- Limit browser-recorded videos to approximately 15 seconds.
- Allow backend processing of uploaded videos up to 30 seconds, 4K resolution, and 60 frames per second.
- Extract video frames at a target sampling rate of approximately three frames per second.
- Evaluate frame quality using sharpness, glare, and lighting measurements.
- Detect card boundaries before selecting suitable frames.
- Select up to five usable frames from each side of the card.
- Use frames from different moments in the recording.
- Correct card orientation and perspective before analysis.
- Return an error when no complete card can be detected or when a video cannot be processed.

Employees should record cards using adequate lighting, a plain dark background, and recording angles that keep all four corners visible.

# Card Identification

- Use selected frames extracted from the front video to identify the card's name, set, and version.
- Use Tesseract OCR to extract card text and collector numbers.
- Compare extracted card information against the local TCGdex catalog.
- Evaluate identification results from up to three selected front frames.
- Use repeated matching results to determine potential card candidates.
- Require card name and collector-number evidence for automatic video identification.
- Allow employees to provide card details manually when automatic identification is uncertain.
- Allow employees to select the correct printing when multiple candidates are available.
- **PRD target:** Identify at least 90% of supported cards correctly.

# Card Pre-Grading

- Analyze selected frames from both the front and back videos.
- Evaluate centering, corner damage, edge wear, whitening, and potential surface defects.
- Use computer vision measurements to generate an experimental condition grade.
- Calculate individual grades using selected front and back frame pairs.
- Calculate the median of the individual grades to generate the final estimated grade.
- Round the estimated grade to the nearest half-grade increment.
- Calculate representative condition scores and centering measurements across the selected frames.
- Display detected defects and indicate uncertainty in the assessment.
- Include the number of video frames analyzed in the assessment report.
- **PRD target:** At least 85% of estimated grades must be within one grade of a known professional grade.
- **PRD target:** At least 95% of repeated valid scans of the same card should produce the same grade.
- Grades are unofficial and do not replace PSA, TAG, CGC, or other professional graders.

Using multiple video frames is intended to reduce reliance on a single image. Whether this produces more accurate and consistent grades must be established through testing.

# 3D Card Model Generation

The system generates an interactive 3D representation using actual card textures extracted from the submitted videos.

The backend provides the following model information:

- Standard card width of 63 mm.
- Standard card height of 88 mm.
- Nominal card thickness of 0.3 mm.
- Front texture extracted from the selected front video frame.
- Back texture extracted from the selected back video frame.
- Geometry type identifying the model as a nominal textured mesh.

The frontend uses Three.js to render the model and provide interactive controls.

Employees can:

- Rotate the card to inspect its front and back.
- Zoom in and out.
- View highlighted regions of potential defects.
- Compare visual condition information with the assessment report.

The current system generates a textured model using standard card dimensions rather than performing a measured reconstruction of the card's physical geometry. Actual thickness, surface depth, edge geometry, and physical indentations are not measured.

Future development may investigate additional methods for measuring physical surface irregularities.

# Defect Detection and Mapping

- Analyze selected video frames to evaluate potential visual defects.
- Examine the back borders of the card for possible whitening.
- Compare whitening regions across multiple selected back frames.
- Require repeated observations before generating a highlighted region.
- Calculate normalized coordinates for candidate defect regions.
- Display candidate regions as red overlays on the interactive 3D card model.
- Display additional condition measurements and detected defect information in the assessment report.

Highlighted regions indicate possible defects and should not be treated as verified physical damage. The current 3D overlay primarily focuses on possible back-border whitening.

Reliable localization of scratches, dents, creases, and other surface defects remains a future development objective.

# Market Pricing

- Use TCGdex to look up the identified card.
- Retrieve available TCGplayer USD market-price information.
- Match pricing information to the identified card printing.
- Cache market-price information in SQLite for up to 12 hours before requesting an updated price.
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
- Show centering measurements and detected defect information.
- Display the number of video frames analyzed.
- Display front and back card previews.
- Display an interactive 3D representation of the scanned card.
- Allow the employee to rotate and zoom in on the 3D model.
- Display highlighted regions of potential defects on the 3D model.
- Show available raw market value and rough graded-value estimates.
- Display market-price sources and relevant warnings.
- Indicate when historical market-trend recommendations are unavailable.
- Allow employees to select the correct card when multiple identification candidates exist.
- Add completed assessments to the recent assessment history.