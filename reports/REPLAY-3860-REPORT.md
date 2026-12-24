# Independent replay of commaai/opendbc#3860 on our 2025 RAV4 archive

**Date:** 2026-12-24 (platform line corrected 2026-12-24 after review by @ds-sebastian in ars510-radar#273)
· **Corpus:** 627 archived segments (`./archive`), fw `8821F0R03100`, 2025 RAV4 ICE on
`TOYOTA_RAV4_TSS2_2023` — a **non-SecOC** TSS2 platform (`ToyotaTSS2PlatformConfig`,
`toyota_nodsu_pt_generated`), radar CAN filter, sunnypilot. 10.17 logged h / 8.82 moving h / 5.27 engaged h.

**What was replayed:** the PR's `_update_ars510()` logic (counter matching, 60 ms cycle detection via the
0x239 radar timestamp, 0x196 fault-flag ≥2-cycle rule, STATE==5 + PRESENT point publication), decoded with
the bit layout from `ars510-radar` docs/05 (frame as big-endian integer, bit 0 = LSB of byte 7).
Script: `./archive/replay_ars510.py` · per-segment shards: `./archive/replay_shard_*.json`.

## Results

| metric | value |
|---|---|
| segments replayed | 627 (0 errors) |
| reports (new radar cycles) | **607,071** |
| point cycles (STATE 5 + PRESENT) | **203,804** (33.6 % of reports) |
| clears (no target) | 402,820 |
| counter-mismatch drops | **0** |
| `radarUnavailableTemporary` reports (fault ≥2) | **0** — fault bit set in 31 isolated single-cycle power-up frames (of 610,955), never ≥2 consecutive |
| can_error reports (200 ms window approximation) | 447 (~0.7/segment, segment edges) |
| track switches | 845 · 32 distinct TARGET_IDs |
| max reported range | 155.8 m (limit 204.775 m) |
| cycle period median | 60.0 ms (16.6 Hz report rate as designed) |
| point rate while engaged | 75,151 / 316,719 = **23.7 %** |
| point rate while engaged ≥20 m/s | 60,776 / 295,257 = **20.6 %** |
| REL_SPEED distribution | peaked at 0 (123,075 of 203,804 point cycles), long closing tail to −9 m/s — physically sane |

## Validity notes

- **Decoder validated before the run:** cycle period exactly 60.0 ms, ~16.6 Hz corpus-average report rate
  (route-start segments run ~18.8 Hz: the radar's TIMESTAMP genuinely cycles ~20 ms right after power-on —
  the PR would count these identically), speeds/ranges physical, fault-bit position cross-checked against
  docs/05 ("0x196 byte 1 bit 0").
- **can_valid is approximated** (all four addresses seen within 200 ms); his parser uses per-message
  timeouts. With continuous logging the distinction only affects segment edges (the 447 can_error reports).
- **Mismatch retry semantics mirrored** from the PR: a counter-mismatched cycle is not consumed; each 50 Hz
  repeat retries until the counters agree or a new cycle timestamp arrives. Zero mismatches occurred either way.
- **Zero fault stretches is a genuine observation**, not a decode failure: the fault bit does appear —
  31 isolated single-cycle sets, one per route start (the power-up artifact docs/05 documents and the PR
  ignores) — but never for ≥2 consecutive cycles, and our 10 h contains no blocked-radar (PCS_DUST) minutes.
  Our #275 PCS alarm was warning-stage (no radar fault). Consistent with the PR author's "two or more
  consecutive set cycles never seen outside these states."

## Relation to the PR

1. Independent reproduction on the PR's **non-SecOC** branch. The gate is `use_ars510 = bool(CP.flags &
   ToyotaFlags.RADAR_ACC)`, and this car's `carParams.flags = 0x5da` has `RADAR_ACC` (`0x40`) **set** and
   `SECOC` (`0x800`) **clear** — so it takes the `dbc_dict('toyota_nodsu_pt_generated', 'toyota_tss2_ars510')`
   path, not the SecOC one. The SecOC branch (`toyota_secoc_pt_generated`; `TOYOTA_YARIS`, `TOYOTA_RAV4_PRIME`,
   `TOYOTA_SIENNA_4TH_GEN`) is **not** exercised by this car and remains unvalidated here. What this replay does
   add is a third physical car and the first 2025 RAV4 ICE, on firmware `8821F0R03100` — one of the two RAV4
   firmware revisions the PR's own DBC comment names.
2. Answers part of the PR's deferred item (0x100 → `stockFcw`): ars510-radar#275 records 0x100 = `0x02`
   firing with openpilot engaged on this filtered line (warning stage, `longActive` dropped ~3 s pre-onset).
   Whether 0x100 fires when openpilot **mutes** the radar remains unobserved — the radar was never muted here.
3. Point-availability numbers are the context for the PR's value on this car: whenever the radar's ACC
   follows something, opendbc would now see it; absence is no-target, not drop-out.
