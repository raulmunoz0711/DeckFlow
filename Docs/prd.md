# 1. Overview

DeckFlow is a TCG card pre-grading system that uses video submissions to scan trading cards, evaluate visual defects, and provide an unofficial grade estimation. The system processes videos of the front and back of a card and generates an interactive 3D representation that allows users to inspect the card and view potential defects.

DeckFlow will also provide market-price information and estimated graded values to help users make informed decisions about grading and selling their cards.

# 2. Purpose and value

The purpose of DeckFlow is to help Game Citi TCG make informed decisions on the grading potential and value of their cards.

Currently, Game Citi TCG manually evaluates trading cards to determine their condition and whether submitting them for professional grading would be worthwhile. This process requires employees to inspect physical defects and research potential card values.

DeckFlow aims to improve this process by using video-based card analysis, interactive 3D visualization, consistent pre-grading estimates, and current market valuations. Using videos instead of individual pictures allows the system to capture the card from multiple angles and select suitable frames for condition analysis.

The system could provide value to Game Citi TCG by reducing the time required to evaluate cards, improving pricing decisions, identifying potentially profitable grading opportunities, and creating an opportunity to offer paid pre-grading assessments to customers.

# 3. Objectives and success metrics

DeckFlow's primary objective is to help Game Citi TCG generate additional revenue through paid card assessments while improving the efficiency and consistency of its card evaluation process.

An additional objective is to determine whether video-based card analysis provides more reliable condition assessments than individual front and back images.

## Success Metrics

- Achieve at least 85% of estimated grades within one grade level of known professional grading results.
- Correctly identify at least 90% of supported trading cards.
- Provide price estimates that reflect available market data for the identified card.
- Generate an assessment report within a target of 15 seconds after valid videos are uploaded.
- Successfully generate an interactive 3D representation using textures extracted from the submitted videos.
- Demonstrate whether video-based analysis improves defect detection and grading consistency compared to individual images.

These metrics are development and validation targets and do not represent confirmed results.

# 4. User personas

The primary user is an employee or owner at Game Citi TCG who assists customers who bring in cards for card evaluations. The employees work a regular wage, and this would not increase their wage and instead would fall under their existing job responsibilities.

The employees have general technical knowledge and have an onsite computer they can use. Their responsibility will be to use their phone or store laptop to record or upload videos of the front and back of a card, confirm the card's identity, inspect its interactive 3D representation, and review the assessment report.

The secondary user is the card shop owner, who can use the assessment results and market-price information to make informed decisions about purchasing, grading, and selling trading cards.

# 5. Features and user stories

## Feature 1: Card identification

User story: As a Game Citi employee, I want to scan a trading card using video so that I can identify its exact name, set, and version.

The system will use suitable frames extracted from the submitted videos, along with available card catalog information, to identify the card and allow the user to confirm its identity.

## Feature 2: Video-based card scanning

User story: As a Game Citi employee, I want to record or upload videos of the front and back of a trading card so that the system can evaluate the card from multiple angles.

The system will process the submitted videos, evaluate frame quality, and select suitable frames for identification, condition analysis, and 3D visualization.

## Feature 3: Unofficial pre-grading

User story: As a Game Citi employee, I want to submit videos of a card and receive an estimated grade so that I can determine whether professional grading may be worthwhile.

The system will evaluate visible card characteristics, including centering, corners, edges, whitening, and potential surface defects, to generate an unofficial condition grade.

## Feature 4: Interactive 3D card visualization

User story: As a Game Citi employee, I want to view and interact with a 3D representation of a trading card so that I can inspect its condition and better understand the assessment results.

The system will generate a textured 3D representation of the card using images extracted from the submitted videos. Users will be able to rotate and zoom in on the card and view highlighted regions of potential defects.

The current 3D representation uses standard card dimensions and captured textures rather than measured physical depth.

## Feature 5: Defect detection and visualization

User story: As a Game Citi employee, I want the system to highlight potential defects so that I can understand which areas of the card may affect its estimated grade.

The system will identify potential visual defects and display available defect information in the assessment report and interactive 3D viewer.

## Feature 6: Market valuation and dynamic pricing

User story: As a card shop owner, I want DeckFlow to provide market-price information and estimated graded values so that I can make informed purchasing and selling decisions.

The system will retrieve available market data for the identified card and provide estimated values. Dynamic pricing recommendations and suggested selling time frames remain future development objectives that depend on access to sufficient historical market data.

# 6. Non-functional requirements

## 1. Performance

Complete analysis within 30 seconds for at least 90% of valid video submissions. The processing time will include video processing, card identification, condition analysis, 3D model generation, and assessment report generation.

## 2. Identification Accuracy

At least 90% of supported cards scanned should be identified correctly, including their name, set, and version.

## 3. Grading Accuracy

At least 85% of estimated card grades should be within one grade level of known grading companies such as PSA, CGC, and TAG.

## 4. Reliability

At least 90% of valid video submissions should complete without system failure. Invalid, unsupported, or poor-quality video submissions should produce an appropriate error message.

## 5. Repeatability

If the same card is scanned multiple times under similar recording conditions, at least 95% of repeated assessments should produce the same estimated grade.

## 6. Usability

Employees should be able to record or upload videos, interact with the 3D card representation, and review the assessment report without requiring advanced technical knowledge.

## 7. Compatibility

The system should support video recording or uploading through compatible phone and desktop browsers. Supported video formats include MP4, MOV, and WebM.

