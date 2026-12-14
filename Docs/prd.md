# 1. Overview

DeckFlow is a TCG card pre-grading system that uses guided photographic capture to scan trading cards, evaluate visual defects, and provide an unofficial grade estimation. The system processes photographs of the front and back of a card using computer vision to evaluate its condition and allows users to inspect potential defects through photographic previews.

DeckFlow will also provide market-price information and estimated graded values to help users make informed decisions about grading and selling their cards.

# 2. Purpose and value

The purpose of DeckFlow is to help Game Citi TCG make informed decisions on the grading potential and value of their cards.

Currently, Game Citi TCG manually evaluates trading cards to determine their condition and whether submitting them for professional grading would be worthwhile. This process requires employees to inspect physical defects and research potential card values.

DeckFlow aims to improve this process by using guided photographic capture, computer vision-based condition analysis, consistent pre-grading estimates, and current market valuations. Guided capture allows the system to obtain properly aligned card images and improve the quality and consistency of condition assessments.

The system could provide value to Game Citi TCG by reducing the time required to evaluate cards, improving pricing decisions, identifying potentially profitable grading opportunities, and creating an opportunity to offer paid pre-grading assessments to customers.

# 3. Objectives and success metrics

DeckFlow's primary objective is to help Game Citi TCG generate additional revenue through paid card assessments while improving the efficiency and consistency of its card evaluation process.

An additional objective is to determine whether guided photographic capture provides more reliable and consistent condition assessments by improving image quality and card alignment.

## Success Metrics

- Achieve at least 85% of estimated grades within one grade level of known professional grading results.
- Correctly identify at least 90% of supported trading cards.
- Provide price estimates that reflect available market data for the identified card.
- Generate an assessment report within a target of 15 seconds after valid images are uploaded.
- Successfully capture and process aligned front and back photographs using the guided scanning interface.
- Demonstrate whether guided photographic capture improves defect detection and grading consistency.

These metrics are development and validation targets and do not represent confirmed results.

# 4. User personas

The primary user is an employee or owner at Game Citi TCG who assists customers who bring in cards for card evaluations. The employees work a regular wage, and this would not increase their wage and instead would fall under their existing job responsibilities.

The employees have general technical knowledge and have an onsite computer they can use. Their responsibility will be to use their phone or store laptop to capture or upload photographs of the front and back of a card, confirm the card's identity, inspect its condition, and review the assessment report.

The secondary user is the card shop owner, who can use the assessment results and market-price information to make informed decisions about purchasing, grading, and selling trading cards.

# 5. Features and user stories

## Feature 1: Card identification

User story: As a Game Citi employee, I want to scan a trading card so that I can identify its exact name, set, and version.

The system will use optical character recognition and available card catalog information to identify the card and allow the user to confirm its identity. Users can manually provide card details when automatic identification is uncertain.

## Feature 2: Guided card scanning

User story: As a Game Citi employee, I want to capture or upload photographs of the front and back of a trading card using a guided scanning interface so that the system can accurately evaluate the card's condition.

The system will provide visual alignment guides, detect card boundaries, and support automatic image capture when available. Users can manually capture photographs, adjust card alignment, or retake images when necessary.

Users can also connect their phone to the desktop application using a QR code to capture and submit card photographs.

## Feature 3: Unofficial pre-grading

User story: As a Game Citi employee, I want to submit photographs of a card and receive an estimated grade so that I can determine whether professional grading may be worthwhile.

The system will evaluate visible card characteristics, including centering, corners, edges, whitening, and potential surface defects, to generate an unofficial condition grade.

## Feature 4: Card visualization and inspection

User story: As a Game Citi employee, I want to view and inspect detailed representations of a trading card so that I can better understand its condition and assessment results.

The system will display front and back photographic previews and provide enlarged inspection views of the card. Users can manually inspect areas of the card that may contain visible defects.

Any available textured card preview is intended for visual presentation and does not measure physical depth or contribute to the estimated grade.

Advanced 3D scanning remains under development and is not part of the current grading workflow.

## Feature 5: Defect detection and visualization

User story: As a Game Citi employee, I want the system to identify potential defects so that I can understand which characteristics of the card may affect its estimated grade.

The system will evaluate potential visual defects and display available condition measurements and defect information in the assessment report. Photographic inspection views will allow users to manually examine areas of the card.

Detected defects remain experimental and should not be treated as verified physical damage.

## Feature 6: Market valuation and dynamic pricing

User story: As a card shop owner, I want DeckFlow to provide market-price information and estimated graded values so that I can make informed purchasing and selling decisions.

The system will retrieve available market data for the identified card and provide estimated values. Dynamic pricing recommendations and suggested selling time frames remain future development objectives that depend on access to sufficient historical market data.

# 6. Non-functional requirements

## 1. Performance

Complete analysis within 30 seconds for at least 90% of valid photographic submissions. The processing time will include image preparation, card identification, condition analysis, market-price retrieval, and assessment report generation.

## 2. Identification Accuracy

At least 90% of supported cards scanned should be identified correctly, including their name, set, and version.

## 3. Grading Accuracy

At least 85% of estimated card grades should be within one grade level of known grading companies such as PSA, CGC, and TAG.

## 4. Reliability

At least 90% of valid photographic submissions should complete without system failure. Invalid, unsupported, or poor-quality image submissions should produce an appropriate error message or retake recommendation.

## 5. Repeatability

If the same card is scanned multiple times under similar capture and lighting conditions, at least 95% of repeated assessments should produce the same estimated grade.

## 6. Usability

Employees should be able to capture or upload photographs, follow guided alignment instructions, inspect card conditions, and review the assessment report without requiring advanced technical knowledge.

## 7. Compatibility

The system should support photographic capture and uploads through compatible phone and desktop browsers. Supported image formats include JPEG, PNG, and WebP.

