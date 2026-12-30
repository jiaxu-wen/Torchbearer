# Research contribution scoring · V2.1 (100 points)

[中文细档版：逐档判据与论文示例](theory-scoring-rubric.zh.md) · [Research catalogue](https://jiaxu-wen.github.io/Torchbearer/catalogue/)

The catalogue reports the contribution of each study on a 100-point scale. The system paper's experiment compares anonymized manuscripts on the same problem using a separate [30-point rubric](manuscript-review-rubric.md). The two scores measure different things and have no conversion rule.

The [31-paper calibration table](theory-calibration-20261217-bands.md) ([CSV](theory-calibration-20261217-bands.csv)) gives dimension-specific bands and reasoning for selected external papers. These examples calibrate judgments about contributions; they do not estimate journal-wide score distributions.

## Calculation

Assign four integer scores to the **same central contribution**. Weight external testability by the fraction of available physical-value points earned.

$$S = O + P + T + E \,\frac{P}{40}$$

| Dimension | Range | Question |
| --- | ---: | --- |
| Originality (O) | 0–30 | Which new step goes beyond the closest precedent under matched conditions and precision? |
| Physical value (P) | 0–40 | Which physical judgment can now be made reliably? |
| Transferability (T) | 0–15 | Which assumptions or physical implementations can change while the result holds? |
| External testability (E) | 0–15 | Which competing explanations can an independent measurement or calculation distinguish? |

For example, if O = 18, P = 20, T = 9 and E = 8, external testability contributes 4 points and the total is 51. Retain full precision through the calculation. With E = 0 the first three scores stand unchanged.

## Selecting a score

Read the manuscript, supplements and corrections for the same version. Use [contribution cards](contribution-cards.md) to establish what was known at first disclosure, what the study establishes under stated conditions and which physical judgment changes. Assess the strongest supported contribution, counting a method and its direct result only once.

| Dimension | Broad bands, from lower to higher |
| --- | --- |
| O | **0–4** reproduce or restate; **5–10** apply a known approach to a new case; **11–16** develop a new technique for the same target; **17–22** enable a new inference or capability; **23–27** identify a mechanism or structural connection; **28–30** reformulate a fundamental framework. |
| P | **0–7** leave a physical judgment unchanged; **8–15** refine it; **16–23** change it for a specific system; **24–30** remove a substantial obstacle in a subfield; **31–35** change how a field can address a central problem; **36–40** change a foundational physical judgment. |
| T | **0–2** one instance; **3–5** nearby settings; **6–8** a model family; **9–11** distinct implementations; **12–13** distinct mechanisms; **14–15** transfer guaranteed by a common physical principle. |
| E | **0–2** no relevant independent check; **3–5** indirect consistency; **6–8** targeted check with uncertain resolving power; **9–11** quantitative discrimination; **12–13** independent cross-constraints; **14–15** simultaneous exclusion of the main alternatives. |

Compare adjacent [fine bands and worked examples](theory-scoring-rubric.zh.md) before fixing each integer. Cite the decisive evidence for the chosen band and position within it. The examples illustrate specific contributions, not whole-paper grades. Journal prestige, later influence and effort add no points. A credible quantitative design can earn full external-testability credit before the experiment is performed.

## Reliability and reporting

Record scientific reliability separately. If essential material is missing, report **Pending**. If an error undermines the central conclusion, document the error and decline to score. In either case, leave all components and the total blank. Document a local correction that leaves the main result intact before scoring. An open question can still yield a scoreable partial result.

Report the contribution, conditions, closest precedent, four scores with reasons, weighted external-testability term and total. The detailed edition dated 17 December 2026 retains the V2.1 formula and component ranges. The catalogue preserves the scores recorded for the original releases.
