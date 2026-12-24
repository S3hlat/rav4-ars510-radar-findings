# toyo ↔ ARS510 radar DID cross-reference

Date: 2026-12-23 · Catalog: `./toyo-catalog/catalog.sqlite` (NA region, `meta default_region=NA`) · Repo: `./clones/toyota-diagnostics`

## 1. Build

```
$ export PATH=$GOROOT/bin:$PATH
$ cd ./clones/toyota-diagnostics
$ go build -o toyo ./cmd/toyo   → BUILD_OK (go1.27.5 linux/amd64)
```

Note: `go build ./cmd/toyo` in-repo fails with `build output "toyo" already exists and is not an object file` because `./toyo` is the repo's 546-byte wrapper shell script (which builds to `build/toyo`). Built to a temp path instead. All runs used `TOYO_CATALOG=./toyo-catalog/catalog.sqlite`. No live/vehicle commands were run.

## 2. Raw toyo output

### 2a. `rcs2` — Radar Cruise2 (NA · category 426 · RCS2_P5.ddb · P5 · generation 20)

Data list (40 results, 25 DIDs):

```
0x0102  Key Cycle  trip
0x0102  IG-ON Elapsed Time  ms
0x0102  Master Sync Information
0x0103  Total Distance Traveled
0x0103  Total Distance Traveled - Unit
0x0109  Absolute Value Time (Year/Month/Day/Hour/Minute/Second)
0x0115  Clock Type
0x0115  IG-ON Elapsed Time  sec
0x1008  Cruise Control Main Switch
0x1008  Vehicle-to-vehicle Distance Control Switch
0x1009  Cruise Control Mode
0x100A  Vehicle Speed  km/h
0x100C  Yaw Rate Sensor Signal  deg/s
0x100D  Steering Angle Signal  deg
0x100E  Zero Point of Steering Angle Memorized in Steering Angle Sensor  deg
0x100F  Estimated Vehicle Acceleration  m/s2
0x1010  Accelerator Pedal Idle
0x1011  Forward Vehicle Distance  m
0x1011  Forward Vehicle Relative Speed  km/h
0x1012  Cruise Warning Request
0x1018  Radar Transmitting
0x101B  Vehicle Information (Conv/HV/EV)
0x101B  Vehicle Information (Conv/EV)
0x101C  Vehicle Information (Steering Wheel Position)
0x101D  Vehicle Information (Brake Type)
0x101E  Accelerator Over Ride
0x101E  Key Cycle  trip
0x101E  IG-ON Elapsed Time  sec
0x101E  Master Sync Information
0x1023  Vehicle Information (Powertrain Type)
0x122B  Front Radar Sensor High Temperature
0x122D  Front Radar Sensor Low Voltage
0x13FD  Radar Cruise Control System Malfunction
0x13FF  Front Radar Sensor Destination Information
0xFFFE  Number of DTC
```

Trouble codes (22): U010087, U012587, U012687, U012987, U015587, U016387, U023587, U023A87, U029387, U030051/57, U031851/57, U032251/57, U040181, U059481, U110687, U113787, U123687, U130D51/57 (all communication/software-incompatibility codes; no radar-internal C-codes here — those live on fr_radsen).

Active tests (2): `0xA410 Radar Cruise Proximity Warning Buzzer`, `0xA411 Radar Cruise Stop Keeping Announce Buzzer` (routine executable).

### 2b. `fr_radsen` — Front Radar Sensor (NA · category 429 · Fr_RadSen_P5.ddb · P5 · generation 20)

Data list (83 results, 34 DIDs) — complete:

