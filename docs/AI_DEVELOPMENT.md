# AI development and experimental methodology

## Objective

Adapt a compact language model to project management language tasks while keeping calculations and financial writes outside the model. The four model tasks are document question answering, intent routing, purchase-field extraction and summarisation. Multi-turn examples teach conversational continuity. Python remains responsible for numerical and transactional correctness.

## Dataset

The historical V3 dataset contains 92,140 single-turn examples (73,715 train, 9,211 validation, 9,214 test) and 10,000 multi-turn conversations (8,000/1,000/1,000), for 102,140 total records. These are synthetic examples, not real project records. Structural checks reported no exact duplicates, cross-split exact matches or project overlap. These checks do not establish semantic diversity or real-world generalisation. The full dataset was generated but was not all used in the final pilot training runs.

## Training pipeline

1. Load Qwen/Qwen3.5-4B, revision 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a.
2. Prepare chat-formatted examples and assistant-only loss masking. Use a maximum sequence length of 1024 for pilot training.
3. Train V1 with QLoRA on a stratified 2,000-example subset, with 200 validation examples. Historical run: 125 steps, one epoch, approximately 47 minutes. The recorded trainable parameter count was 32,464,896 (0.7101% of total). Exact adapter rank and alpha should be recovered from the saved adapter configuration before publication.
4. Evaluate V1 on smoke and challenge cases. Purchase extraction was weaker than other tasks, especially missing fields and varied categories.
5. Continue from V1 with V2: 3,000 improved purchase examples plus 1,000 replay examples, 200 validation examples. Learning rate 5e-5, one epoch, batch size 1, gradient accumulation 16, 250 steps after an out-of-memory retry. Historical training runtime approximately 89 minutes. The replay set helps retain earlier capabilities.
6. Compare base, V1 and V2 on challenge and held-out synthetic examples. Select V2 for improved purchase-field extraction, not because it wins every metric.
7. Merge the V2 adapter into the original base in FP16 and convert to GGUF, then quantise to Q4_K_M using llama.cpp. Final model size 2,741,248,992 bytes. SHA-256: ce10ae95f8da5bdcb47344ba9ff106c4e08edfc8625bc962b4dd6747c706f5e8.

## Inference

The application uses an OpenAI-compatible llama.cpp chat completion endpoint. Thinking is disabled for the tested inference requests. Known questions may use deterministic routing and direct extraction without calling the model. Other questions use retrieved evidence and bounded generation. The model may produce unsupported fields, incorrect statuses or incomplete answers; the application must validate outputs and ask for missing details. Quantisation reduces storage and memory requirements but can change model behaviour.

## Evaluation design

Historical model experiments distinguish exact match from factual correctness and field-level extraction. The 20-case challenge set informed V2 improvements and is therefore not an untouched final test. The separate 50-case held-out synthetic set reported base 9/50, V1 50/50, V2 49/50 exact matches. V2 purchase extraction on the challenge set reported 58/60 correct fields versus V1 49/60. A five-case post-quantisation smoke test passed four; the failed case returned an invalid purchase status. Strict application validation remains necessary.

The system evaluation is distinct from model evaluation: it tests routing, workbook operations, multi-turn context, typo handling and missing information. See EVALUATION.md for historical scores and reproduction instructions. Further work should include independent real project documents, a manually reviewed representative dataset sample, repeated performance measurements and human assessment of answer quality.

## Reproducibility limits

Training notebooks, full datasets and weights are not bundled in the GitHub edition. The model repository is private and requires authorised access. Historical training settings and metrics above are development-record summaries, not newly reproduced experiments. Preserve adapter configs, logs, dataset hashes and evaluation transcripts before making dissertation claims.
