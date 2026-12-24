# REVIEW FACTS — machine-extracted, do not hand-edit

Source: ./work/scan_pcs.py over 627 archived rlog segments ([device redacted]).

| set | segs | logged h | moving h | above 20 m/s h | engaged h | longActive h |
|---|---|---|---|---|---|---|
| pre-patch backlog (archive a1, minus drive 1) | 580 | 9.41 | 8.33 | 5.69 | 4.90 | 4.75 |
| patched drive 1 (inside archive a1) | 22 | 0.36 | 0.17 | 0.0 | 0.12 | 0.09 |
| patched drives 2+3 (archive a2) | 25 | 0.40 | 0.33 | 0.0 | 0.24 | 0.14 |
| **all three patched drives** | **47** | **0.76** | **0.50** | **0.0** | **0.36** | **0.23** |
| **TOTAL archive** | **627** | **10.17** | **8.83** | **5.69** | **5.27** | **4.98** |

NOTE (added after GLM-REVIEW-3): the patched drives are **split across both archives** — drive 1's 22
segments were captured in archive a1 before the device pruned them, drives 2+3 are the 25 in a2.
Any figure quoted as "the patched drives" means 47 segments / 0.76 h logged / 0.50 h moving, not the
25 in a2 alone.

## PCS alarm (the only one in 627 segments)
- segment: drive 1 (route family 000000ec), segment index 19
- onset abs logMonoTime 1187.337 s, clear 1188.897 s, duration 1.56 s
- 0x100 payload census in that segment: `00000000000000` x586, `02000000000000` x16 (total 602 frames, 60 s @ 10 Hz)
- alarm rate = 1 / 8.824 moving h = 0.113 per moving hour
- maintainer's published rates for comparison: 0.098/h (stock, fw 03100), 0.054/h (pooled 146.7 h)

## bus-1 frame totals across the archive
- total 0x100 frames: 366613
- distinct bus-1 addresses seen: 77
- key ACC frames: 0x100=366613, 0x196=610955, 0x235=1832833, 0x237=1832834, 0x239=1832833

## Cross-checks that previously validated this scanner
- a2 (the three patched drives) above-20 m/s total = 0.0 s — matches the owner-stated fact that all three were low-speed.
- backlog segment 000000e1--4961bdd6f4 seg 5 = 60.0/60.0 s above 20 m/s — matches the earlier hand-verified '100% of samples >20 m/s'.