```
0x0102  Key Cycle  trip / IG-ON Elapsed Time  ms / Master Sync Information
0x0103  Total Distance Traveled / Total Distance Traveled - Unit
0x0106  $0106-0-$FF / Vehicle Setting Value Delta X  m / Delta Z  m / H  m
0x0109  Absolute Value Time (Year/Month/Day/Hour/Minute/Second)
0x0115  Clock Type / IG-ON Elapsed Time  sec
0x0204  Radio Wave Irradiation Condition
0x1002  Optical Axis Adjustment Completed Status / Acceleration Sensor Calibration Completed Status
0x1003  Optical Axis Not Adjusted Status / Optical Axis Adjusting Low Mount Flag
0x1005  Axis Adjustment Error Code
0x1006  Optical Axis Offset Angle Output Completed Status
0x100B  Optical Axis Adjustment Angle (Horizontal/Vertical) (Latest)  deg / $100B-2-$FFFF  dBm
0x100C  Optical Axis Adjustment Angle (Horizontal/Vertical) (2nd Latest)  deg / $100C-2-$FFFF  dBm
0x100D  Optical Axis Offset Angle (Horizontal/Vertical)  deg
0x100E  Optical Axis Offset Angle (Horizontal/Vertical) (with On-Line Calibration Angle)  deg
0x100F  Dirt Detection for Radar Cruise / for PCS / Partially Dirt Detection / Foreign Matter Detection / Dirt Detection / Blockage Detection
0x1010  Data Flash / Power Supply Circuit / Millimeter-wave Circuit / eDMA Transfer Completed Interrupt / Acceleration Sensor / MIC↔Antenna / Antenna↔MIC / MIC (VCO) / Main Microcomputer … Malfunction
0x1011  IG Voltage Protection
0x1012  Optical Axis Misalignment (Vertical - Accel Sensor Method) / (Horizontal) / (Vertical - Accel + Recognition) / (Vertical) / Front Radar Sensor Temporary Unavailable (Horizontal/Vertical Direction Optical Axis Misalignment)
0x1013  Communication Error Between Front Radar Sensor and System Control ECU
0x1014  Millimeter-wave Circuit Temperature Protection
0x1015  Destination Malfunction
0x1016  IG Voltage  V
0x1017  Front Radar Sensor Temperature  ℃
0x1018  Vehicle Speed  km/h
0x1019  PCS / Radar Cruise Control System / TMN / Front Radar Sensor / Acceleration Suppression at Low Speed Destination Variation No
0x101E  Key Cycle  trip / IG-ON Elapsed Time  sec / Master Sync Information
0x1033  Full Blockage (Detection Range Observer) / (Detection Time Out Observer) / (Detection Object Loss Observer) / Partial Blockage (SLL Observer) / (ADE Observer)
0x1035  Ambient Temperature  ℃
0x1036  Wiper Operation Status
0x1042  Heater Control Duty  %
0x1043  Heater Control Status
0x2009  On-Line Calibration Angle (Horizontal/Vertical)  deg
0x2093  Front Radar Sensor Function Restriction Mode
0xFFFE  Number of DTC
```

Trouble codes (31): C1A1004 (System Internal Failure), C1A1100 (Optical Axis Misalignment), C1A1451 (Optical Axis Not Programmed), C1A1D1A/1B/49 (heater circuit), C1A8749 (MIC VCO), C1A8887/89 (MIC↔Antenna comm), C1A8C04/08/46 (main microcomputer), C1A8D1C (power supply), C1A9000 (millimeter-wave circuit), C1A9100 (acceleration sensor), plus U-codes (U010087, U010487, U012687, U012987, U014087, U015587, U019887, U023A87, U0300xx/U0305xx/U0322xx/U130Cxx/U1317xx incompatibilities).

Active tests: none (0 results).

Functions (4): raw function IDs `10, 2, 29, 30`.

Decode detail for key DIDs (from `toyo inspect`):
- 0x0102 IG-ON Elapsed Time: 32-bit @ bits 16–47, unit ms, alternate DID 0x0402
- 0x0103 Total Distance Traveled: 24-bit @ bits 8–31, no unit shown (unit comes from 0x0103 "- Unit" signal)
- 0x1016 IG Voltage: 8-bit, 0.1 V steps (shown 1 decimal), 0…255
- 0x1017 FRS Temperature: 8-bit, ℃
- 0x1018 Vehicle Speed: 16-bit, `raw × 25 ÷ 64 − 3000` km/h, shown 2 decimals → **0.3906 km/h per LSB**
- 0x1035 Ambient Temperature: signed 8-bit, `raw × 625` (0.625 ℃/LSB), −126…125 ℃
- 0x2009 On-Line Calibration Angle H/V: two signed 8-bit fields (H @ bits 0–7, V @ bits 8–15), raw two's complement shown with 1 decimal → 0.1 deg per LSB, −12.8…12.7 deg