Live browser camera functionality may require a secure HTTPS connection and appropriate camera permissions.

## 8. Image Processing Constraints

Submitted photographs must provide sufficient lighting, focus, alignment, and visibility of the card for condition analysis.

Both the front and back of the card must be submitted. All four corners should remain visible to allow the system to detect card boundaries and prepare the images for assessment.

# 7. Assumptions, dependencies, and constraints

DeckFlow assumes that photographs captured using commercially available cameras can provide enough visual detail to detect card defects and generate unofficial grade estimates that are sufficiently accurate and consistent for Game Citi TCG to trust.

The system also assumes that guided photographic capture and proper card alignment may provide more consistent condition information than photographs captured without standardized instructions.

- Access to cards with known professional grades and legally usable reference images.
- Camera resolution, capture angles, and lighting sufficient to reveal visible defects.
- Access to legitimate historical and current market-price data.
- Availability of accurate trading card catalog information.
- Image-processing capabilities sufficient to detect card boundaries and evaluate visible conditions.
- Browser and device support for camera access, guided capture, and photographic uploads.
- Image file sizes, processing time, memory usage, and available computing resources.
- API costs, usage limits, and data licensing.
- Development time, equipment costs, and the team's technical resources.
- Limitations of detecting small scratches, indentations, bends, and other physical defects using standard cameras.
- Limitations of photographic card analysis, which does not measure actual surface depth or card thickness.

The ability of guided photographic capture to improve grading accuracy and consistency remains an assumption that must be evaluated through testing.

# 8. User flows and design

## 1. Scan Trading Card

Capture or upload photographs of the front and back of a trading card using a phone or computer.

Users can connect their phone to the desktop application through a QR code and follow the guided scanning instructions.

## 2. Process Images

Evaluate the quality of the submitted photographs, detect card boundaries, and correct card orientation and perspective for further analysis.

Allow users to manually adjust card alignment or retake photographs when necessary.

## 3. Identify Card

Determine the card's name, set, and version using optical character recognition and available card catalog information. Allow the user to confirm the correct card.

## 4. Evaluate Condition

Analyze the submitted front and back photographs to evaluate visible defects and generate an unofficial grade estimation.

## 5. Generate Card Previews

Generate front and back card previews using the submitted photographs to allow users to inspect the card's visible condition.

Any available textured card preview is intended for presentation rather than physical reconstruction.

## 6. Visualize Defects

Display potential defects, condition measurements, and photographic inspection views where supported.

Allow the user to inspect enlarged areas of the card to better understand the assessment results.

## 7. Analyze Market Data

Retrieve available market-price information and provide an estimated raw value and potential graded value.

## 8. Generate Assessment Report

Display the identified card, estimated grade, potential defects, condition measurements, photographic inspection views, and available market-price information.

The employee can use this report to determine whether professional grading may be worthwhile.

# 9. Release criteria and timeline

## CPSC 490 — Final Demo

The final demonstration will focus on presenting a functional guided photographic card pre-grading workflow.

Release criteria:

- Users can capture or upload front and back photographs of a trading card.
- Users can connect their phone to the application through a QR code.
- The system can provide guided camera alignment and support automatic capture when available.
- The system can detect card boundaries and prepare suitable images.
- Users can manually adjust card alignment or retake photographs.
- The system can identify supported trading cards and allow the user to confirm the correct card.
- The system can analyze visible card conditions and generate an unofficial grade estimation.
- The system can display photographic previews and enlarged inspection views.
- The system can display supported condition measurements and potential defects.
- The system can retrieve available market-price information.
- The system can generate a complete assessment report.
- Invalid photographic submissions are handled without crashing the application.
- Current technical limitations and results are documented.

Advanced 3D scanning was investigated during development but was postponed due to technical implementation challenges. The final demonstration prioritizes a functional guided photographic scanning and pre-grading workflow.

# 10. Out of scope

DeckFlow will not replace professional grading companies such as PSA, CGC, or TAG. Its grade estimates will remain unofficial and will not guarantee the grade a card receives after professional submission.

DeckFlow is an automated pre-grading system intended to give users more confidence in the potential condition, grade, and value of their cards.

The current system does not guarantee the detection of every physical defect, verify card authenticity, or measure actual card thickness and surface depth. Photographic inspection views and any available textured card previews are intended to support visual inspection rather than serve as precise physical reconstructions of the card.

Advanced 3D scanning, measured physical reconstruction, and validated video-based grading are outside the scope of the current demonstration and remain future development objectives.

Market-price estimates will not guarantee the price at which a card can be sold.

Fully automated inventory management, professional grading certification, guaranteed financial returns, and validated historical selling-window predictions are outside the scope of the current demonstration.

# 11. Open questions

- Which trading card games and card sets should DeckFlow support initially?
- What minimum grading accuracy would Dan trust for paid assessments?
- Will employees use phones, store computers, or a dedicated scanning setup?
- What capture angles, lighting conditions, and camera resolutions provide the most useful condition information?
- Does guided photographic capture improve grading accuracy and consistency compared to unguided photographs?
- How accurately can the current system detect small scratches, indentations, whitening, creases, and other surface defects?
- Can future video-based analysis and 3D reconstruction methods provide measurable physical surface information that improves grading accuracy?
- Which legitimate market-data sources can provide recent and historical sales prices?
- Should dynamic prices update automatically or only when requested?
- How much historical data is necessary to recommend a selling window?
- Would Game Citi charge customers per assessment, and will customers pay?
- What maximum equipment and operating cost would make DeckFlow worthwhile?
- Should DeckFlow recommend whether to submit a card for grading before recommending when to sell it?
- How can DeckFlow reduce image-processing time while maintaining accurate and consistent grading results?