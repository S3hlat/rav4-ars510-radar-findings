# Cross-reference: toyota-rav4-openpilot-research vs our 2025 RAV4 ICE (ARS510 radar work)

Written 2026-12-23 from a read-only clone of `./clones/toyota-rav4-openpilot-research` (commit at time of read; no state changed in the repo). Confidence marks (● confirmed / ◐ likely / ○ candidate) are the maintainer's own; each claim cites file + section. Anything not stated in the repo is marked **unknown** rather than guessed.

## Target-car fit at a glance

- **Radar firmware match (●, direct):** the repo's "case A" car is "one RAV4 Hybrid 2022 (radar firmware `8821F0R03100`, ocelot Pro, edited)" — the *same* radar firmware as our car (`docs/radar-can-filter/guide.md` § Scope). So every CAN-filter finding, number and check result from case A transfers with maximal credibility to our car's radar side.
- **Lateral platform match:** our car fingerprints `TOYOTA_RAV4_TSS2_2023` → it is an LTA (angle-control) car, exactly the platform the LTA research targets (`docs/lta/README.md` title & § Data: "LTA car: a 2025 RAV4 Hybrid"). Our car is a 2025 RAV4 **ICE**; the repo's LTA data cars are Hybrids. The repo nowhere states ICE vs Hybrid differs; **not addressed — unknown**.
- **Fork match:** the radard dropout table explicitly lists sunnypilot master as affected, and the CAN-filter guide lists sunnypilot as a fork that uses the board (`docs/radar-can-filter/guide.md` § Which software uses it). The repo checked sunnypilot **master** (`1d8788e9`, checked 2026-11-29); whether the **staging** branch we run matches that source is **not stated in the repo — unknown**, verify before applying patches.

---

## 1. radard lead dropouts

### The defect
`radard` drops a radar-tracked lead whenever the driving camera's (filtered) lead probability falls at or below its 0.5 gate for more than a moment; the planner then stops braking for a car that is often still in the lane (`docs/longitudinal/radard_lead_dropouts.md` intro + § How `radard` picks the lead). Since openpilot #37879 (May 2026) the probability is filtered — jumps up at once, decays with a 0.2 s time constant — which fixed short flickers but not longer camera uncertainty.

### Who is affected
Table "Who this affects" (checked 2026-11-29) — the lead check "filtered camera prob > 0.5" is shared by:
- **openpilot master** (d95aef46),
- **sunnypilot master** (1d8788e9) — *same logic* (plus a Hyundai-only yRel tweak; `get_lead` also takes `CP`, `CP_SP`),
- **StarPilot 7.0 / 7.0.3** (3296da63) and **StarPilot 7.1.2** (38d83cf8),
- **FrogPilot** (c26a2600) is different: raw camera prob vs a user setting `lead_detection_probability` — its threshold setting is the lever, no hold needed.

**Is current sunnypilot affected?** Yes for sunnypilot **master** per the repo (same `get_lead` check; a dedicated patch exists: `patches/radard/radard_lead_hold_sunnypilot_master_1d8788e9.patch`, "applies cleanly; the unit test was not run on this signature"). For our **staging** build: unknown (repo only checked master). It matters only with openpilot longitudinal + a radar feed — exactly our configuration (`docs/longitudinal/radard_lead_dropouts.md` § Who this affects: "It matters when openpilot controls speed... and the car's radar interface gives `radard` radar tracks").

### Measured rate (● logs, one RAV4 Hybrid 2022 platform with ARS510 ACC-target profile)
Table § How often; data `data/summaries/radard_dropout.json` (SCR-1704 census / SCR-1705 fix):
- StarPilot 7.0-family: **6.2 dropouts ≥ 0.5 s per long-control hour** [3.3, 10.0] (90 % segment-block bootstrap); ≥ 1 s: 3.4/h [1.3, 6.3]. "On 7.0, a dropout every ~10 minutes of openpilot longitudinal"; about half last ≥ 1 s, most of those while closing on the lead.
- Older StarPilot builds (0.35 gate): 1.1/h [0.3, 2.0]; ≥ 1 s: 0 (90 % upper bound 0.83).
- Every 7.0 dropout is the camera gate: filtered probability rebuilt from logs matches to 1e-8 and stayed ≤ 0.5 through every event.
- 41 of 120 s of dropouts involved a car that had left ego's lane; 64 s a car still in it (rest ambiguous/unlabelled) (◐ replay with lane label).

