# Original 31313, action contract and blocked gates

This is a reference contract, not a Pico program or an accepted digital twin.

- [Ev3dev demonstrator source](https://github.com/ev3dev/ev3dev-lang-python-demo/blob/stretch/robots/MINDCUB3R/mindcuber.py#L1327-L1533): A retracts; uses +85 travel to establish nominal hold; the flip pulls towards 190, then pushes back to 85 so the tilted cube drops down in the tray. B for actual layer movement first calls A hold, then rotates to 270 motor degrees per 90-degree cube layer with small directional overtravel and lower speed return. An independent scanner uses C. These motor references are not safe setpoints for a reconstructed model. Whole-cube B rotation is permitted only with the A arm clear.
- [2013 assembly pages](https://github.com/Pedro-Beirao/mindcuber-python/blob/f6692636d40c3d56b03a9c5f3672ec587105fa1f/MindCub3r-v1p0.pdf): P74/P75 lower outer round / inner keyed; P81 separate case brace and terminal link axis; P83/P114 have white exterior panels installed and no diagram proves which grey stop contacts during the stroke.
- [Author’s physical demonstration](https://www.youtube.com/watch?v=MQvG6IgrgYQ) verifies the author’s particular build, not our prototype.
- A college handout quoting the older user guidance [linked here](https://www.studocu.com/pt-br/document/faculdade-do-futuro/tecnica-geral-e-profissional/mindcub-3r-lego-ev3-hgdsvh/94085099) reports nominal 57 mm and says correct gray connector/pegs positioning is important to avoid pushing the cube too far. This is a secondary copy, not a substitute for validating 56 mm in the project.

| State | Release gate |
|---|---|
| OUT, full yaw | Head continuously clears cube/cup envelope, zero repeatable without crushing frame. |
| Established hold | Confirm two upper cube layers react torque to fixed base and entire bottom layer stays free through B stroke. |
| Hook/pull | Arm and cup follow continuous constraints, contact and corner clearance; no artificial rotation of stickers or unconstrained 90-degree movement. |
| Push/drop | Physical support (arm/cup) and gravity place the new face down; confirm seats before next B command. |
| Exit | Release hold then withdraw and recheck B safe envelope. |

Current P79 stop witness is unilateral and tessellation-limited. Do not count a single rigid key intersection, an idealized clock, a copied sequence or the solver’s facelet output as physical success. Digital trace should report when grip, cup, gravity and hard stops switch; hardware acceptance only after static and unpowered continuous checks.
