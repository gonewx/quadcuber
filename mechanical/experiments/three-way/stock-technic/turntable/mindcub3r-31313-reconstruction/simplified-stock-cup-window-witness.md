# Independent stock floor shape and full 56 mm cube footprint

Mesh scan of f13fc1e2076f762a46d59ab40b0c70e54870ce74 uses 15/15 native true closures, tested 22 candidate pairs, found only 4 axle/collar designated mating crossing pairs and no strict floor/floor or shaft/floor crossing. Source audit 1829acb7.

World floor actual source 40490 flat top is Z=-69. Along native length / world Y each beam's unrounded actual top flat span is centre Y=10 ±80. Across world X each beam spans centre ±10. Nine nominal abutting beams therefore produce top face rectangles spanning X=[-90,90], Y=[-70,90]. An ideal 56 mm cube centred X=Y=0 has a 140×140 LDU footprint fully covered by those flat-rectangle sections at Z=-69; actual under-load stiffness and floor deformation not proven. In particular Y low edge has zero reserve against position error.

To let the floor resist bottom-layer torque, guide contact must be on the rotating platform while a separate fixed-frame flipper restrains the upper part. The 69-piece earlier fit was geometrically rejected: do not inherit its wall positions or placeholder bearing frame into this simpler floor.
