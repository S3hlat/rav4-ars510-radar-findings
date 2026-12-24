# DID 0x1018 Speed-Scaling Conflict — ARS510 / RAV4 8821F0R03100

Date: 2026-12-23 · Sources: seb `t02_moving_uds_audit.json` (n=2139, moving drive) vs toyo catalog (NA, ./toyo-catalog/catalog.sqlite).

## 1. Arithmetic test — toyo formula vs measurement

Toyo `fr_radsen` 0x1018 (record #2478525, quoted):

```
DID           0x1018   alternate 0x3018
Field         bits 0–15  16 wide, MSB-first
Value         raw × 25 ÷ 64 − 3000, shown with 2 decimals
Unit          km/h
Range         0 … 65533
```

raw = (v + 3000) × 64 / 25 = (v + 3000) × 2.56:

| speed km/h | implied raw | hex     | high byte (byte1) | toyo LSB |
|-----------:|------------:|---------|-------------------|----------|
| 0          | 7680        | 0x1E00  | **0x1E**          | 0.390625 km/h |
| 20         | 7731        | 0x1E33  | **0x1E**          | 0.390625 km/h |
| 50         | 7808        | 0x1E80  | **0x1E**          | 0.390625 km/h |
| 100        | 7936        | 0x1F00  | **0x1F**          | 0.390625 km/h |

Measured: `byte1_always_zero: true`, `resolution_kmh: 1.0`, fit slope 1.01587, 100% within 1 km/h.

- For every speed 0–75 km/h actually driven, toyo's formula demands byte1 = 0x1E–0x1F, never 0x00.
- Even reading "shown with 2 decimals" as a ÷100 display (physical −30.00…225.99, matching the P6 range, see §3), 50 km/h needs raw 20480 = 0x5000 — byte1 = 0x50, still never 0.
- Reverse direction: measured raw 50 (0x0032) under toyo decodes to 50×0.390625 − 3000 = **−2980.4 km/h** (or −29.88 with display scaling) — nonsense.

**Both cannot be true of the same encoding.** The toyo scaling and the measured bytes are mutually exclusive.

Note: the maintainer's slope 1.01587 (mean ratio drifting 1.006→1.014 across bands) is a tire-circumference/reference bias, not an encoding factor — an encoding error would show ×2.56 or ×256, not +1.4%.

## 2. Other ~1 km/h-per-LSB speed DIDs in the radar ECUs

- `fr_radsen`: **no other** speed-named DID. Full data list greps `km/h` only at 0x1018. Alternate DID **0x3018 has no separate entry** — it is `alternate_did: 12312` (0x3018) on the same #2478525 record, i.e. same (wrong) formula.
- `rcs2` (Radar Cruise2, RCS2_P5.ddb) — two hits, quoted:

```
rcs2 0x100A "Vehicle Speed"  km/h   (#2476471)
  Field bits 0–15, 16 wide, MSB-first · Value raw, shown with 2 decimals
  Signed two's complement · Range 0 … 32767        ← 1 km/h per LSB, no offset

rcs2 0x1011 "Forward Vehicle Relative Speed" km/h  (#2476478)
  Field bits 8–15, 8 wide, MSB-first · Signed · Range -128 … 127   ← 1 km/h per LSB
```

rcs2 0x100A is **exactly** the maintainer's measured encoding (plain km/h, 1 LSB, high byte 0 below 256 km/h) — but it lives on the cruise ECU, not the sensor entry. No fr_radsen DID matches the measurement.

## 3. Generation/variant/ECU split — does it rescue Side B?

- `rcs2` vs `fr_radsen`: different ECUs (rcs2 = DRCC ECU at 0x790; fr_radsen = sensor at 0x750/0x0F). rcs2's 0x1018 is a 1-bit flag — quoted: `Field bit 8, 1 wide · 0 OFF / 1 ON "Radar Transmitting"`. It does not conflict with a 16-bit speed; it just isn't the speed.
- Catalog generations: P4 radar ECUs `category_947`/`category_2094`/`category_3131`–`3135` ("p4 · generation 4") and P6 `fdrs_6032` (FDRS_P6.ddb) / `fdrs_6532` (FDRS_P6F.ddb) ("P6 · generation 22"). **None of them has a 0x1018 at all** (all return "no matches"). P6's speed DID is 0x9032 "Current Vehicle Speed": quoted record #2891871 — `Range -30 … 225.996`, mul 125, div 32, offset −30000, 3 decimals → raw×0.00390625 − 30 km/h.
- Install sets: 2025 RAV4 variants 12770–12773 (Rav4 / Rav4 HV) declare `fr_radsen  Front Radar Sensor  0x750/0x0F`; `fdrs` is **not** in their install sets. The queried entry IS the entry for this car.
- Smoking gun: fr_radsen 0x1018's effective range (graph_range −3000…22599, 2 decimals → −30.00…225.99) is **identical to the P6 0x9032 physical range**, and 25/64 ≡ 125/32 × (1/4)·(100/1000). The P5 0x1018 scaling record carries the P6-family −30…226 scaling, plausibly copied/error, not a different sensor generation.

## 4. Verdict

Trust **Side A (the measurement)** for this car. This is **not** a different-generation mix-up (the car's install sets map to fr_radsen P5, and no P4/P6 radar entry even has 0x1018) and **not** a maintainer mis-decode (n=2139, byte1=0 always, slope ≈ 1.0 with a plausible +1.4% tire bias, 100% within 1 km/h). The `fr_radsen` 0x1018 scaling record (raw×25/64−3000) is **wrong for this hardware** — it reproduces the P6-family −30…226 km/h scaling, and the catalog itself carries the true encoding on rcs2 0x100A (plain 1 km/h/LSB). Flag the catalog record; use raw = km/h.

Single cleanest check: one steady-speed read. At a held 60 km/h, DID 0x1018 must return `00 3C` (maintainer) vs `5A 00` (toyo). A stationary read alone already settles it: toyo predicts raw 0x1E00 at 0 km/h; the drive logged 0x0000.

```
VERDICT: Trust the maintainer — raw 16-bit MSB-first IS the speed, 1 km/h per LSB, no offset.
REASON: toyo's fr_radsen 0x1018 scaling is arithmetically incompatible (needs byte1 0x1E–0x1F, seen 0x00) and
        matches the P6-family −30…226 scaling; the car's install sets put it on fr_radsen P5, so the catalog
        record is erroneous, not a different generation. Cross-check: rcs2 0x100A = same 1-LSB encoding.
CHECK:  one raw read at a known speed — 60 km/h ⇒ bytes 00 3C (measurement) vs 5A 00 (catalog).
```
