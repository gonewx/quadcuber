# True motor mount and stepped shaft constraints (HOLD)

In 7015fea2, EV3 body origin is (60,0,60) and basis maps native (X,Y,Z) to world (Z,X,Y). In 99550, real mounting bracket s/99550s01 is translated to native (0,-60,-60); native bores at (0,0,±20) run along native Y. Consequently true ear lines run world X at (Y,Z)=(-40,60),(-80,60) through X≈0. Two probes in 1611b075 match; the visually hypothesized opposite +Y pair is absent and is not included in the MPD.

32209 nominal 5.5L uses a round slip-stop internally near native X=-37..-35 and is not a direct 5.5L substitute for an end-headed 15462. With the factory stop used as a gear-face shoulder at Z=-10 and the long stem pointing toward the motor, the power-side extent ends around Z=78. This provides only about 18 LDU uncorrected in the motor, less than 15462 here. Preserve the real internal stop geometry rather than stretching it.

15462 5L shaft Z[-12,88] nominal effective engagement is 25.5 LDU, or 10.2mm; maintaining min 10mm means only 0.5 LDU / 0.2mm outward permitted. A toy-scale housing and support must be designed for stronger positioning or an alternative arrangement. Neither the original gear shoulder nor two CAD probes constitutes independent shaft stop or a rigid motor cradle.
