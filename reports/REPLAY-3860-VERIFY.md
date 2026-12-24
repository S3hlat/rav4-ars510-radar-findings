# Independent verification of REPLAY-3860-REPORT.md

**Verifier:** subagent, 2026-12-24. Sources read once: report, `./archive/replay_ars510.py`,
8 shard JSONs (627 segments), PR #3860 diff (radar_interface.py + toyota_tss2_ars510.dbc),
ars510-radar docs/05. Spot-check re-runs via `the local pyenv/bin/python` importing `replay_segment`
(read-only; nothing under /srv modified). Raw outputs: `./work/spotcheck_out.json`,
`./work/fault_scan_full.json`.

## Verdict summary

| item | verdict |
|---|---|
| 1. Decoder layout | **PASS** |
| 2. Logic fidelity | **PASS** (disclosed approximations; one nuance noted) |
| 3. Arithmetic | **PASS** (one 10× typo in a table row) |
| 4. Empirical spot-check | **PASS** (24/24 exact reproduction; per-segment rate nuance) |
| 5. Overclaim check | **FAIL on 2 claims** — "fault bit never set" wording and "peaked at 0 (12 k)" |

## 1. Decoder layout — PASS

Convention: frame as one big-endian integer, bit 0 = LSB of byte 7. Every signal in
`replay_ars510.py` matches docs/05 bit positions and the PR's own DBC (`toyota_tss2_ars510.dbc`)
under the DBC-Motorola → frame-integer conversion (start bit s, len L, @0 → descending within
byte, then next byte's MSB):

| signal | script | docs/05 ground truth | DBC | match |
|---|---|---|---|---|
| 0x235 COUNTER | rng(55,52) | byte 1 high nibble | 15\|4@0 | ✓ |
| 0x235 STATE | rng(51,48) | "0x235 byte-1 low nibble = 5" (line 69) | 11\|4@0 | ✓ |
| 0x235 REL_SPEED | rng(39,29)×0.125−128 | "bits 29-39: (code−1024)×0.125" (line 59) | 31\|11@0 (0.125,−128) | ✓ |
| 0x235 TARGET_ID | rng(5,0) | "bits 0-5 (6 bits)" (line 64) | 61\|6@0 | ✓ |
| 0x237 COUNTER | rng(55,52) | — | 15\|4@0 | ✓ |
| 0x237 LONG_DIST | rng(51,39)×0.025 | "bits 39-51: code×0.025 m" (line 61); max 204.775 m | 11\|13@0 (0.025,0) | ✓ |
| 0x237 LAT_DIST | rng(38,27)×0.01−20 | "bits 27-38 (12 bits): (code−2000)×0.01" (line 62) | 30\|12@0 (0.01,−20) | ✓ |
| 0x237 PRESENT | rng(10,10) | "0x237 bit 10" (line 69) | 50\|1@0 | ✓ |
| 0x239 TIMESTAMP | rng(34,3) | "0x239 bits 3-34 microsecond timestamp" (line 215) | 26\|32@0 | ✓ |
| 0x239 COUNTER | rng(55,52) | — | 15\|4@0 | ✓ |
| 0x196 RADAR_FAULT | rng(48,48) = byte 1 bit 0 | "0x196 byte 1 bit 0 is the radar's own fault flag" (line 398) | 8\|1@0 | ✓ |

Note (not a defect): the hidden 13th LAT_DIST bit wrap (docs/05 line 62) is not handled — the PR's
`radar_interface.py` does not handle it either (only the research `acc` interface adds 40.96 m back),
so the script matches the code under replay.

## 2. Logic fidelity — PASS

Compared line-by-line against the PR's `_update_ars510()`:

- **60 ms cycle detection via 0x239 TIMESTAMP**: PR `if clock['TIMESTAMP'] == self.ars510_cycle: return None`
  ↔ script `if ts == last_cycle: continue`, checked before anything else. ✓
- **Counter-equality gate, retry-not-consume**: PR returns None on mismatch *before* setting
  `ars510_cycle`, so each 50 Hz repeat retries ↔ script `continue`s before `last_cycle = ts`. ✓
  The `tried_cycle` dedup for `mismatch_drops` is metrics-only and does not alter control flow. ✓
- **Gate order** canError → fault≥2 → (STATE==5 AND PRESENT) → clear: identical in both. ✓
- **Fault ≥2 consecutive rule**: PR `elif self.ars510_fault_cycles >= 2` ↔ script `elif fault_cycles >= 2`;
  increment/reset semantics match. Script counts per 0x196 *frame*; 0x196 arrives once per radar cycle
  (measured 610,955 frames / 36,600 s = 16.7 Hz), so per-frame ≡ per-cycle. Nuance: the PR increments
  per `updated_messages` entry for a nan-frequency message; equivalent under once-per-cycle arrival.
- **STATE==5 AND PRESENT**: `last[0x235].STATE == 5 and last[0x237].PRESENT` ↔ PR `target['STATE'] == 5 and position['PRESENT']`. ✓
- **can_valid approximation** (all four addresses fresh within 200 ms vs the PR's per-message CANParser
  timeouts): present in the script and **explicitly disclosed** in the report's validity notes. ✓

## 3. Arithmetic — PASS (one typo)

Recomputed from the 8 shard JSONs (627 segments, 0 error entries):

| metric | report | recomputed | match |
|---|---|---|---|
| reports | 607,071 | 607,071 | ✓ |
| points | 203,804 (33.6%) | 203,804 (33.57%) | ✓ |
| clears | 402,820 | 402,820 | ✓ |
| mismatch_drops | 0 | 0 | ✓ |
| fault_reports / stretches | 0 / none | 0 / 0 | ✓ |
| can_error | 447 (~0.7/seg) | 447 (0.71/seg) | ✓ |
| track switches / distinct IDs | 845 / 32 | 845 / 32 (IDs 0–31) | ✓ |
| max range | 155.8 m | 155.8 m | ✓ |
| cycle median | 60.0 ms | per-seg medians 59.92–60.52, overall 60.01 | ✓ |
| report rate | 16.6/s | 607,071/36,600.2 s = 16.59/s | ✓ |
| engaged split | 75,151/316,719 = 23.7% | 23.73% | ✓ |
| engaged≥20 split | 60,776/295,257 = 20.6% | 20.58% | ✓ |
| header hours | 10.17 / 8.82 / 5.27 | 36,600.2 / 31,767.7 / 18,963.0 s = 10.17 / 8.82 / 5.27 h | ✓ |

Internal consistency: points + clears + can_error + fault_reports = 607,071 = reports ✓.

**Discrepancy:** "REL_SPEED distribution peaked at 0 (12 k)" — the actual zero-bucket count is
**123,075** (≈123 k, not 12 k; 10× understatement, likely a typo). The rest of the row holds:
closing-side tail exists (−1: 17,436 … −9: 1,997, clamped bucket), physically sane.

## 4. Empirical spot-check — PASS

Re-ran `replay_segment` (imported from the on-disk script, run with `the local pyenv/bin/python`) on
24 segments. **Sampling note:** the task said "2 per route-family directory a*", but only two `a*`
directories exist (a1: 602 segs, a2: 25); stratified instead as **2 segments per route family**
(first + last) across 12 of the 33 route families (22 unique segments; two single-segment families
duplicated).

- **Reproduction: 24/24 exact.** Every compared field (reports, points, clears, mismatch_drops,
  can_error, fault_reports, track_switches, drel_max, cycle_dt_median_ms, logged/moving/engaged_s,
  engaged splits, distinct_target_ids) matches the shard values bit-for-bit.
- **Self-consistency:** cycle_dt_median 59.92–60.05 ms on all 24 ✓; drel_max ≤ 127.5 m ≤ 204.775 ✓;
  reports/logged_s = 16.4–18.75/s. The >16.6/s cases are all route-start (`--0`) segments: the radar's
  0x239 TIMESTAMP genuinely changes every ~20 ms during the first segment after power-on
  (verified directly: d4--0 has 299 timestamp changes, 298 of them <40 ms apart). The PR's logic would
  count these identically, so the replay is faithful; the report's "16.6 Hz" is a corpus average (holds).

## 5. Overclaim check — 2 flags

1. **"0x196 fault bit never set in the corpus" (results table + validity note) — OVERCLAIM.**
   A raw scan of 0x196 byte-1-bit-0 over the 24 sampled segments found **13 frames with the bit set**
   (1 per route-start segment) — exactly the power-up artifact docs/05 documents ("also set for the
   single first cycle after power-up, so require two or more consecutive cycles"). Full-corpus scan (all 627 segments):
   **31 fault-set frames out of 610,955 0x196 frames** — isolated power-up sets (~1 per route start),
   never a ≥2 run (replay fault_stretches = 0 proves no consecutive pair, since 0x196 arrives once
   per radar cycle). The defensible claim, which the replay
   data does support, is "never set for ≥2 consecutive cycles" (fault_stretches = 0, fault_reports = 0).
   The report's *conclusion* (no blocked-radar minutes) survives; the *wording* does not.
2. **"REL_SPEED peaked at 0 (12 k)"** — actual 123,075 (see item 3).
3. Not overclaims: can_valid approximation **is** disclosed; "zero fault stretches is a genuine
   observation, not a decode failure" is supported — the decode demonstrably works (single sets seen),
   and no ≥2 run exists. "16.6 Hz as designed" holds at corpus level (minor per-segment caveat above).
4. Unverifiable-here claims (flagged, not failed): the #275 sub-claims ("0x100 = 0x02 firing with
   openpilot engaged", "longActive dropped ~3 s pre-onset") are not in local artifacts —
   `pcs_scan.json` supports only "exactly 1 PCS alarm (a1/000000ec--2ca918d483--19, 1.56 s, segment
   engaged 37.3 s)". The attribution of all 447 can_errors to "segment edges" is plausible (0.71/seg)
   but not recorded per-event in the shards, so unverified.

## Bottom line

The replay is a faithful, reproducible mirror of the PR's `_update_ars510()` with a docs/05-exact
decoder; every headline number in the report reproduces from the shards and from independent re-runs.
Two wording-level defects to correct: the fault bit **was** set (singly, at power-up — the ≥2-cycle rule
correctly ignored it), and the REL_SPEED zero-bucket is 123 k, not 12 k.
