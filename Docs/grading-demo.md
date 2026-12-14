# DeckFlow grading demo

DeckFlow estimates visible condition from front and back images. The live camera outline shows the card boundary; it is not a depth measurement. The 3D preview is for presentation and does not affect the grade.

## Suggested demo sequence

1. Scan a visibly clean card in indirect light on a dark matte background. Keep every edge visible. Show the provisional grade and the Surface row.
2. Resubmit the same photos. The grade and visible findings should match exactly.
3. Scan a second copy with an existing obvious scratch. Move a side light across it until the scratch is visible without a blown-out reflection. Check that the Surface row reports the visible evidence. If the surface is unassessable, retake instead of treating that as a clean result.

The repeat soft lock only holds a borderline 0.5-point increase for a confirmed printing, nearly identical front and back images, comparable geometry, and no surface warning. It never reverses a new downgrade. Camera angle and lighting can still change what damage is visible; matching images cannot prove two physical copies are the same.

## References and limits

- [Viridian](https://github.com/dylan7077/viridian), [validation notes](https://github.com/dylan7077/viridian/blob/main/FINDINGS.md): local OpenCV surface analysis, with known false positives on foil and an uncalibrated grade model.
- [CardGraderAI](https://github.com/Sartor02/CardGraderAI): local Gaussian high-pass surface heatmap; a heatmap flags contrast, not necessarily damage.
- [PSA grading standards](https://www.psacard.com/gradingstandards): condition includes multiple factors beyond scratches. DeckFlow is not an official grader.

For the next iteration, capture the same cards at a fixed distance under several positions of a side light, label visible damage, and compare repeatability and errors against known grades. Keep clean, holo, and genuinely scratched cards in the evaluation; synthetic scratch tests are regression tests, not accuracy validation.
