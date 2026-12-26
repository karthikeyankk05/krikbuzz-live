"""Cricket scoring rules as pure functions: no database, no clock, easy to test."""
import random
from dataclasses import dataclass, replace

SQUADS = {
    "Madurai Meteors": [
        "A. Kumar", "R. Selvam", "V. Anand", "S. Prakash", "M. Irfan", "K. Dinesh",
        "P. Murugan", "J. Thomas", "N. Vignesh", "T. Saran", "B. Hari",
    ],
    "Coastal Kings": [
        "D. Fernando", "H. Qureshi", "L. Menon", "G. Rao", "C. D'Souza", "Y. Shetty",
        "E. Pillai", "F. Khan", "O. Nair", "I. Bose", "U. Reddy",
    ],
}


@dataclass(frozen=True)
class State:
    batting: str
    bowling: str
    striker: str | None
    non_striker: str | None
    bowler: str | None
    runs: int = 0
    wickets: int = 0
    legal_balls: int = 0
    target: int | None = None
    free_hit: bool = False


@dataclass(frozen=True)
class Outcome:
    runs_bat: int = 0
    extra_type: str | None = None  # wide, no_ball, bye, leg_bye
    runs_extra: int = 0
    wicket_type: str | None = None


def bowler_for(team: str, over_index: int) -> str:
    """Five bowlers in rotation: at most 4 overs each and never two in a row."""
    return SQUADS[team][10 - over_index % 5]


def new_innings(batting: str, bowling: str, target: int | None = None) -> State:
    squad = SQUADS[batting]
    return State(batting, bowling, squad[0], squad[1], bowler_for(bowling, 0), target=target)


def is_legal(outcome: Outcome) -> bool:
    return outcome.extra_type not in ("wide", "no_ball")


def is_complete(state: State) -> bool:
    chased = state.target is not None and state.runs >= state.target
    return state.wickets >= 10 or state.legal_balls >= 120 or chased


def validate(state: State, o: Outcome) -> None:
    if is_complete(state):
        raise ValueError("innings is already complete")
    if o.extra_type in ("wide", "bye", "leg_bye") and o.runs_bat:
        raise ValueError("no bat runs on this extra")
    if (o.extra_type is None) != (o.runs_extra == 0):
        raise ValueError("extra type and extra runs must go together")
    if o.wicket_type:
        allowed = {"bowled", "caught", "lbw", "run_out", "stumped"}
        if o.extra_type == "no_ball" or state.free_hit:
            allowed = {"run_out"}
        elif o.extra_type == "wide":
            allowed = {"run_out", "stumped"}
        if o.wicket_type not in allowed or o.runs_bat:
            raise ValueError("this dismissal is not possible here")


def apply(state: State, o: Outcome) -> State:
    """Return the state after one delivery."""
    validate(state, o)
    legal = is_legal(o)
    legal_balls = state.legal_balls + legal
    striker, non_striker, bowler = state.striker, state.non_striker, state.bowler
    wickets = state.wickets

    # Runs the batters physically ran decide who is on strike (penalty runs are not run).
    if o.extra_type == "wide":
        ran = o.runs_extra - 1
    elif o.extra_type in ("bye", "leg_bye"):
        ran = o.runs_extra
    else:
        ran = o.runs_bat
    if ran % 2:
        striker, non_striker = non_striker, striker

    if o.wicket_type:
        wickets += 1
        striker = SQUADS[state.batting][wickets + 1] if wickets < 10 else None

    if legal and legal_balls % 6 == 0:  # end of over
        striker, non_striker = non_striker, striker
        bowler = bowler_for(state.bowling, legal_balls // 6)

    # A no-ball grants a free hit; a wide does not use it up.
    free_hit = o.extra_type == "no_ball" or (state.free_hit and not legal)

    return replace(
        state, runs=state.runs + o.runs_bat + o.runs_extra, wickets=wickets,
        legal_balls=legal_balls, striker=striker, non_striker=non_striker,
        bowler=bowler, free_hit=free_hit,
    )


def overs_text(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def run_rate(runs: int, legal_balls: int) -> float:
    return round(runs * 6 / legal_balls, 2) if legal_balls else 0.0


def random_outcome(rng: random.Random, free_hit: bool = False) -> Outcome:
    kind = rng.choices(
        ["0", "1", "2", "3", "4", "6", "W", "wide", "no_ball", "bye", "leg_bye"],
        weights=[32, 30, 9, 1, 11, 6, 5, 3, 1, 1, 1],
    )[0]
    if kind == "W":
        if free_hit:
            return Outcome()
        return Outcome(wicket_type=rng.choices(
            ["caught", "bowled", "lbw", "run_out", "stumped"], weights=[55, 20, 13, 8, 4])[0])
    if kind == "wide":
        return Outcome(extra_type="wide", runs_extra=1)
    if kind == "no_ball":
        return Outcome(extra_type="no_ball", runs_extra=1, runs_bat=rng.choice([0, 1, 4]))
    if kind in ("bye", "leg_bye"):
        return Outcome(extra_type=kind, runs_extra=rng.choice([1, 1, 2, 4]))
    return Outcome(runs_bat=int(kind))
