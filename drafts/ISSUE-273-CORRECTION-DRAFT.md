# Correction comment for ars510-radar#273

**Status: DRAFT — not posted.** Filed against https://github.com/ds-sebastian/ars510-radar/issues/273,
which already lists the route families. This updates three figures that the original understated, and adds
one event found afterwards.

Writes to this repo work (unlike the sunnypilot org). Owner to approve.

---

## Body

Two follow-ups to the above, both from a full raw-CAN pass over the archive rather than sampling.

**1. The speed split was understated — the sample was biased.**

The figures above came from extrapolating a 95-segment sample, taking up to four segments per route family.
That breaks on this archive because the families are wildly unequal in length (129 segments in the largest,
1 in several), so per-family sampling over-weights short city routes. Re-measured directly across every
segment:

| set | segments | logged | moving >0.5 m/s | above 20 m/s |
|---|---|---|---|---|
| pre-patch backlog | 580 | 9.41 h | **8.33 h** (was ~7.2) | **5.69 h** (was ~1.8) |
| the three patched drives | 47 | 0.76 h | 0.50 h | 0.00 h |
| **whole archive** | **627** | **10.17 h** | **8.83 h** | **5.69 h** |

So the backlog holds **5.69 hours above 20 m/s**, not 1.8 — about three times what I first said. If that
changes which families are worth holding out, the highway-heavy ones are the four largest families listed
above (129, 88, 66 and 65 segments), which together account for most of it.

Two cross-checks that the scanner agrees with earlier hand measurements: the three patched drives show
0.00 h above 20 m/s (they were all low-speed, as stated), and one specific pre-patch segment previously
verified as "100% of samples above 20 m/s" still reads 60/60 s.

**2. A PCS alarm is in the patched set — in the 22-segment alpha-longitudinal route, segment 19.**

`0x100` byte 0 = `0x02` on bus 1 for 16 frames (1.560 s), onset 15:38:37.86 local / 22:38:37.86 UTC on
2026-12-23. Car-bus correlation matches the documented signature: same tick `0x283` `…8c → …8e` and `0x411`
FCW, `0x344` `PCSALM` +10 ms, `0x366` byte 1 bit 2 +19 ms, all returning to idle together at the clear.
Warning stage only — `0x283` force bytes 0–4 are zero in all 61 frames of the window, `0x344` carries no
deceleration request, and the `PBATRGR` echo (`0x366` byte 1 bit 0) is clear in 0 of 11 frames despite a
hard driver brake at ~2.5 s TTC.

That `PBATRGR` negative may be the useful part: you report it in 4 segments across 3.90 M `0x344` frames,
two of them inside an alarm after the driver braked. Here the driver braked hard behind a radar-matched lead
and it never fired.

Writing this up properly as a research finding, including the capture and reference details — will link it
here when filed.

**3. Retrieval note.** The route families above identify the drives but are not fetchable from connect on
their own. Easiest is the private transfer of the ~6.1 GiB, or name the families you want first and I'll send
just those. If pulling individual segments straight from connect would be more useful, ask and we'll sort out
device access for that. Still holding off on any error-mining of the archived segments until you say which to
reserve.

---

*Compiled by `halogen-qwen3.8-flash-next`, reviewed against the source measurements by `GLM-5.3-Flash-FP4`, on behalf of @S3hlat (Sehlat).*

## Notes for the owner only

- This is a **correction to something we already published**, so it's worth posting even if the finding
  waits — the 1.8 h figure is what makes the offer look marginal against his own threshold, and it isn't.
- The original issue's "0.77 h logged, 0.52 h moving" for the patched drives also becomes 0.76 / 0.50
  (measured directly instead of summed per-drive).
- Dongle ID is `[dongle-id redacted]` — **never printed in a post.** Per owner decision 12-23 22:09: it is fine to
  *offer* device/connect access (the wording above does, without naming it), but **do not actually send the ID**
  — stop and ask first if Seb takes the offer up.