### The two proposed holds (apply one, not both — same lines of `get_lead`)
- **Option 1 — 3 s lead hold (◐ replay; the one that has been driven):** while filtered prob < 0.7, keep the previously followed radar track if the same track still exists, it is within 2 m laterally, and ≤ 3 s passed. Confident camera (≥ 0.7) always wins; lead one only; ~15 lines; no car/panda/safety changes. Unit test 11/11 (`tools/radard_lead_hold_test.py`). Patches for openpilot master, sunnypilot master, StarPilot 7.0/7.0.3; **not ported to StarPilot 7.1.2**. Replay: event A requests −1.61 vs −0.10 m/s²; 18 h test drives: hard/mild/missed braking unchanged, cost +0.10 s/h unnecessary braking [0, +0.33]. Why 0.7/2 m/3 s: comma closed a broader radar-matching change (#35079) for "too many false positives"; a hold on any lost match braked for genuinely departed cars (camera ≥ 0.89 confident) (§ Why the 0.7 limit).
- **Option 2 — lane hold (◐ replay only, no road drive yet):** while camera has no confident lead (≤ radard's own 0.5 gate), keep the previous radar track if it lies within half a lane of the driving model's planned path (width from the model's own lane lines at that range), and `radard` did not pick it via the low-speed override (ego < 4 m/s). No time limit, no new constants; 23 lines. Unit test 9/9. Bridges ~2× the in-lane dropout time vs the fixed hold on every set; off-lane hold time lower or equal; braking cost +0.18–0.19 s/h unnecessary braking (upper interval above the project's +0.2 s/h "no worse" limit — "a small trade, not a proven free change").
- Our exact diff exists for sunnypilot: option 1 ported (`radard_lead_hold_sunnypilot_master_1d8788e9.patch`); **option 2 "not ported yet: the same three edits apply, by hand"** (§ Who this affects table + `patches/README.md` § Longitudinal).

### Evidence still missing (as the repo states)
- Open-loop replay only, one car and one radar type (§ Limits, both options); the ACC target is "a dependent witness rather than ground truth".
- Option 1: the 0.7/2 m/3 s values "were set by inspection, not swept"; a higher limit would have caught three of four remaining dropouts "but is untested"; "driven on this car... no benefit has been measured on the road yet".
- Option 2: no road drive with the lane hold yet; planned path can cut a curve (one 0.7 s dropout on a road-test curve); what the near point in the −2.6 m/s² case was "is unknown"; the lane label derives from ego's own path.
- Both: behaviour on radars reporting many raw points (track-ID churn, false matches) "is untested" / "the lane test is what keeps a hold off a neighbouring point; that is untested" — but our ARS510 acc profile is the single-ACC-target case they *did* test, so this limitation does not bite us.

### Cross-repo opportunity for the ARS510 work
The whole study was done on the ARS510 acc profile — its conclusion is that radar-lead continuity, not radar tracking quality, is what limits how much the radar lead helps: 6.2 dropouts/h negate the stable track. Validating the 3 s hold on our 7.2 h of archived rlogs (replay, no road risk) would extend the evidence to a second car with the *same radar firmware* and a different (ICE, 2025) platform, and the repo's unit tests (`tools/radard_lead_hold_test.py`) run on any `radard.py` pair.

---

## 2. Radar CAN filter (`docs/radar-can-filter/guide.md`, `tools/check_can_filter.py`, `tools/can_filter_flash.py`)

### What `check_can_filter.py` detects and its input
- **Input: rlog files, not a live device.** "The board has no link to the comma device, so its firmware cannot be read. This reads what it does on the car bus, from the rlogs the device records" (module docstring). Usage: `OPENPILOT=/path/to/openpilot python tools/check_can_filter.py rlog.zst ...`; **qlogs are not enough** ("qlogs drop most CAN", guide § 5); segment 0 of a drive shows the start-up handover. It needs an openpilot checkout for `LogReader`.
- **Seven checks** (module docstring + guide § 5 table):
  1. `board_seen` — 0x2FF heartbeat on bus 0, ~50 Hz, 4 bytes, Toyota checksum (forks detect the board by it).
  2. `radar_left_on` — no UDS "communication control" (0x750 sub-address 0x0F) sent to the radar; radar 0x344 keeps arriving.
  3. `radar_0x343_blocked` — once openpilot sends 0x343, none of the radar's reach the car bus.
  4. `permit_braking_edit` — a relayed `PERMIT_BRAKING 0` proves the 2022-RAV4 edit is in (unedited firmware forces 1); WARN if 1 on ≥ 100 frames.
  5. `firmware_marker` — heartbeat byte 1 bits 3-7 = marker version, bit 2 = radar-ACC-bits pass-through (only on patched boards; INFO for unmarked builds).
  6. `radar_acc_mirror` — 0x543 present with valid checksums, continuing while openpilot drives, matching relayed frames; summarises the radar's `ACCEL_CMD`, lead and fault bits.
  7. extras — heartbeat `STATE` (0 = relaying radar, **5 = relay timeout = normal under openpilot longitudinal** ●), ctrl_mode, follow-distance-button presses.
- Directly usable on our car: we already run an ocelot Pro / smart_dsu filter; running this on our 7.2 h of archived rlogs would confirm which firmware state our board is in (marker, PERMIT_BRAKING pass-through, mirror) without touching hardware.

### What `can_filter_flash.py` does; hardware & toolchain for reflashing
- **What:** reflashes the ocelot/smart_dsu board **over the car CAN bus from the comma device** (no USB disassembly). Protocol (module docstring, from ocelot source): smart_dsu reboots into its loader on CAN id 0xF0 with a fixed key; the bootstub's CAN flasher takes ISO-TP requests on 0x1 / replies on 0x2, same commands as USB flashing; it erases **only sector 1** (app) — the bootloader (sector 0) **cannot be updated over CAN**.
- **Requirements** (guide § 1 "Later updates over CAN" + script docstring):
  - A signed smart_dsu app image (`firmware/obj/smart_dsu.bin.signed`) whose signature the board's bootloader accepts — ocelot's debug key; boards flashed with `flash_docker.sh`/`recover.sh` (non-RELEASE) accept it; a release-signed board would refuse (fails at entry, nothing erased).
  - An image from the **same ocelot era** as the bootloader: pre-2025-04 boards (forum-guide era) must build from commit `34896bb` (`cd firmware && GATEWAY=1 SDSU=1 scons -u`); later boards use current repo. Both repo patches apply to `34896bb` unchanged.
  - **A debug (non-RELEASE) build of the comma's panda firmware** — only it can send ids 0xF0/0x1 (all-output safety mode); the script checks and stops otherwise.
  - openpilot stopped (`sudo systemctl stop comma`), reboot device afterwards; car parked, ignition on (script refuses unless board heartbeat present and 0xB4 speed = 0); run `--dry-run` first, then real flash (detached: `setsid nohup ... --yes`), then `sudo reboot`.
- **Toolchain for building the image / first USB flash** (guide § 1): Linux PC with Docker + `dfu-util`; `./build_container.sh` (Ubuntu 20.04 build image, sidesteps the old "Ubuntu 20.04 or the flash corrupts" advice); DFU mode via BOOT/RESET buttons (`lsusb` shows `0483:df11`); `./flash_docker.sh smart_dsu`.
- **Stated risks:**
  - While the board is in its loader the **radar is cut off from the car: expect PCS and cruise warnings** until restart (script prints this; guide).
  - Failure **after** erase leaves the board waiting in its flasher with no heartbeat → recover with `--resume` or USB (script exit status 2 path; guide troubleshooting table); failure before erase changes nothing (car restart boots old firmware).
  - The script checks image structure "not that it is smart_dsu: flashing another project's image turns the board into that project".
  - All-output mode "also closes the comma harness relay (camera cut from the car bus) until the script restores no-output".
  - Wiring risks (guide § 2): CAN1 must face the car, CAN3 the radar (swapped = nothing blocked, check FAILs); CAN3 must be terminated (JL2 pads); **never plug the comma's OBD-C cable into the ocelot's USB-C port — can burn the 5 V rail**.
- Provenance: run once on case A's car (2026-12-07, marker 0x14 in under a minute) ●; protocol also CI-tested against a simulated board (`tools/test_can_filter_flash.py`).

### What the optional 0x343 → 0x543 mirror patch buys a researcher
`patches/can_filter/smart_dsu_radar_acc_mirror_ocelot_94efc67.patch` (guide § 1 "Optional second patch"):
- Once openpilot takes over, the board drops the radar's own 0x343, so "its ACC command, lead bit and fault bits (`ACC_MALFUNCTION`, `RADAR_DIRTY`) never reach a log." The mirror copies every valid radar 0x343 to the car side as **0x543, unmodified**, whether or not openpilot has taken over.
- **Buy:** "stock ACC's command next to openpilot's on every drive, and radar faults that are otherwise invisible under openpilot longitudinal" — i.e. continuous visibility into what the ARS510 radar itself is commanding/flagging while openpilot longitudinal is active. `check_can_filter.py`'s `radar_acc_mirror` check even summarises `ACCEL_CMD` range, lead frames, fault bits and `PERMIT_BRAKING` counts from it.
- Safety of the id: no radar-ACC Toyota sent 0x543 on any bus in 580 logs and no Toyota DBC defines it; forks don't read it. 0x2AA was avoided on purpose (sunnypilot/StarPilot treat a 0x2AA sender as a canfilter board and stop reading the follow-distance button from 0x2FF).
- Cost: ~33 frames/s on the car bus; each copy queues right after the radar frame and can hold back the next relayed frame by about one frame time (verify `board_seen` ~51 Hz and radar 0x344 ~20 Hz after first drive). Marker version becomes 2.
- Driven once on case A (2026-12-09, 10 min, all step-5 checks PASS; mirror 33.3 Hz, ACCEL_CMD −0.60…+0.98 m/s², no fault bits) ●.

### Cross-repo opportunity
If our board still runs pre-marker firmware, the marker + mirror patch gives the ARS510 repo something it otherwise cannot have: the radar's own ACC command and fault bits logged *during* openpilot longitudinal on every drive — direct ground truth for validating the acc profile's interpretation of 0x343 (accel, lead bit, PERMIT_BRAKING). Also: **sunnypilot does not read the follow-distance button on radar-ACC cars yet** ("fix proposed in sunnypilot/opendbc PR 533, open", guide § Which software uses it) — a concrete upstream contribution available from our setup.

---

## 3. Items that interact with the ARS510 acc radar profile (would change how much a radar lead actually helps)

1. **The camera gate, not radar quality, limits the radar lead (● core finding).** The dropout study was run specifically on "one RAV4 whose ARS510 radar gives `radard` a single, stable, high-confidence track" (§ Scope of the evidence) — and still saw 6.2 dropouts/h, all caused by the camera-probability gate. So on our identical radar firmware, a perfect radar track is dropped ~every 10 long-control minutes; the hold patches are what converts the ARS510 acc profile's stable track into continuous following.
2. **The ARS510's single ACC-target track delays lead switching (Event A).** "The radar's ACC target does not switch to it until 4.4 s in, and the planner then brakes at −3.0 m/s²" (§ What it looks like, Event A); "No radar hold can fix this event on this radar, because it had no track on the new lead until 4.4 s in." Any ARS510-profile improvement to target handover latency would reduce the worst dropout outcomes — an explicit cross-repo improvement lever (ars510-radar side).
3. **`PERMIT_BRAKING` pass-through (guide § Why the switch matters, ●).** "This radar sets `PERMIT_BRAKING` itself: 1 when it wants the friction brakes, 0 for regeneration and drag only." Unedited smart_dsu forces it to 1 — granting friction-brake permission the radar did not give — whenever openpilot is not sending (stock cruise with board, first half-second, openpilot off). With pass-through the board relays untouched frames (case A: PERMIT_BRAKING 0 on 379/379 relayed ●). This directly changes braking behaviour under/around openpilot longitudinal on our car; `check_can_filter.py` verdict on our logs tells us which we have.
4. **Radar-disable fallback kills stock AEB (guide table + two consequences, ●).** If the fork doesn't see 0x2FF at start-up it falls back to the radar disable and stock PCS/AEB is lost for that drive. Board health at start-up is a precondition for everything else.
5. **Follow-distance button path (guide § Which software uses it).** The button reaches forks through heartbeat byte 0 bit 7 (copied from the radar's own 0x343 DISTANCE bit); sunnypilot does not read it on radar-ACC cars yet (PR 533 open) — relevant to our sunnypilot staging build.
6. **Closing-on-a-slower-lead findings (docs/longitudinal/closing_on_a_slower_lead.md, ◐ logs & sim).** Measured on the ARS510 ACC-target profile: takeovers while closing are mostly driver anticipation (plan and model both ~−0.2 m/s², driver −1.3); the gas gate does nothing upstream (`allow_throttle` removed in #39097); **Relaxed personality (1.75 s on StarPilot) is the one setting that helps** (+2.2 m gap at takeover, 10-15 % less hard braking), and upstream removed the longer Relaxed gap in #39440. This is personality/settings, not radar, but it governs how the radar lead is actually used at closing.
7. **Single-track scope caveat runs in our favour.** All "untested on many-raw-point radars" caveats (dropouts § Limits; longitudinal README scope note) do not apply to us — the acc profile is exactly the tested configuration.

---

## 4. What the repo marks as needing a tester with a 2023-or-newer RAV4

- **LTA Patch 0 + 1 road test (the big one).** `docs/lta/README.md` § Next steps: "the tester drives phase 1 (patch 1) against a baseline" on "a RAV4 2023+ that openpilot steers with Lane Tracing Assist" (`docs/lta/tester_guide.md` intro; supervised testing only). Missing-evidence rows in `docs/lta/upstreaming.md` § Where our patches stand: route on the PR branch ○, lateral maneuver reports master vs branch ○, "no EPS faults at the new rates" ○, "oscillation at low speed (the #28847 remark)" ○, "NA and JP RAV4 variants ○ one car (a 2025 Hybrid)". `docs/lta/pr_evidence.md` § 96: "ideally a North American-built RAV4 2023+".
- **EPS rate injection test** (`docs/lta/road_test_plan.md` § 2): rebuts comma's #28847 claim ("EPS limits jerk to 2.0 m/s²"); needs a test build stepping 2°/5°/10° through patch 1's limits at 10/20/30 m/s on a straight empty road.
- **`PERCENTAGE` injection** (road test plan § 3): decides whether stock-style torque blending is usable — needs the same car.
- **Patch 3 experiment** (gradual yield, road-test only; `docs/lta/README.md` status table ○, patches.md): the only candidate that might let LTA beat LKA on driver workload; needs ≥ 1 h per build, same driver/routes.
- **Patch 4 (release LTA in hard driver turns)**: one short drive so far (11 → 0 faults); more LTA-car driving would firm it (patches.md / status table ◐).
- **Second LTA car variant** (road test plan § 5): NA vs JP-built 2023+ EPS differ in driver-torque handling (openpilot #30109) — repeat test 1 on the other variant before an upstream PR.
- Our car (2025 RAV4 ICE, `TOYOTA_RAV4_TSS2_2023` fingerprint) is exactly the LTA platform these need; **unknown** whether the repo would count an ICE (its LTA car is a Hybrid — no statement either way). Note LTA patches 1 (and the StarPilot 0+1 port) change **panda safety** and require a firmware rebuild; the fork-policy warning (`docs/lta/README.md` § Before you test a patch; tester guide) applies — comma fork policy breach risks the device's comma.ai account. Dash patches (`patches/dash/`) are display-only and carry no tester requirement.

---

## Bottom line for our radar work

1. Our car is the best-characterised configuration in the repo: same radar firmware (8821F0R03100), same filter hardware, sunnypilot-family fork, openpilot longitudinal — the ARS510 acc profile is the studied case, not an edge case.
2. Highest-value cheap action: run `tools/check_can_filter.py` on our 7.2 h of archived rlogs to establish board firmware state (marker / PERMIT_BRAKING / mirror) with zero hardware risk.
3. Highest-value radar-relevant change: replay the 3 s lead hold (option 1) against our logs — extends the dropout evidence to a second car and directly makes the radar lead worth having; the sunnypilot diff already exists (unit test unrun on its `get_lead` signature).
4. Hardware upside: flashing the marker + 0x543 mirror patch onto our board (CAN flash from the comma, proven once on case A) would log the radar's own ACC command and fault bits under openpilot longitudinal — new ground truth for the ARS510 repo.
5. Our car also qualifies as an LTA (RAV4 2023+) road-tester for the upstream patch stack — lateral, but from the same maintainer, and the panda-safety fork-policy caveat must be read first.
