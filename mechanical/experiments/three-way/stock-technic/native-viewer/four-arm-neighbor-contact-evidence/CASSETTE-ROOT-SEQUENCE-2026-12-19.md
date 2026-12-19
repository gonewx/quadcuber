# Four-arm OEM cassette: frame-first and cassette-first checks

Status: **HOLD**. These are mesh samples on the frozen 8-piece 6632 guide cassette, not a loaded-machine, continuous-motion, or browser pass. The opposite cage is absent in this explicit assembly stage. Dimensions are model coordinates in mm.

## Existing near-side frame first

The orientation stays fixed while the cassette traverses U from −120 or +120 toward the nominal pose in 0.25 mm increments. For each repeat, only newly hit fixed instances are omitted; this is not a proposal to remove load-bearing parts.

| Approach | First obstruction | After removing only that instance | Last tested omission case |
|---|---|---|---|
| −U | Old back liner, −37.75 | Old 32002, −29.50 | Still hits fixed 3705 at −5.75 after 8 instance omissions |
| +U | V104 beam, +87.00 | V32 beam, +77.75 | Still hits U80 6536 at +39.00 after 14 instance omissions |

This rules out both tested straight feeds and the idea that a single removable cover unlocks either of them. It does not prove a minimum set of removals.

## Preassembled cassette first

Each of five old fixed pieces was checked individually against only the complete cassette. It was moved, at its inherited orientation, from 120 toward 0 in each signed Cartesian direction at 0.25 mm spacing. The existing U40 6536 anchor failed all six directions, even with every other piece of the old housing absent.

| Old U40 anchor approach | First strict sampled intersection | Other participant |
|---|---:|---|
| −U, +U | −5.75, +21.75 | U48 short tie, U56 guide |
| −V, +V | −19.75, +35.75 | U48 collar on the corresponding side |
| −W, +W | −5.75, +5.75 | U48 short tie |

A complete cassette followed by the old U40 root is not a demonstrated assembly sequence. A viable alternative must either split the cassette at a verified stock join or move the offending tie/anchor interface and preserve its load path. Neither sequence says anything about adjacent layer clearance while turning a loaded cube.

Canonical local JSON witnesses (SHA-256, independently regenerated): frame-first `152d318164d48523546c336256497c9fe313ee0ef3cbcd0922cec0e98326147e`; cassette-first `2a1e9f8059f1b43ae0f37460f96b94f6bcc04c3a86df356cbbfaeace67646d8e`. This note does not redistribute geometry or its dependent archives.
