# SEB ars510-radar — concrete open gaps for outside contributors

Repo: `./clones/ars510-radar` (read-only). Scope: docs 01–09, 11–14, 17, README, CONTRIBUTING, openpilot/README, plus a TODO/limitation grep of `ars510/`, `upstream/`, `openpilot/` (source is clean of TODO/FIXME; the gaps live in the docs' ●/◐/○ confidence marks and explicit open statements). Docs 10, 15, 16 excluded per assignment.

Legend: effort S/M/L; resource = what it takes to close. Every entry cites a file + section actually read. Items the docs mark settled (●) are excluded.

---

## Group A — needs only existing logs (fleet logs, repo dataset, recorded captures)

### A1. No bus signal marks the start of a velocity excursion; the drift discriminator is only AUC 0.78
- **From:** `docs/07_velocity_excursions.md` — "In short" (last bullet) and "Radar-internal signals that move with an excursion".
- **Maintainer's words:** "Nothing on the bus was found to mark their start."
- **What closes it:** Widen the search for a marker field to the full fleet corpus (the current search was owner car, settled leads 20–60 m); improve the `frame_trust_classifier` (AUC 0.78, catching half flags 15% of real closings) with more fields/1 s deltas on the 700-segment set and fresh drives.
- **Effort:** M. **Resource:** existing logs only.

### A2. The `240|7` speed-error code is not a calibrated σ — its predicted excursion share is off 0.82×–2.4× per drive set
- **From:** `docs/07_velocity_excursions.md` — "Far-range excursions match the reported velocity error scale" (caveats); `docs/03_slot_fields.md` — "Uncertainty and quality", `240|7` row.
- **Maintainer's words:** "predicted / observed is 0.82 on the second car's latest batch and 2.4 on the owner's latest drives."
- **What closes it:** More drive sets with labelled excursions to fit a per-set or condition-dependent σ model; the docs note the grade "depends on the drive set (rising on some, flat at 20–40 m on others)".
- **Effort:** M. **Resource:** existing logs only.

### A3. Why the object list's lead speed reads only ~0.87 of the true range slope is not settled
- **From:** `docs/05_acc_target_and_support.md` — "Units of the ACC target" (last bullet); `docs/06_accuracy.md` — "Velocity".
- **Maintainer's words:** "Whether the ACC selection itself causes the lower gain is not settled."
- **What closes it:** More acquisitions/releases where the object-list slot stays the same across an ACC selection boundary (only 58 found so far; difference −0.04, CI −0.19…+0.10). Scan fleet logs for selection events with a stable slot and re-run the gain fit.
- **Effort:** M. **Resource:** existing logs only.

### A4. ACC frame-matching failure modes are synthetic-only; their road incidence is unknown
- **From:** `docs/17_upstream.md` — "Matching ACC frames" (synthetic loss table); README "Frame matching".
- **Maintainer's words:** "The synthetic cases establish possible failures. Their road incidence remains unknown."
- **What closes it:** Scan fleet logs for dropped/misordered 0x235/0x237/0x239 frames near target switches to see if the stale-pairing failure (old 40 m range with new speed) ever occurs; then decide whether the omitted optional 100 ms receive-time-span check should go into the patch.
- **Effort:** S. **Resource:** existing logs only.

### A5. 0x283 can hold `STATE` 4 (non-idle, zero force) in Park for minutes — trigger and function unknown
- **From:** `docs/13_car_bus_messages.md` — "The nine messages" (bold paragraph).
- **Maintainer's words:** "The trigger and function of this state remain open."
- **What closes it:** More Park recordings (filtered and unfiltered radar line) correlated with gear/door/seatbelt state; analysis of the existing 62,726-frame runs for onset conditions.
- **Effort:** S. **Resource:** existing logs, plus cheap parked captures if needed.

### A6. Car-bus target report open readings: 0x33E code 7 overlaps idle and live domains; 0x366 reports while the ACC target is idle (candidate PCS target, ○)
- **From:** `docs/13_car_bus_messages.md` — "0x33E: time to collision…" (Code 7 paragraph) and "0x366: target report…" (idle-target paragraph).
- **Maintainer's words:** "these reports are a candidate PCS target (○)" / "The observations support upper-end saturation as a candidate interpretation."
- **What closes it:** Correlate 0x366 idle-target reports with actual PCS events across fleet logs; collect more 0x33E frames near the idle/high-accel boundary to separate code 7's two roles.
- **Effort:** M. **Resource:** existing logs only.

### A7. 0x501 / 0x502 alignment codes: the learned code's meaning is ○ and 0x502's per-car tail (bytes 4–7) is redacted in the DBC
- **From:** `docs/01_radar_bus.md` — message map 0x500/0x502 row; `docs/05_acc_target_and_support.md` — "Other frames" (0x502, 0x501 bullets).
- **Maintainer's words:** "It is not a reach, rain, light, temperature or speed-mode signal" (0x501); "bytes 4-7 are constant within each recorded car and differ between cars" (0x502).
- **What closes it:** Cross-unit comparison over comma fleet logs (172 cars already show 0x502-byte-1 ↔ 0x501 co-variation, Spearman 0.92); correlate 0x501 with camera calibration/alignment state across many cars; UDS DID readouts (0x2009 already separates stored vs live) on more units.
- **Effort:** M. **Resource:** existing fleet logs; optional bench UDS session.

### A8. 0x85 metadata record: several fields stay raw — `0|9` "view range" has no unit, `80|6` quality encoding is ◐, `79|1` flag and prefix byte 16 are ○, and the bytes 9–14 countdowns' trigger is unknown
- **From:** `docs/04_metadata_record_0x85.md` — "Prefix bytes" (bytes 9/11/13/14 row: "What starts them is not otherwise known") and "Cells" (`0|9` and `80|6` paragraphs, `79|1` row).
- **Maintainer's words:** "Its unit is not known: the drop per metre driven is not constant" (`0|9`).
- **What closes it:** More analysis on the existing 700-segment corpus and 114-segment replication set: hunt countdown start conditions, try `0|9` against radar scan geometry, and check `80|6` sub-states against the camera's lane probability across more cars.
- **Effort:** M. **Resource:** existing logs only (analysis-only).

---

## Group B — needs a drive (a physical car, some only parked)

### B1. C-HR and Yaris: no drives in traffic yet — this blocks the upstream pull request and the platform rows are "testers wanted"
- **From:** `docs/01_radar_bus.md` — "C-HR and Yaris" (final sentences); `docs/17_upstream.md` — "The `acc` proposal… C-HR and Yaris radars" ("drives in traffic on those cars are still being collected before a pull request upstream"); README "Supported cars" table.
- **Maintainer's words:** "drives in traffic on those cars are still to come."
- **What closes it:** Engaged drive reports (the installer already enables `TOYOTA_CHR_TSS2`/`TOYOTA_YARIS`) from a C-HR 2021/Hybrid and a Yaris, especially openpilot longitudinal on the Yaris (only stock-ACC is road-verified, #248).
- **Effort:** S per report. **Resource:** physical C-HR / Yaris with a comma device.

### B2. C-HR far-range anomaly: the object list reads followed cars 1–7 m *farther* than the ACC target — opposite sign to the RAV4's shortfall
- **From:** `docs/01_radar_bus.md` — "C-HR and Yaris" (fleet-logs paragraph, marked ○ "one or two cars beyond 50 m").
- **Maintainer's words:** "the object list reads followed cars 1-7 m *farther* than the ACC target at 30-100 m, the opposite of the RAV4's far shortfall."
- **What closes it:** More C-HR fleet/drive logs with following at 30–100 m to confirm and characterize the sign flip (matters only for object-list profiles; `acc` is unaffected).
- **Effort:** M. **Resource:** C-HR fleet logs (existing or new drives).

### B3. The camera's total weight in the ACC target is unidentifiable from normal drives — a camera-covered drive would settle it
- **From:** `docs/05_acc_target_and_support.md` — "Who sends it: the radar" (last two bullets); cross-ref docs/10.
- **Maintainer's words:** "a drive with the camera covered tests the rest."
- **What closes it:** One drive with the camera's view blocked: if the ACC target's distance/speed quality holds, the camera's weight is ~0; the docs bound it at ≤4% distance / ≤6% speed from association onsets.
- **Effort:** S. **Resource:** one drive with the camera covered (owner's car or any instrumented RAV4).

### B4. ACC-target acquisition rule: corridor half-width and the choice among corridor candidates need an acquisition-rich recording
- **From:** `docs/05_acc_target_and_support.md` — "Which car becomes the target" (final sentence).
- **Maintainer's words:** "The half-width and the choice among corridor candidates need an acquisition-rich recording."
- **What closes it:** A drive (or fleet segment set) dense with target acquisitions — heavy traffic, frequent cut-ins — to fit the corridor half-width and the candidate ranking (currently 88–97% inside 2.5 m on 0.95/0.97/0.94/0.88 across four sets).
- **Effort:** M. **Resource:** a drive in dense traffic.

### B5. Radar firmware `8821F0R01100`: detection on a cold start is unverified — one cold-start capture adds it to the firmware list
- **From:** `CONTRIBUTING.md` — "Testing on your car" (firmware paragraph); `docs/08_openpilot_integration.md` — "How it hooks in" step 1 (early frames present on all 74 recorded cold starts, all `03100`).
- **Maintainer's words:** "one capture adds it to the firmware list."
- **What closes it:** A cold-start capture from any RAV4 2022 with radar firmware `8821F0R01100` (the opendbc test routes only cover a warm/short window; 0x80/0x85 arrive ~5.9 s after power-up, after fingerprinting).
- **Effort:** S. **Resource:** physical RAV4 2022 with the 01100 firmware, one ignition cycle.

### B6. Road evidence breadth: `acc`'s road record is small, CarrotPilot has no road drives, and upstream wants drives on other cars/firmwares
- **From:** `docs/08_openpilot_integration.md` — "On the road" ("The road record of `acc` is still small") and the fork table ("CarrotPilot … road drives pending"); `docs/17_upstream.md` — "What upstream review is likely to ask" item 2 ("Drives on other cars and firmware are what upstream would weigh").
- **Maintainer's words:** "The road record of `acc` is still small; its main evidence is the replay."
- **What closes it:** Engaged drive reports: more RAV4 miles, any CarrotPilot drive, and any third car / other radar firmware (C-HR, Yaris covered in B1).
- **Effort:** S per report. **Resource:** any supported car + comma device.

### B7. The radar's PCS alarm under openpilot's radar disable is expected but has never been recorded
- **From:** `docs/17_upstream.md` — "Towards an upstream (comma) interface" (bus-1 PCS alarm bullet); README PR table note; `docs/08_openpilot_integration.md` — fail-safe table row.
- **Maintainer's words:** "expected to fire (◐, inferred), but no alarm has been recorded there yet."
- **What closes it:** An openpilot-longitudinal drive with both buses logged that captures a natural PCS event (radar disabled via UDS `28 01 01`); decides whether `stockFcw` belongs in the gated follow-up PR. Capture spec is in doc 15 (excluded here) / `docs/15_aeb_pcs.md#recording-pcs--aeb-events`.
- **Effort:** M (waiting on a natural event). **Resource:** instrumented RAV4 with openpilot longitudinal; passive recording over time.

### B8. Automatic AEB brake intervention under openpilot longitudinal with a filter board is unverified
- **From:** `docs/13_car_bus_messages.md` — "AEB on an unfiltered radar line" (final sentence); README "Scope and limits".
- **Maintainer's words:** "Automatic brake intervention during openpilot longitudinal remains unverified."
- **What closes it:** A facility test or natural PCS event on a filtered setup with both buses logged: 2,420 filtered segments show the PCS frames reach the car, but no actual brake intervention has been recorded.
- **Effort:** L (facility) / M (passive wait). **Resource:** RAV4 with a radar CAN filter board + recording rig (doc 15 spec).

### B9. Follow-distance wheel button under UDS radar disable: no press has ever been observed on that path
- **From:** `docs/13_car_bus_messages.md` — "The filter also reports the follow-distance button" (last paragraph of that block).
- **Maintainer's words:** "no press is known on that drive."
- **What closes it:** One drive with openpilot longitudinal (UDS radar disable) where the driver presses the follow-distance button; confirms whether the press truly has no path to openpilot on this setup.
- **Effort:** S. **Resource:** instrumented RAV4, openpilot longitudinal, one button press.

### B10. Physical units of the uncertainty codes (`224|7`, `232|8`, `240|7`, `248|7`, `256|8`, `264|8`) and the `84|10` acceleration scale need a reference with its own known error
- **From:** `docs/03_slot_fields.md` — "Uncertainty and quality" ("Reference scope" paragraph); `docs/17_upstream.md` — "What radard gets from other radars" table (relative acceleration row: "calibrate `84|10` against independent motion").
- **Maintainer's words:** "a second car that logs its speed, gives the physical error per count."
- **What closes it:** A second instrumented car (GNSS-RTK or precise odometry) driving near the radar car: gives physical σ per count and settles σ-vs-variance form (`224|7` "stays open") and the `84|10` DC scale (0.035–0.086 spread).
- **Effort:** L. **Resource:** second instrumented car (the docs' stated requirement), existing logs insufficient.

### B11. `184|8` (track-confidence percent) dips more on moving vehicles than on stationary ones — meaning open; overhead/drive-over objects are nearly absent from the data
- **From:** `docs/03_slot_fields.md` — "Uncertainty and quality", `184|8` row.
- **Maintainer's words:** "the owner drives held few overhead or drive-over objects (11 in-path tracks)."
- **What closes it:** Drives passing overhead structures/bridges (and drive-over objects) with logs; would also sharpen the "obstacle probability vs track confidence" reading.
- **Effort:** M. **Resource:** a drive under bridges/overhead objects (any supported car).

---

## Group C — needs hardware (bench / measurement rig)

### C1. Bench Yaris radar unit (`8821F0D043`) sends 11 bus-0 addresses instead of 9, with MAC-like tails — unexplained
- **From:** `docs/13_car_bus_messages.md` — "The nine messages" (bench paragraph, issue #245).
- **Maintainer's words:** "bus 0 carries 11 addresses instead of 9."
- **What closes it:** Bench sessions on the spare unit probing 0x183 / 0x6E9 / 0x6EA and the 4-byte tails on 0x183/0x283/0x344 (UDS, powered without a car); clarifies which frames are gateway-dependent vs radar-native.
- **Effort:** M. **Resource:** bench hardware (the spare Yaris unit + power/UDS rig).

### C2. The object list's dRel physical zero (code 160 → 0 m) is fitted against a vision reference, not measured absolutely
- **From:** `docs/06_accuracy.md` — "Distance" (nominal zero bullet); `docs/03_slot_fields.md` — Kinematics, `32|12` row ("◐ physical zero").
- **Maintainer's words:** "The offset was fitted against a vision reference."
- **What closes it:** Known-distance targets: park at measured distances (tape/GNSS-RTK) from the car and read raw `dRel` codes; settles the absolute range zero and the camera-pitch-sensitive +0.2–0.7 m offsets seen across drives.
- **Effort:** S. **Resource:** a car + measured-distance targets (parked; minimal rig).

---

## Group D — code or analysis only (no new data strictly required)

### D1. Yaris sends no 0xB4 wheel speed, so the object-list decode has no ego speed on that car
- **From:** `docs/01_radar_bus.md` — "C-HR and Yaris" ("the Yaris sends no 0xB4 wheel-speed frame, so it has no ego speed on that car").
- **Maintainer's words:** "it has no ego speed on that car."
- **What closes it:** A code change: fall back to another ego-speed source (GNSS/carState) in the `raw`/`fused` configs' `ego_speed_scale` path when 0xB4 is absent; verifiable against the existing Yaris opendbc test route.
- **Effort:** S. **Resource:** code only (existing logs).

### D2. Fork-side bugs this radar exposes: StarPilot's stale filter start and its `aLeadK` hold above 35 mph; sunnypilot's SDSU read in an unreachable branch
- **From:** `docs/14_forks.md` — "StarPilot's two paths" ("the filters … are more than 2 m/s from the lead's speed when it starts in 21-22% of runs") and "What the evidence supports"; `docs/13_car_bus_messages.md` — follow-distance button ("sunnypilot's `SDSU` read … sits in a branch that TSS2 cars never reach").
- **Maintainer's words:** "the stale start is a property of the fork."
- **What closes it:** Fork PRs: initialize StarPilot's `lead_v_filter`/`lead_a_filter` on path entry and decay `aLeadK` above 35 mph; move sunnypilot's SDSU read onto the path TSS2 cars take. Verifiable with `tools/fork_lead/` on existing drives.
- **Effort:** M. **Resource:** code only (fork checkouts + existing logs).

### D3. radard drops the radar lead when the camera's lead probability falls below 0.5 (~6/h on this car, once braking late) — hold options exist as tester diffs but are not upstreamed
- **From:** `docs/08_openpilot_integration.md` — "On the road" (first paragraph).
- **Maintainer's words:** "two hold options (a 3 s lead hold and a lane hold) with tester diffs are in" (the external repo).
- **What closes it:** Port/evaluate the 3 s lead-hold and lane-hold diffs into openpilot (or a fork), replay against the driver-agreement gates in docs/09, and open a PR.
- **Effort:** M. **Resource:** code only (existing drives + replay harness).

### D4. openpilot shows no alert for `stockFcw`, so a radar PCS alarm is silent in the UI
- **From:** `docs/08_openpilot_integration.md` — situation table (last row); `openpilot/README.md` — "What gets installed" (PCS alarm bullet).
- **Maintainer's words:** "openpilot shows no alert for `stockFcw`, so the screen and dash stay as they are until it does."
- **What closes it:** An openpilot-side UI/alert change for `stockFcw` (upstream openpilot), kept gated on `DISABLE_RADAR` per the PR plan in docs/17.
- **Effort:** S. **Resource:** code only.

### D5. Two #3860 follow-ups: opendbc lacks a checksum type to move the `LAT_DIST` lateral-wrap unwrap out of the installer's file, and the proposal has no process-replay route segment
- **From:** `docs/17_upstream.md` — "Towards an upstream" (Lateral wrap bullet: "In opendbc that check belongs to a checksum type for this DBC, which CANParser selects by DBC name") and "What upstream review is likely to ask" item 3.
- **Maintainer's words:** "In opendbc that check belongs to a checksum type for this DBC" / "A route segment with the radar in openpilot's process-replay tests."
- **What closes it:** (a) add checksum-type support to opendbc's CANParser for this DBC so the 13th lateral bit is unwrapped in the patch itself; (b) contribute a process-replay reference segment using an existing opendbc radar-ACC test route (they already carry the frames).
- **Effort:** M / S. **Resource:** code only (opendbc checkout; existing test routes).

---

## Cross-cutting context (from README "Status" and "Scope and limits", for prioritization)

- The only installable profile is `acc` (the radar's ACC target alone); every object-list profile is blocked by the excursions (A1/A2). Solving excursions is the stated prerequisite for "a future object-list proposal" (`docs/17_upstream.md`, "Parts of the openpilot file": "A future object-list proposal would start from this ledger, once excursions no longer reach the planner").
- All decode/replay evidence comes from two RAV4s on firmware `8821F0R03100`; the C-HR/Yaris rows rest on opendbc test routes of 6–22 min, mostly parked or empty road (`docs/01_radar_bus.md`, "C-HR and Yaris").
- Upstream PR status: commaai/opendbc#3860 open (CI green); StarPilot merged in `stable`; sunnypilot #563 and FrogPilot #324 open waiting for review (README PR table).