## 3. Cross-reference vs the maintainer's measured DIDs (RAV4, fw 8821F0R03100)

**ECU-identity caveat:** the catalog never names "ARS510" (`toyo search ARS5` → no matches) and references no firmware strings like 8821F0R03100 (the single `8821` hit is an unrelated DCM monitor-source id). Both rcs2 and fr_radsen are "P5 · generation 20" DDBs, and the catalog **does** tie their install sets to many RAV4 variants (install sets 742/745/747/749/751/753/756/761/762 for `Rav4` types 10245–10251, 1531/1533/1536, 1744–1755, Rav4 EV 766/3796/3798, Rav4 HV 4906/4909/4910, plus many legacy RAV4 entries) — so plausibly the same radar, but this is generational naming (Fr_RadSen_P5), not a Denso part-number match. Treat verdicts below as strong-but-not-proven same-ECU.

| DID | toyo name (ECU) | Maintainer's finding | Verdict |
|---|---|---|---|
| 0x0102 | Key Cycle / **IG-ON Elapsed Time (ms)** / Master Sync Information (both ECUs) | uptime clock ~999.935 Hz, 10 ms internal tick | **CONFIRMS** the DID is a clock — 32-bit millisecond counter. Nuance: toyo scopes it as *IG-ON* elapsed time (resets at IG-off) while he read it as power-on uptime; his ~1 ms/99.99% Hz tick matches the ms unit. |
| 0x0103 | **Total Distance Traveled** (+ "Total Distance Traveled - Unit" sub-signal) (both ECUs) | odometer in 1 mile steps | **CONFIRMS** odometer. The separate "- Unit" signal explains why his steps were miles — the unit is selectable (US cars default miles). |
| 0x0108 | not in catalog (no match in rcs2 or fr_radsen; the 0x0108 "Control Status 1/2/3" hits belong to the `sbm` ECU) | answers NRC 0x22 only | DOES NOT COVER |
| 0x0100 | not in catalog (radar ECUs; global hits are `sbm` "IGRSW Information") | supported-DID bitmap (32-byte) | DOES NOT COVER (expected — UDS support bitmaps are not Techstream Data List items) |
| 0x0101 | not in catalog (radar ECUs; global hits are `sbm` "BR Signal Information") | supported-DID bitmap | DOES NOT COVER |
| 0x0200 | not in catalog (radar ECUs) | supported-DID bitmap | DOES NOT COVER |
| 0x1000 | not in catalog (radar ECUs; global hits are seat/vscm signals) | supported-DID bitmap | DOES NOT COVER |
| 0x2000 | not in catalog (radar ECUs; global hits are vscm "Power Saving Control") | supported-DID bitmap | DOES NOT COVER |
| 0xF100 | not in catalog (radar ECUs; global hit is `ahls` "SSMID") | supported-DID bitmap | DOES NOT COVER |
| 0x1016 | **IG Voltage** 0.1 V (fr_radsen) | optional voltage signal | **CONFIRMS** |
| 0x1017 | **Front Radar Sensor Temperature** ℃ (fr_radsen) | optional temperature signal | **CONFIRMS** |
| 0x1018 | **Vehicle Speed** km/h (fr_radsen) — note rcs2 names the same DID **"Radar Transmitting"** | radar-reported ego speed, slope 1.016 vs wheel speed 0xB4 | **CONFIRMS the meaning** (ego speed — a strong name for his anonymous candidate). The scaling **conflict is resolved against toyo**: `raw × 25/64 − 3000` implies high byte 0x1E–0x1F at every driven speed, which is incompatible with his `byte1_always_zero` across 2139 polls — and a parked read alone decides it (toyo predicts 0x1E00 at 0 km/h, his drive logged 0x0000). **His 1 km/h-per-LSB decode stands; the catalog scaling record is wrong for this hardware.** See `0x1018-SCALING-CONFLICT.md`. |
| 0x1033 | Full Blockage (Detection Range / Detection Time Out / Detection Object Loss Observer), Partial Blockage (SLL / ADE Observer) (fr_radsen) | blockage/restriction signal | **CONFIRMS** — richer than his guess: 5 independent blockage observers packed in one DID |
| 0x1034 | not in catalog (radar ECUs; global 0x1034 hits are EPS "Battery Voltage" etc., different ECUs) | dynamic observer, correlates with temp −0.51 and time −0.69, not speed | DOES NOT COVER — stays anonymous |
| 0x1035 | **Ambient Temperature** ℃, 0.625 ℃/LSB (fr_radsen) | dynamic observer, correlates with temp −0.51, not speed | **CONFIRMS** — his temp correlation is exactly what an ambient-temperature DID does |
| 0x2009 | **On-Line Calibration Angle (Horizontal)** / **(Vertical)**, signed 8-bit, 0.1 deg/LSB (fr_radsen) | static alignment, horizontal −0.6 deg, vertical 2.4 deg | **CONFIRMS** — his values decode perfectly as raw −6 and +24 at the catalog's 0.1 deg scaling |
| 0x2093 | **Front Radar Sensor Function Restriction Mode** (fr_radsen) | returned NRC 0x31 (unsupported) in default session | **CONFIRMS the DID exists** in this family and its theme (restriction mode); his NRC 0x31 means that session/level couldn't read it — worth retrying in an extended/programming session. The catalog only documents the name here, no decode detail shown. |

