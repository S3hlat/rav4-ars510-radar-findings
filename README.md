# RAV4 ARS510 radar — findings and evidence

Working notes, measurements and drafts produced while cross-referencing
[`ds-sebastian/ars510-radar`](https://github.com/ds-sebastian/ars510-radar),
[`ds-sebastian/toyota-rav4-openpilot-research`](https://github.com/ds-sebastian/toyota-rav4-openpilot-research)
and [`kaikozlov/toyota-diagnostics`](https://github.com/kaikozlov/toyota-diagnostics) against a
2025 RAV4 (TSS2, radar firmware `8821F0R03100`, radar CAN filter, sunnypilot + sunnypilot/opendbc#563).

Filed upstream on `ds-sebastian/ars510-radar`:

- [#274](https://github.com/ds-sebastian/ars510-radar/issues/274) — Techstream-derived names for the radar's answering DIDs
- [#275](https://github.com/ds-sebastian/ars510-radar/issues/275) — the tenth recorded PCS alarm
- [a correction comment on #273](https://github.com/ds-sebastian/ars510-radar/issues/273#issuecomment-8022370745) — fixes the understated highway hours in the original log-data offer
- [commaai/opendbc#3860](https://github.com/commaai/opendbc/pull/3860) — the maintainer's PR adding the ARS510 ACC-target radar feed for this car class to comma's opendbc (not ours; our independent replay of it: `reports/REPLAY-3860-REPORT.md`)

## Headline results

1. **A recorded PCS alarm** — `0x100` byte 0 = `0x02`, 16 frames / 1.560 s, at 15:38:37.86 on 2026-12-23,
   found by a raw-CAN scan of 627 archived segments. Car-bus correlation is tick-exact against the
   maintainer's documented signature and all three payloads are byte-identical to his alarm-stage values.
   **Warning stage only** — no brake force, no `PBATRGR` assist trigger (clear in 0 of 11 frames).
2. **The archive was under-counted ~3×.** Sampled estimates gave 7.2 moving h / 1.8 h above 20 m/s; direct
   measurement of the **pre-patch backlog (580 segments)** gives **8.33 moving h / 5.69 h above 20 m/s**, and
   the **whole 627-segment archive** gives **8.83 moving h / 5.69 h above 20 m/s** (the three patched drives
   were all low-speed, so they add moving time but no high-speed time). Per-family sampling was biased
   because route families range from 1 to 129 segments.
3. **Eight of the radar's anonymous DIDs have Techstream names**, agreeing with the maintainer's behavioural
   readings; `0x1035` (Ambient Temperature) is newly named, and `0x2093` ("Front Radar Sensor Function
   Restriction Mode") is a live lead for the "mute only `0x343`" question.
4. **One catalog scaling record conflicts with measurement and loses.** `fr_radsen` `0x1018`'s
   `raw × 25 ÷ 64 − 3000` is arithmetically incompatible with the maintainer's `byte1_always_zero` across
   2,139 polls; a parked read alone decides it. A matching 1 km/h/LSB encoding exists as `rcs2` `0x100A`.
5. **The radar's benefit is capped by a non-radar defect**: `radard` drops radar-tracked leads when camera
   confidence dips below 0.5 (~6.2/h), affecting sunnypilot and StarPilot.

## Contents

| path | what it is |
|---|---|
| `drafts/PCS-ALARM-FINDING-DRAFT.md` | the PCS alarm finding — **filed as [ars510-radar#275](https://github.com/ds-sebastian/ars510-radar/issues/275)** |
| `drafts/ISSUE-273-CORRECTION-DRAFT.md` | correction to the public data offer — **posted on [ars510-radar#273](https://github.com/ds-sebastian/ars510-radar/issues/273)** |
| `drafts/PR563-test-report-DRAFT-v2.md` | revised sunnypilot test report — **held, not posted** |
| `reports/TOYO-DID-CROSSREF.md` | catalog ↔ measured-DID cross-reference — basis for [ars510-radar#274](https://github.com/ds-sebastian/ars510-radar/issues/274) |
| `reports/0x1018-SCALING-CONFLICT.md` | the scaling conflict and its resolution |
| `reports/SEB-RADAR-GAPS.md` | 26 open gaps in `ars510-radar`, grouped by what each needs |
| `reports/REPLAY-3860-REPORT.md` | independent replay of commaai/opendbc#3860 over our 627-segment archive, plus its verification (`REPLAY-3860-VERIFY.md`) |
| `reports/SEB-RAV4-RESEARCH-CROSSREF.md` | the sibling RAV4 research repo mapped to this car |
| `evidence/REVIEW-FACTS.md` | machine-extracted numbers (the fact sheet reviewers checked against) |
| `evidence/ALARM-RAW-DUMP.txt` | every frame value change around the alarm, relative to onset |
| `evidence/pcs-scan-full.json` | per-segment scan output for all 627 segments |
| `scanners/` | the rlog scanners (`scan_pcs.py`, `deepdive_alarm.py`, `dump2.py`) |
| `data/replay-shards/` | raw per-segment replay output (8 shards, 627 segments) + the aggregate `replay_summary.json` |
| `scanners/replay_ars510.py` | the #3860 replay script (paths genericised for publication) |

## Reproducing

Needs the archived rlogs (not published here — they contain GPS and full CAN), `pycapnp` ≥ 2.3,
`zstandard`, and the cereal schemas from the device that produced the logs. Note pycapnp 2.3 has no
`StreamReader`; decode via `log.Event.read_multiple()` on a real file after zstd-decompressing.

## Reference archive

Upstream research (the repos this work cross-references):

- [`ds-sebastian/ars510-radar`](https://github.com/ds-sebastian/ars510-radar) — the ARS510 decoding notes (docs/) and data this corpus was measured against; our filed items: [#273](https://github.com/ds-sebastian/ars510-radar/issues/273) (+ [correction comment](https://github.com/ds-sebastian/ars510-radar/issues/273#issuecomment-8022370745), + [held-out designation & transfer offer](https://github.com/ds-sebastian/ars510-radar/issues/273#issuecomment-8040080150)), [#274](https://github.com/ds-sebastian/ars510-radar/issues/274), [#275](https://github.com/ds-sebastian/ars510-radar/issues/275) (+ [scanner-bug correction](https://github.com/ds-sebastian/ars510-radar/issues/275#issuecomment-8041168828)). Our findings were merged into upstream docs by [#276](https://github.com/ds-sebastian/ars510-radar/pull/276) and follow-up [#277](https://github.com/ds-sebastian/ars510-radar/pull/277).
- [`ds-sebastian/toyota-rav4-openpilot-research`](https://github.com/ds-sebastian/toyota-rav4-openpilot-research) — the sibling RAV4 research repo; [#20](https://github.com/ds-sebastian/toyota-rav4-openpilot-research/pull/20) cites our PCS alarm record (marked `◐ external report` pending raw-rlog review)
- [`kaikozlov/toyota-diagnostics`](https://github.com/kaikozlov/toyota-diagnostics) — the Techstream/DID catalog source

Upstream implementation:

- [`commaai/opendbc`](https://github.com/commaai/opendbc) — the radar-ACC PR: [#3860](https://github.com/commaai/opendbc/pull/3860) (ARS510 ACC-target radar feed; our independent replay: `reports/REPLAY-3860-REPORT.md`)
- [`ds-sebastian/opendbc`](https://github.com/ds-sebastian/opendbc) — the PR's head fork, branch `ars510-acc`
- [`sunnypilot/opendbc`](https://github.com/sunnypilot/opendbc) — [#563](https://github.com/sunnypilot/opendbc/pull/563), the port under test in this car (test report held, not posted)
- [`commaai/openpilot`](https://github.com/commaai/openpilot) — contributing docs and the radard/planner referenced by the replays

### Pinned commits

Recorded so the exact code this corpus was measured against survives an upstream force-push or branch rename.

| ref | commit | what it pins |
|---|---|---|
| `sunnypilot/opendbc` PR #563 head | `328a181a9869e9e0997a65df1706d7769da9fbc1` | the patch actually installed on the comma |
| sunnypilot/sunnypilot `staging` at capture time | `a71c3256c` — commit message "sunnypilot v2026.003.000" | the openpilot fork the patch was applied into (not `sunnypilot/opendbc`). **Note:** `staging` is a rolling orphan branch re-cut per release — it now points at `0cd9d37f3` with the same version string, so this sha is reachable by SHA but is no longer any branch tip. Pin by sha, never by branch name. |
| `commaai/opendbc` PR #3860 head | `dcd0fd01635996c707bf507f7dc5344b9d3cd824` | the `_update_ars510()` decoder we replayed |
| `ds-sebastian/ars510-radar` `main` | `92ff5d42a202051cc48bfaa4ec2798f923c903c5` | docs state after PRs #276/#277 merged |
| `ds-sebastian/toyota-rav4-openpilot-research` `main` | `cbc9e222d16c1403993c19a6a52b212ba7c261fa` | sibling research repo at archive time |
| `kaikozlov/toyota-diagnostics` `main` | `6df0e24d5e696a33d5dd3acd27234ec26e12cb56` | Techstream catalog source |

Car hardware: fwdRadar firmware `8821F0R03100`, `carParams.flags = 0x5da` (measured from `carParams` in
the archived rlog, not asserted), `carFingerprint = TOYOTA_RAV4_TSS2_2023`.

## Notes

- Every number here was measured from raw logs, not read off a UI. Several were corrected after independent
  review; the corrections are noted inline rather than silently applied.
- Dongle ID, VIN and local paths are redacted throughout. Route families are retained because they are
  already published in ars510-radar#273.
