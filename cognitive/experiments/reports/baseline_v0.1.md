# ACE evaluation

Learner 0.1.0, seeds [0, 1, 2, 3, 4], config digest `47bd79807cc2acf820b604ed01fbc8a685059e6f0265aea855d6d86946d1de88`.

**Provenance limitation:** the original artifact does not record the source commit or evaluator commit. This is a historical baseline snapshot, not evidence of current ACE implementation status or general capability.

| system | task success | mean accuracy | examples/skill | reuse | false acceptance | candidates/run |
|---|---|---|---|---|---|---|
| ace | 1.000 | 1.000 | 262.300 | 0.167 | 0.000 | 87078.000 |
| ace_no_library | 0.833 | 0.871 | 260.880 | 0.000 | 0.000 | 103485.200 |
| ace_no_cegis | 0.600 | 0.661 | 6.667 | 0.000 | 0.000 | 35121.600 |
| ace_learning_disabled | 0.000 | 0.144 | n/a | n/a | n/a | 0.000 |
| handwritten | 0.000 | 0.144 | n/a | n/a | n/a | 0.000 |
| memorizer | 0.000 | 0.074 | n/a | n/a | n/a | 0.000 |
| random_search | 0.667 | 0.700 | n/a | n/a | n/a | 0.000 |

Raw per-seed values are in the sibling `baseline_v0.1.json`. Success means exact agreement with the checker on an unseen evaluation split.