## 8. Video Processing Constraints

Each uploaded video must remain under the supported 30 MB file-size limit. Videos must provide sufficient lighting, focus, and visibility of the card for condition analysis.

# 7. Assumptions, dependencies, and constraints

DeckFlow assumes that videos captured using commercially available cameras can provide enough visual detail from multiple angles to detect card defects and generate unofficial grade estimates that are sufficiently accurate and consistent for Game Citi TCG to trust.

The system also assumes that selecting multiple suitable frames from a video may provide more useful condition information than relying on individual photographs.

- Access to cards with known professional grades and legally usable reference images.
- Camera resolution, recording angles, and lighting sufficient to reveal visible defects.
- Access to legitimate historical and current market-price data.
- Availability of accurate trading card catalog information.
- Video-processing capabilities sufficient to extract and evaluate suitable frames.
- Browser and device support for video recording and interactive 3D rendering.
- Video file sizes, processing time, memory usage, and available computing resources.
- API costs, usage limits, and data licensing.
- Development time, equipment costs, and the team's technical resources.
- Limitations of detecting small scratches, indentations, bends, and other physical defects using standard cameras.
- Limitations of the current textured 3D representation, which does not measure actual surface depth or card thickness.

The ability of video-based analysis to improve grading accuracy and consistency remains an assumption that must be evaluated through testing.

# 8. User flows and design

## 1. Scan Trading Card

Record or upload separate videos of the front and back of a trading card using a phone or computer.

## 2. Process Videos

Extract frames from the submitted videos, evaluate their quality, detect the card boundaries, and select suitable frames for further analysis.

## 3. Identify Card

Determine the card's name, set, and version using extracted frames and available card catalog information. Allow the user to confirm the correct card.

## 4. Evaluate Condition

Analyze selected video frames to detect visible defects and generate an unofficial grade estimation.

## 5. Generate 3D Card Representation

Generate an interactive 3D representation using textures extracted from the front and back videos and standard trading card dimensions.

## 6. Visualize Defects

Display potential defects and highlighted regions on the interactive 3D card representation where supported.

Allow the user to rotate and zoom in on the card to inspect its condition.

## 7. Analyze Market Data

Retrieve available market-price information and provide an estimated raw value and potential graded value.

## 8. Generate Assessment Report

Display the identified card, estimated grade, detected defects, interactive 3D representation, and available market-price information.

The employee can use this report to determine whether professional grading may be worthwhile.

# 9. Release criteria and timeline

## CPSC 490 — Final Demo

The final demonstration will focus on presenting a functional video-based card pre-grading workflow.

Release criteria:

- Users can record or upload front and back videos of a trading card.
- The system can process videos and extract suitable frames.
- The system can identify supported trading cards and allow the user to confirm the correct card.
- The system can analyze visible card conditions and generate an unofficial grade estimation.
- The system can generate an interactive 3D representation using captured card textures.
- Users can rotate and zoom in on the 3D card representation.
- The system can display supported potential defect regions.
- The system can retrieve available market-price information.
- The system can generate a complete assessment report.
- Invalid video submissions are handled without crashing the application.
- Current technical limitations and results are documented.

## CPSC 491 — MVP Development

The next development phase will focus on improving the accuracy, reliability, and usability of the system.

Development objectives:

- Improve video-based defect detection.
- Evaluate grading accuracy using cards with known professional grades.
- Compare video-based grading with traditional image-based grading.
- Improve card identification accuracy.
- Improve processing time and assessment repeatability.
- Investigate methods of detecting physical surface irregularities and measuring card geometry.
- Improve market valuations and investigate dynamic pricing recommendations.
- Collect additional client feedback and evaluate the system in a real card shop environment.

# 10. Out of scope

DeckFlow will not replace professional grading companies such as PSA, CGC, or TAG. Its grade estimates will remain unofficial and will not guarantee the grade a card receives after professional submission.

DeckFlow is an automated pre-grading system intended to give users more confidence in the potential condition, grade, and value of their cards.

The current system does not guarantee the detection of every physical defect, verify card authenticity, or measure actual card thickness and surface depth. The interactive 3D representation is intended to support visual inspection rather than serve as a precise physical reconstruction of the card.

Market-price estimates will not guarantee the price at which a card can be sold.

Fully automated inventory management, professional grading certification, guaranteed financial returns, and validated historical selling-window predictions are outside the scope of the current demonstration.

# 11. Open questions

- Which trading card games and card sets should DeckFlow support initially?
- What minimum grading accuracy would Dan trust for paid assessments?
- Will employees use phones, store computers, or a dedicated scanning setup?
- What recording angles, lighting conditions, and video duration provide the most useful condition information?
- Does video-based analysis improve grading accuracy compared to individual photographs?
- How accurately can the current system detect small scratches, indentations, whitening, creases, and other surface defects?
- Can future 3D reconstruction methods provide measurable physical surface information that improves grading accuracy?
- Which legitimate market-data sources can provide recent and historical sales prices?
- Should dynamic prices update automatically or only when requested?
- How much historical data is necessary to recommend a selling window?
- Would Game Citi charge customers per assessment, and will customers pay?
- What maximum equipment and operating cost would make DeckFlow worthwhile?
- Should DeckFlow recommend whether to submit a card for grading before recommending when to sell it?
- How can DeckFlow reduce video-processing time while maintaining accurate and consistent grading results?