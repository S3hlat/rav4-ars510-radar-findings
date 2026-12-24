# Revised test report — sunnypilot/opendbc#563 (v2)

**Status: DRAFT — NOT TO BE POSTED.** Owner instruction 2026-12-23: do not publish to sunnypilot.
Supersedes `PR563-test-report-DRAFT.md`. Two substantive corrections, listed at the top so a reader
who saw v1 knows what changed.

**Privacy rule for anything sent to Seb's repos:** his `AGENTS.md` / `tools/check_privacy.py` keep route
IDs, dongle IDs, VINs, GPS and local paths out of commits and pastes. The body below therefore refers to
drives as *drive 1 / drive 2 / drive 3* and to segments by index only. The route families stay in
`EVIDENCE.md` (internal) and must be stripped before posting anywhere in Seb's org.

---

## What changed from v1

1. **v1 said "no PCS alarm occurred." That was wrong.** v1 checked bookmarks and the `stockFcw` field, never
   raw CAN. A full raw-CAN scan of the archive found **one genuine PCS alarm inside drive 1** — the same
   drive v1 described as providing "no evidence about the PCS/AEB half". Details and exact scoping are in
   §PCS alarm below and in `PCS-ALARM-FINDING-DRAFT.md`.
2. **The backlog hours were badly under-stated.** v1 quoted ~7.2 moving h and ~1.8 h above 20 m/s, extrapolated
   from a 95-segment sample. Route families are wildly unequal in length (129 segments in the largest, 13 in
   the smallest), so per-family sampling was biased. Re-measured directly across all 627 segments:
   **8.33 moving h and 5.69 h above 20 m/s in the pre-patch backlog** (580 segments, excluding drive 1).

---

## Body (revised)

Tested #563 on a RAV4 under sunnypilot, at the PR head as of 2026-12-23 (`328a181`), across **three drives**
totalling 47 segments, and additionally scanned this device's full 627-segment log archive at raw-CAN level.

**Setup**
- Car: Toyota RAV4 **2025, ICE** (not hybrid), fingerprint `TOYOTA_RAV4_TSS2_2023`
- Radar firmware (`carFw`, fwdRadar @ 0x750/0x0f): `8821F0R03100`
- Fork: sunnypilot `staging` @ `a71c325` (v2026.003.000, 2026-12-23)
- **radar CAN filter fitted**; two of the three drives under openpilot alpha longitudinal, one under stock ACC
- Applied via the PR diff against the vendored `opendbc_repo` (`git apply --directory=opendbc_repo -p1`);
  applied cleanly to a clean staging checkout, no conflicts.

**Which code paths these drives exercised**
`carParams.flags = 0x5da` decodes to `HAS_BSM | TSS2 | NO_DSU | RADAR_ACC | ANGLE_CONTROL | NO_STOP_TIMER |
RAISED_ACCEL_LIMIT`. **`DISABLE_RADAR` is NOT set** — with a filter fitted the radar is left transmitting, so
the `carstate.py` `stockFcw` fallback that #563 gates on that flag **never executed on this car**.

That statement needs one correction to v1, and it cuts in favour of the PR: although the *PR's* `stockFcw`
path never ran, **the radar's own PCS alarm did fire during drive 1 and is fully present in the log** (§below).
So a filtered car with openpilot engaged does produce recordable PCS events — they just are not surfaced
by this PR's `DISABLE_RADAR`-gated branch.

**Result — the decode is live and matches your replay prediction**
Aggregated over three drives, 47 segments, 54,858 `radarState` samples:
- `carParams.radarUnavailable = False` on the real fingerprint.
- **Radar-backed lead share 81.3%** (23,072 of 28,364 lead-present samples). Your README reports **84.8%**
  in replay for `acc` (20 held-out routes) — on-model on the road.
