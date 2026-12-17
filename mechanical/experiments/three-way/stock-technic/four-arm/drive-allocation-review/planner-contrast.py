"""Read the old, unchanged Python planning model; no hardware imports."""
import collections
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from quadcuber.cube import parse_moves, invert
from quadcuber.machine import Machine, AXIS_PAIR, CubeRotate, Rotate, Turn, Open, InvalidStep
from quadcuber.planner import plan, PlannerOptions
from quadcuber.simulate import verify_plan


def audit(move_strings, options):
    machine = Machine()
    moves = parse_moves(" ".join(move_strings))
    p = plan(moves, machine, options=options)
    # The inverse supplies only a simulated starting state for the old Python API.
    assert verify_plan(p, invert(moves), machine).solved
    counts = collections.Counter()
    for state, step in zip(p.states, p.steps):
        rotated = []
        for a in step:
            if isinstance(a, (Rotate, Turn)):
                rotated.append(a.pos)
            elif isinstance(a, CubeRotate):
                pair = AXIS_PAIR[a.axis]
                rotated.extend(pair)
                counts["whole_flips_" + "".join(pair)] += 1
                for b in pair:
                    for split in ((Turn(b, 1),), (Rotate(b, 1),), (Open(b),)):
                        try:
                            machine.check(state, split)
                        except InvalidStep:
                            counts["invalid_split_flip_probes"] += 1
                        else:
                            raise AssertionError(split)
        if rotated:
            axis = 0 if rotated[0] in "RL" else 2
            assert all(b in AXIS_PAIR[axis] for b in rotated)
        counts["steps_with_" + str(len(rotated)) + "_rotation_outputs"] += 1
        if sum(isinstance(a, Turn) for a in step) == 2:
            counts["optional_double_layers"] += 1
    return dict(counts)


if __name__ == "__main__":
    reports = {}
    cases = json.load(sys.stdin)
    cases["opposite_face_contrast"] = ["R", "L'", "U", "D2", "F", "B2"]
    for name, moves in cases.items():
        reports[name] = {
            "default": audit(moves, PlannerOptions()),
            "parallel_empty_and_double_layers_disabled": audit(
                moves, PlannerOptions(allow_double_turns=False, allow_parallel_rotate=False)
            ),
        }
    print(json.dumps(reports, sort_keys=True))
