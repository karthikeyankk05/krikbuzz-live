import random

import pytest

from app.simulator import engine
from app.simulator.engine import Outcome


def start():
    return engine.new_innings("Madurai Meteors", "Coastal Kings")


@pytest.mark.parametrize("extra", ["wide", "no_ball"])
def test_illegal_delivery_adds_run_but_no_ball_to_over(extra):
    after = engine.apply(start(), Outcome(extra_type=extra, runs_extra=1))
    assert (after.runs, after.legal_balls) == (1, 0)


def test_byes_are_legal_and_rotate_strike():
    state = start()
    after = engine.apply(state, Outcome(extra_type="bye", runs_extra=1))
    assert after.legal_balls == 1 and after.striker == state.non_striker


def test_over_end_swaps_strike_and_changes_bowler():
    state = first = start()
    for _ in range(6):
        state = engine.apply(state, Outcome())
    assert state.striker == first.non_striker and state.bowler != first.bowler


def test_free_hit_survives_wide_and_blocks_bowled():
    state = engine.apply(start(), Outcome(extra_type="no_ball", runs_extra=1))
    state = engine.apply(state, Outcome(extra_type="wide", runs_extra=1))
    assert state.free_hit
    with pytest.raises(ValueError):
        engine.apply(state, Outcome(wicket_type="bowled"))
    assert not engine.apply(state, Outcome()).free_hit


def test_overs_and_run_rate():
    assert engine.overs_text(27) == "4.3"
    assert engine.run_rate(36, 27) == 8.0
    assert engine.run_rate(0, 0) == 0.0


def test_random_innings_never_reach_invalid_states():
    for seed in range(300):
        rng, state = random.Random(seed), start()
        while not engine.is_complete(state):
            state = engine.apply(state, engine.random_outcome(rng, state.free_hit))
            assert state.wickets <= 10 and state.legal_balls <= 120
            assert state.wickets == 10 or state.striker != state.non_striker
        with pytest.raises(ValueError):
            engine.apply(state, Outcome())