- Per drive: **82.2%** (drive 1, alpha long), **77.1%** (drive 2, alpha long), **86.9%** (drive 3, stock ACC).
- `radarErrors` empty on all 54,858 samples. No `radarUnavailableTemporary`.
- Radar-sourced leads 0.8–99.9 m; vision-only leads reached 121.1 m.
- Raw bus-1 CAN: `0x235`, `0x237`, `0x239` present in **equal counts at 50 Hz**, `0x100` at 10 Hz,
  `0x196` present — the counter-matching path had real input on every drive.
- No crashes, restarts or manager faults.

**Drives**

| # | mode | longActive while engaged | segments | moving h | radar-backed | errors | bookmarks |
|---|---|---|---|---|---|---|---|
| 1 | openpilot alpha longitudinal | 71.9% | 22 | 0.17 | 82.2% | 0 | 0 |
| 2 | openpilot alpha longitudinal | 89.1% | 14 | 0.21 | 77.1% | 0 | 0 |
| 3 | stock ACC (openpilot lateral only) | 0.0% | 11 | 0.14 | 86.9% | 0 | 0 |

Totals: **0.76 h logged, 0.50 h moving** (measured directly across all 47 segments rather than summed
per-drive), **0.00 h above 20 m/s** — all three drives were low-speed. For clarity: drive 1's 22 segments
were captured in the first bulk archive and drives 2–3 in the second, so "47 patched segments" spans both.

**PCS alarm found in drive 1 (new since v1)**

A raw-CAN scan of the whole archive (627 segments, 366,613 `0x100` frames on bus 1) found exactly one alarm,
and it is inside drive 1, segment 19:

- `0x100` byte 0 → `0x02` for **16 frames, 1.560 s**, then back to `0x00`.
- Car-bus correlation matches your documented signature: in the **same CAN tick** `0x283` `…8c → …8e` and
  `0x411` FCW set; `0x344` `PCSALM` **+10 ms**; `0x366` byte 1 bit 2 **+19 ms**; `0x33E` byte 6 bit 7 set.
  All returned to idle together at the clear.
- Context: ego 5.0 m/s, radar-matched lead (`radar` true, track id 22) at 9.05 m closing
  −3.62 m/s → TTC ≈ 2.5 s. Driver brake press **27 ms before** the alarm; the car was braked to a stop behind
  the lead (dRel settled to 2.83 m, vRel → 0).
- What "engaged" means at that instant, stated precisely: `selfdriveState.enabled` went false at −0.024 s, but
  `carControl.longActive` had already dropped false about **3 s earlier** as the gap closed, and
  `carState.cruiseState.enabled` did not fall until **+0.622 s**. So openpilot was engaged but was **not**
  actively commanding speed when the alarm fired — the driver had already taken over the braking. The point
  this event supports is narrower and still useful: the radar's own threat assessment and alarm output ran
  independently of openpilot's control state, on a filtered line.
- **No autonomous braking command is present.** Against the field definitions in `docs/13`: `0x283` force
  bytes 0–4 are all zero and `STATE` is not 3 (3 = emergency braking); `0x344` carries only `PCSALM` with no
  deceleration request. Both frames pass through the filter unimpeded, so a brake command would have been
  logged. The three payloads are byte-identical to the maintainer's documented **alarm-stage** values
  (`0x283 …02 8e`, `0x344 00 00 03 … 52`, `0x411 10 20 00 03 00 00 80 00`). The brake-assist trigger
  `PBATRGR` also never fired — its documented echo (`0x366` byte 1 bit 0) is clear in **0 of 11** frames in
  the alarm window, despite a hard driver brake at ~2.5 s TTC.
- **Driver confirmation:** the operator independently recalls the Toyota pre-collision warning tone and dash
  alert at this moment and located it in connect at segment 19. An initial estimate of "15:41" was the parking
  creep that closed the drive at ~15:40:39, which contains no PCS activity at all.
- Rate: 1 alarm / 8.83 moving h = **0.113 per moving hour**, against your 0.098/h stock figure for
  firmware 03100.