## 4. Main prize — toyo names for his anonymous candidates

- **0x1018 = "Vehicle Speed" (km/h)** — his radar-reported ego speed, confirmed by name. Scaling resolved:
  his 1 km/h/LSB stands, the catalog's `raw × 25 ÷ 64 − 3000` cannot apply to this unit. Note the catalog does
  hold a matching encoding elsewhere: **`rcs2` 0x100A "Vehicle Speed"** is plain `raw`, km/h, range 0…32767 —
  exactly 1 km/h per LSB. So the correct scaling exists in the catalog, just on the other radar ECU and at a
  different DID.
- **0x1016 = "IG Voltage"** and **0x1017 = "Front Radar Sensor Temperature"** — his optional voltage/temperature pair, named exactly.
- **0x1035 = "Ambient Temperature"** — explains his temp correlation; NOT a generic "observer".
- **0x0102 = "IG-ON Elapsed Time" (ms, 32-bit)** + Key Cycle + Master Sync packed in the same DID — explains the ~1 kHz clock he saw.
- **0x0103 = "Total Distance Traveled"** with a companion unit DID — explains his mile-step odometer.
- **0x2093 = "Front Radar Sensor Function Restriction Mode"** — exists in the catalog despite his NRC 0x31; retry candidate.
- **0x1034 remains anonymous** — nothing in the radar-ECU catalog. Given 0x1033 is blockage observers and 0x1035 is ambient temperature, his temp/time-correlated observer sits in the same neighborhood; no name available, do not guess.
- Also useful and previously unnamed by him: **0x0106 = Vehicle Setting Value Delta X/Z/H (m)** (radar mounting-position offsets — relevant to his alignment work), **0x100D/0x100E = Optical Axis Offset Angle (H/V)**, **0x1012 = Optical Axis Misalignment (H/V)**, **0x1042/0x1043 = Heater Control Duty/Status** (his radar has a heater — cf. the heater DTCs C1A1D1A/1B/49).

## 5. Notes

- Region used: NA (per `meta default_region=NA`). EU/JP catalogs of the same DDBs exist in the file (JP rcs2 has 41 data-list rows vs NA 40) — not used.
- The `rcs2 0x1018 = "Radar Transmitting"` vs `fr_radsen 0x1018 = "Vehicle Speed"` split is a genuine catalog curiosity; the maintainer's ego-speed reading matches the fr_radsen naming, which supports fr_radsen being the closer match to his ARS510.
- **Caveat on the ECU identification:** the claim that 2025 RAV4 install sets declare `fr_radsen` at 0x750/0x0F
  was **not independently reproduced** (`toyo inspect <variant>` did not surface ECUs). Treat the RAV4→fr_radsen
  tie as plausible but unproven. The 0x1018 verdict does not depend on it — the arithmetic stands on its own,
  and neither radar entry fits this car perfectly (fr_radsen: right DID and name, wrong scaling; rcs2: right
  scaling but at 0x100A, and 0x1018 there is a status flag).
- Only the one file above was written (plus build artifacts under /tmp). No ./clones clones or the catalog were modified; no vehicle-facing toyo commands were run.
