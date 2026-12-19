# Evaluation record

The supplied source was reconstructed with original synthetic demo projects and Batch 5A/5C fixtures. All 67 unit/regression tests passed in 2.697 seconds in the GitHub package verification environment. This is separate from Windows live verification.

Historical reported results from the project development record:

| Experiment | Result |
|---|---|
| Base / V1 / V2 held-out model exact match (50 cases) | 18% / 100% / 98% |
| V2 post-quantization smoke test | 4/5 |
| Initial 60-case synthetic system evaluation | 51/60 |
| Repeated 60-case post-correction evaluation | 60/60 |
| Additional 20 new questions on modified synthetic project | 15/20 |
| Repeated 20-case post-correction evaluation | 20/20 |

The repeated evaluations are regression evidence, not independent generalization. The 20-question test reused SunBridge documents with modified workbook values. These are historical manual assessments, not a new independent scoring exercise in this release. Historical raw transcripts are not included in this streamlined package. Review the transcripts and criteria before citing scores in the dissertation. The interrupted evaluation is not a completed accuracy run. Model latency varies with hardware, prompt size, caching and resource pressure; server restart confounds performance comparisons. No real-world independent project validation or complete security audit is claimed.

The evaluation_5a and evaluation_5c runners use isolated temporary projects and a fixed date of 2026-12-17. They require the local model API. Results are timestamped and initially marked PENDING for manual review. Re-running is optional and not required for release setup.

## Test strategy and acceptance criteria

- Knowledge: answer supported facts with evidence; refuse missing information; keep projects isolated.
- Budget: verify sums and forecasts against workbook inputs; preserve unknown remaining needs.
- Deadlines: verify overdue, due-soon, calendar-week and missing-date behaviour against a fixed date.
- Purchases: reject incomplete or invalid drafts, duplicates, stale previews and unauthorized confirmation; cancel without mutation; preserve formulas and baseline workbook.
- Monitoring: verify new/changed/resolved events and unchanged-risk deduplication using isolated fixtures.
- Interface: verify history persistence, logout, project switching and streaming cancellation.

Run `python -m unittest discover -s tests -v` from the application root. For model-backed evaluation, start the inference server first, then run `python evaluation_5a/run_evaluation.py` and `python evaluation_5c/run_evaluation.py`. Inspect the timestamped output and manually score each response against its case criteria. Do not count a pending or interrupted case as a pass.

## GPU benchmark protocol

Prompt: Explain what project management is in three short sentences. Both reference runs generated 51 tokens. CPU reference: 17.26 s, context 2048. Colab Tesla T4: 1.0879 s, context 4096, CUDA 13.0. Ratio 15.87x; reduction 93.70%. The recorded GPU result was dated 18 December 2026. The comparison uses different runtime configurations and a single prompt; it is illustrative, not a controlled statistical benchmark or a measure of full web application latency.
