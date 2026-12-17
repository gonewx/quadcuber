"""Offline-only fixtures; no hardware interfaces."""
import dataclasses as dc

MODEL = "6657c1764615616d557398b0ba78e36b98d43e679b8d062cc7f4cfd952d5e5ed"
MAX_AGE_TICKS = 4      # synthetic fixture only, not a physical setting or measured latency


@dc.dataclass(frozen=True)
class End:
    source: str
    revision: str
    capture: int
    tick: int
    position: str


@dc.dataclass(frozen=True)
class Frame:
    a: int
    capture: int
    tick: int
    left: End | None
    right: End | None
    support: str


@dc.dataclass(frozen=True)
class State:
    a: int
    b: int
    layers: str
    generation: int
    last_capture: int = -1


@dc.dataclass(frozen=True)
class Completion:
    source: str
    revision: str
    capture: int
    generation: int
    b_delta: int
    cube_delta: int
    layers: str


@dc.dataclass(frozen=True)
class Decision:
    simulated_intent: bool
    reasons: tuple[str, ...]
    state: State
    hardware_commands: tuple = dc.field(default=(), init=False)


def _age(tick, now):
    if tick > now:
        return "FUTURE"
    if now - tick > MAX_AGE_TICKS:
        return "STALE"
    return None


def simulate(state, frame, now, delta, completion):
    """Pure snapshot decision. Even a positive result cannot send a command."""
    deny = []
    if type(delta) is not int or delta not in (-15, 15):
        deny.append("OUTSIDE_DIGITAL_CASE")
    if frame.a != state.a:
        deny.append("A_NOT_HELD_IN_FIXTURE")
    if frame.capture <= state.last_capture:
        deny.append("CAPTURE_REPLAY")
    if status := _age(frame.tick, now):
        deny.append(f"FRAME_{status}")
    if frame.support != "CONFIRMED":
        deny.append("SUPPORT_UNCONFIRMED")
    for label, key, reading in (("LEFT", "L", frame.left), ("RIGHT", "R", frame.right)):
        if reading is None:
            deny.append(f"{label}_UNKNOWN")
            continue
        if reading.source != f"injected-{key}-end":
            deny.append(f"{label}_SOURCE")
        if reading.revision != MODEL:
            deny.append(f"{label}_REVISION")
        if reading.position != "OPEN":
            deny.append(f"{label}_NOT_OPEN")
        if status := _age(reading.tick, now):
            deny.append(f"{label}_{status}")
        if (reading.capture, reading.tick) != (frame.capture, frame.tick):
            deny.append(f"{label}_UNSYNC")
    if deny:
        return Decision(False, tuple(deny), state)

    if completion is None:
        return Decision(True, ("COMPLETION_REQUIRED",), state)
    expected = Completion("injected-cube-relative-readback", MODEL, frame.capture,
                          state.generation, delta, delta, state.layers)
    if completion != expected:
        return Decision(True, ("COMPLETION_MISMATCH",), state)
    return Decision(True, (), dc.replace(state, b=state.b + delta,
                                          generation=state.generation + 1,
                                          last_capture=frame.capture))


def scenario_rows():
    state = State(42, 0, "fixture-layer-digest", 0)
    left = End("injected-L-end", MODEL, 7, 100, "OPEN")
    right = End("injected-R-end", MODEL, 7, 100, "OPEN")
    good = Frame(state.a, 7, 100, left, right, "CONFIRMED")
    cases = (
        ("both_fresh", good, "match"),
        ("left_only", dc.replace(good, right=None), "match"),
        ("right_only", dc.replace(good, left=None), "match"),
        ("both_unknown", dc.replace(good, left=None, right=None), "match"),
        ("left_closed", dc.replace(good, left=dc.replace(left, position="CLOSED")), "match"),
        ("left_expired", dc.replace(good, left=dc.replace(left, tick=98)), "match"),
        ("right_expired", dc.replace(good, right=dc.replace(right, tick=98)), "match"),
        ("mixed_frames", dc.replace(good, right=dc.replace(right, capture=6)), "match"),
        ("one_source_reused", dc.replace(good, right=left), "match"),
        ("wrong_revision", dc.replace(good, left=dc.replace(left, revision="old")), "match"),
        ("support_lost", dc.replace(good, support="LOST"), "match"),
        ("completion_missing", good, "missing"),
        ("cube_did_not_follow", good, "slip"),
    )
    rows = []
    for name, frame, kind in cases:
        for delta in (-15, 15):
            complete = None if kind == "missing" else Completion(
                "injected-cube-relative-readback", MODEL, 7, 0, delta,
                0 if kind == "slip" else delta, state.layers)
            result = simulate(state, frame, 103, delta, complete)
            rows.append(dict(case=name, a_reading=frame.a, test_delta_deg=delta,
                             inputs=dc.asdict(frame), now_tick=103,
                             completion=None if complete is None else dc.asdict(complete),
                             simulated_intent=result.simulated_intent,
                             reasons=result.reasons, b_state_updated=result.state is not state,
                             before=dc.asdict(state), after=dc.asdict(result.state),
                             hardware_commands=result.hardware_commands))
    return rows


def report():
    rows = scenario_rows()
    valid = sum(row["b_state_updated"] for row in rows)
    blocked = sum(not row["simulated_intent"] for row in rows)
    assert valid == 2 and blocked == 20 and len(rows) == 26
    assert all(not row["hardware_commands"] and row["before"]["layers"] == row["after"]["layers"]
               and (row["b_state_updated"] or row["before"] == row["after"]) for row in rows)
    return dict(scope="HOLD_PHYSICAL_SYNTHETIC_INTERLOCK_ONLY",
                local_stock50_source_sha256=MODEL, hardware_connected=False,
                firmware_changed=False, maximum_synthetic_age_ticks=MAX_AGE_TICKS,
                signed_cases=len(rows), admission_blocked=blocked,
                completion_withheld=len(rows)-blocked-valid, simulated_b_commits=valid,
                physical_layer_updates=0, simulated_layer_updates=0, hardware_commands=0, rows=rows)


if __name__ == "__main__":
    import json
    print(json.dumps(report(), ensure_ascii=False, sort_keys=True, indent=2))