Scope, stated tightly so it is not over-read: this is a **warning-stage** event on a **filtered** line with the
radar **enabled**. It does **not** settle Goal-2 item 1 (whether the alarm survives the radar *disable* — that
needs an unfiltered line), and it is **not** an autonomous braking event: the braking was driver-initiated.
It does add a tenth alarm to your set, and it is the first one I am aware of recorded on a filtered car
**with openpilot engaged on a filtered line** rather than hand-driven with cruise off. The alarm stage only:
no brake-force command appears in `0x283` or `0x344`.

**Caveats**
- 0.52 moving h on the patched drives against the 3 h target in `docs/16`, and zero time above 20 m/s in
  any of the three. This confirms the current revision works on sunnypilot; it is not a held-out comparison set.
- Filtered radar line: the `DISABLE_RADAR`-gated `stockFcw` path never ran.
- The two Copilot review threads (`effa221` cycle coherence, `49c9e6a` PCS alarm expiry) were **not** provoked:
  no cut-in with a dropped position frame was identified. The alarm above is an *onset+clear* event, so it
  exercises the expiry timer only in the benign direction (it cleared normally after 1.56 s), not a stale case.
- `leadOne.radar` is a **bool** in this schema; testing `leadOne.radar.measured` raises and silently reads as
  0% radar if the exception is swallowed. Worth a line in the tester notes.

**Backlog available for replay (corrected figures)**

Full-corpus measurement of the device archive, all 627 segments, direct rather than sampled:

| set | segments | logged | moving >0.5 m/s | above 20 m/s | engaged | longActive |
|---|---|---|---|---|---|---|
| pre-patch backlog (archive 1, excluding drive 1) | 580 | 9.41 h | **8.33 h** | **5.69 h** | 4.90 h | 4.75 h |
| patched drive 1 (archived in archive 1) | 22 | 0.36 h | 0.17 h | 0.00 h | 0.12 h | 0.09 h |
| patched drives 2–3 (archive 2) | 25 | 0.40 h | 0.33 h | 0.00 h | 0.24 h | 0.14 h |
| **all three patched drives** | **47** | **0.76 h** | **0.50 h** | 0.00 h | 0.36 h | 0.23 h |
| **whole archive** | **627** | **10.17 h** | **8.83 h** | **5.69 h** | 5.27 h | 4.98 h |

Radar bus (`0x235`+`0x239`) verified intact in **56/56** pre-patch segments sampled across all 30 route
families. This comfortably exceeds your `docs/16` "three moving hours per car, one of them above 20 m/s"
ask for the ordinary-drive replay comparison — the backlog is pre-patch (vision-only control), same car,
same radar firmware, filter fitted throughout, and it holds **5.69 h above 20 m/s**. Offered in
ds-sebastian/ars510-radar#273.

---

*Compiled by `halogen-qwen3.8-flash-next`, reviewed against the source measurements by `GLM-5.3-Flash-FP4`, on behalf of @S3hlat (Sehlat). Every measurement was read directly from the device's rlogs and live `CarParamsPersistent`, not from the UI.*

---

## Notes for the owner only (not for posting)

- **Do not post this to sunnypilot** — owner instruction, and separately: writes to that org are blocked by
  OAuth app restrictions for both tokens we hold, so a PR comment can't be filed from here anyway.
- The alarm is the valuable half. It belongs on **ds-sebastian/ars510-radar** as a *research finding* —
  that's the channel `docs/15` names for sharing recordings, and writes to that repo do work (#273 is live).
  See `PCS-ALARM-FINDING-DRAFT.md`.
- If you want to settle Goal-2 item 1 (alarm surviving the *disable*), that needs the filter unplugged, which
  removes stock AEB while openpilot does longitudinal. Your call, not mine.
- Stripping before any post: remove route families, segment paths, dongle ID `[dongle-id redacted]`, VIN, GPS.
