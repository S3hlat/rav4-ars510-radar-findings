# Research finding draft — 10th recorded PCS alarm, on a filtered line with openpilot engaged

**Filed:** posted as [ars510-radar#275](https://github.com/ds-sebastian/ars510-radar/issues/275). Draft text kept
here for the record. Written against `ds-sebastian/ars510-radar`'s *Research finding or idea* template
(`.github/ISSUE_TEMPLATE/research_finding.yml`).

Why this goes to Seb and not sunnypilot: `docs/15` names "a research finding" as the channel for sharing
recorded PCS/AEB evidence, and Goal-2 item 3 asks for exactly this configuration.

---

## Claim or question

A second car's radar PCS alarm (`0x100` byte 0 = `0x02`) recorded on a **filtered radar line with openpilot
engaged** — the frame correlation on the car bus matches the documented signature tick-for-tick. This extends
the alarm record beyond the stock-ACC case (U3) and the hand-driven cruise-off case (O8): the radar's threat
assessment and its alarm output keep running on a filtered line under an openpilot install, independently of
what openpilot is doing. To be exact about the control state: openpilot was engaged, but `carControl.longActive`
had already dropped roughly 3 s before the alarm as the driver closed the gap, so this is not a case of the
alarm firing mid-openpilot-braking — it is the radar deciding on its own while the driver took over.

Confidence: **confirmed (●)** for the single event at the stated scope (one alarm, one car, one segment).

## Evidence

**Drives used (anonymous).** One RAV4, 2025 model year, ICE, fingerprint `TOYOTA_RAV4_TSS2_2023`, radar
firmware `8821F0R03100`, radar CAN filter fitted (ocelot Pro / `smart_dsu`), sunnypilot `staging` with the
sunnypilot/opendbc#563 diff applied. Three patched drives (47 segments) plus a pre-patch backlog of 602
segments from the same car, 627 segments total, all full-CAN rlogs.

**What counted as a pass before looking.** Nothing — this was a post-hoc scan, not a pre-registered test.
The pass criteria were taken from your own docs *after* the decision to scan but *before* reading the frames:
`0x100` byte 0 → `0x02` on bus 1, with `0x283` `PCSNOCHG` and `0x411` FCW in the same CAN tick and `0x344`
`PCSALM` within ~41 ms, excluding the `FF FF` power-up frame. The event below satisfies all four
independently.

**Result.** Exactly one alarm in the whole archive:

- `0x100` byte 0 = `0x02` for **16 consecutive frames, 1.560 s**, then back to `0x00`.
- Payload census in that segment: `00000000000000` × 586, `02000000000000` × 16, total 602 frames at 10 Hz
  over a 60 s segment. No `FF FF` power-up frame in this segment.
- Car-bus correlation, all from the same scan:

| t (s, relative to alarm onset) | bus | frame | value change |
|---|---|---|---|
| −0.051 | 0 | `0x366` | `5000408c000200` (pre-alarm) |
| **0.000** | 1 | **`0x100`** | `00000000000000` → **`02000000000000`** |
| **0.000** | 0 | **`0x283`** | `0000000000008c` → **`0000000000028e`** |
| **0.000** | 0 | **`0x411`** | `0020000000008000` → **`1020000300008000`** |
| **+0.010** | 0 | **`0x344`** | `0000010000000050` → **`0000030000000052`** |
| **+0.019** | 0 | **`0x366`** | → `5004400b000200` (byte 1 bit 2 set) |
| **+0.019** | 0 | **`0x33E`** | → `f5921180002180` (byte 6 bit 7 set) |
| **+1.560** | 1 | `0x100` | → `00000000000000` |
| **+1.560** | 0 | `0x344` | → `0000010000000050` |
| **+1.560** | 0 | `0x411` | → `0020000000008000` |
| **+1.580** | 0 | `0x283` | → `0000000000008c` |

  All four car-bus frames returned to idle together with the `0x100` clear.

**Driving context at the alarm.** ego 5.03 m/s (18.1 km/h); radar-matched lead (`leadOne.radar` true,
track id 22) at `dRel` 9.05 m, `vRel` −3.62 m/s → TTC ≈ 2.5 s. Driver brake press at **−0.027 s**; openpilot's
`selfdriveState.enabled` fell at **−0.024 s** (`carState.cruiseState.enabled` lagged and did not clear until
**+0.622 s**); alarm onset at 0.000 s. The car was braked to a stop behind the lead; `dRel` settled at 2.83 m
with `vRel` → 0. `0x226` byte values rose monotonically through the event (uninterpreted here — I did not
decode that frame).

**Warning stage only — no brake command and no brake assist in the log.** Read against the field and echo
definitions in `docs/13` and `docs/15`:

- `0x283` force bytes 0–4 all zero, `STATE` 0 (not 3).
- `0x344` sets only `PCSALM`: no `DSS1GDRV` deceleration, no `PREFILL`, no `PCSABK`, no `BRKHLD`.
- **`PBATRGR` did not fire, across the whole event.** Its documented echo is `0x366` byte 1 bit 0; in the
  **11** `0x366` frames inside the alarm window that bit is set in **0 of 11**, while the alarm marker
  (byte 1 bit 2) is set in 9 of 11. The alarm payload is `50 04 40 0b 00 02 00`.
- `0x283`: **61** frames in the window, only two distinct payloads (idle and alarm), and bytes 0–4 are zero
  in **every** frame — no force at any point.
- `0x344`: **36** frames, only idle and the alarm payload, nothing else.
- The three car-bus payloads are byte-identical to your documented alarm-stage values (`0x283 …02 8e`,
  `0x344 00 00 03 … 52`, `0x411 10 20 00 03 00 00 80 00`).

Both frames traverse the filter unimpeded, so an issued brake or assist command would have been logged.

**A negative for the escalation sample.** You report `PBATRGR` in 4 segments across 3.90 M `0x344` frames,
and two of those fired *inside* an alarm once the driver braked (0.24 s and 0.36 s after onset). Here the
driver braked hard behind a radar-matched lead at roughly 2.5 s TTC — and `PBATRGR` never set, for the full
1.56 s of the alarm. So a hard driver brake at this range and closing rate does not by itself pull the
brake-assist trigger. `0x33E` byte 6 bit 7 is set, but your own note says that bit marks PCS activity
generally (alarm *or* assist), so it does not discriminate.

**Driver confirmation.** The operator independently recalls the Toyota pre-collision warning tone and dash
alert at this moment and located the event in connect at segment 19. An initial estimate of "15:41" was the
parking creep that closed the drive at about 15:40:39, which contains no PCS activity. The operator recalls
a firm pedal but no distinct shove or pulse beyond their own input, which is consistent with the absence of
`PBATRGR` above.

**Rate cross-check against your own figures.** 1 alarm / 8.83 moving hours = **0.113 per moving hour**,
against your 0.098/h stock rate for firmware 03100 and the 0.054/h pooled over 146.7 h. Consistent with
your estimate that a filtered car logs alarms at roughly the stock rate.

**Negatives, stated plainly.**
- No autonomous braking stage and no brake assist: `0x283` `FORCE` stayed zero with `STATE` 0, `0x344` carried
  no deceleration request, and the `PBATRGR` echo in `0x366` byte 1 bit 0 never set. The braking was entirely
  the driver's. This adds nothing to the "autonomous braking" row of *Where a relay stands*.
- The radar was **enabled** (filtered, not disabled), so this says nothing about whether the alarm survives
  the `DISABLE_RADAR` path — Goal-2 item 1 / *Recordings that settle the open stages* item 1 stays open.
- One event, one car, one segment. No claim about sensitivity or specificity is intended.
- The alarm fired **after** the driver's brake press, so it is not evidence of the radar warning earlier
  than a human. It is consistent with your "within 0.05 s of the pedal in 4 of 27 threat-relevant hard brakes"
  finding — median 0.07 s from the pedal.

**How to reproduce.** Decode each `rlog.zst`, read `can` events with `src == 1 and address == 0x100`, and
treat `dat[0] == 0x02` as the alarm flag (start/end on transitions); separately confirm the car-bus frames
above with `src == 0`. Two schema gotchas worth passing on: `leadOne.radar` is a **bool**, not a struct, and
openpilot route globs sort **alphabetically**, so segment 9 sorts before segment 2 and any duration computed
from glob order comes out wrong.

## Capture and reference (for a recorded test)

- **Test IDs:** incidental event during T13-style driving (`acc` installed, engaged drives). Not a
  pre-planned T12 capture — the event happened in normal traffic and was found afterwards by scanning.
- **Anonymous labels:** car "RAV4-2025-ICE-03100", drive "D1", segment "seg-19". Route family, segment path,
  dongle ID, VIN and GPS withheld here per the privacy rule in `AGENTS.md`.
- **Where to find the route:** the route family for this drive is already listed publicly in
  [ars510-radar#273](https://github.com/ds-sebastian/ars510-radar/issues/273) under "Patched drives" —
  the 22-segment alpha-longitudinal entry there is this drive. This issue deliberately does not repeat the
  family string; cross-reference #273 instead. **Important:** a route family alone is not fetchable from
  comma connect, which addresses routes by dongle ID — that ID is not printed here. Review is by the private
  rlog transfer offered in #273 (device/connect access can be arranged on request); the segments named below
  are included in it.
- **Exact locator for this event:** the 22-segment route, **segment 19**, alarm onset at **15:38:37.86 local
  (22:38:37.86 UTC)** on 2026-12-23, clear at 15:38:39.42. Adjacent segments 18 and 20 bracket it and are
  included in the offered archive.
- **Relative event time:** onset 0.000 s, clear +1.560 s, within a 60 s segment; the brake press at −0.027 s.
- **Controller / filter configuration:** radar CAN filter fitted and detected (radar left transmitting,
  `DISABLE_RADAR` clear in `carParams.flags = 0x5da`); openpilot engaged with alpha longitudinal available,
  though `carControl.longActive` was false for the ~3 s before the alarm (driver braking);
  sunnypilot `staging` @ `a71c325` with the #563 diff applied to the vendored `opendbc_repo`.
- **Reference method and uncertainty:** none — no independent distance or speed reference was available, so
  this is a frame-level record, not a calibration. Distances are the radar's own reported `dRel`.
- **Clock mapping:** `logMonoTime` from the comma device (monotonic since boot), 10 Hz `0x100` cadence
  confirming a ~100 ms frame period; car-bus frames on their own native periods (`0x283` 33 Hz,
  `0x344` 20 Hz, `0x411` 2 Hz). Times above are relative to the alarm onset within one segment, so no
  wall-clock mapping is involved. Wall-clock start of the drive is available privately.
- **Intended condition unexercised?** Yes — the Goal-2 item 1 condition (alarm with the radar **disabled**)
  was not and cannot be exercised on this car without removing the filter, which would drop stock AEB during
  driving. Not attempted.
- **Logs available privately:** yes. The relevant segment plus adjacent segments before and after, full rlog
  (both buses intact), and the scan script. 627 segments / ~6.1 GiB total, no video.

---

*Compiled by `halogen-qwen3.8-flash-next`, reviewed against the source measurements by `GLM-5.3-Flash-FP4`, on behalf of @S3hlat (Sehlat).*

## Notes for the owner only

- Posting this is a public action on your behalf — your call when, and I'd send it before the sunnypilot
  report since it's the part with actual new information.
- It also quietly fixes the v1 claim that our drives "provide no evidence about the PCS/AEB half".
- If you'd rather fold it into #273 as a comment instead of a new issue, the body works unchanged.
