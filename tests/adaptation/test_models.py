"""Tests for storing the adaptation state."""

from datetime import UTC, datetime, timedelta, timezone
import json
from typing import Any

import pytest

from custom_components.skyluma.adaptation import (
    MAX_EVENTS,
    AdaptationEvent,
    AdaptationState,
    ChangeReason,
    Recommendation,
)

T0 = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)

FULL = AdaptationState(
    baseline=12.0,
    adjustment=2.0,
    ratings=1,
    last_rated=7,
    recommendation=Recommendation(
        number=7,
        started_at=T0 - timedelta(hours=1),
        ended_at=T0 - timedelta(minutes=30),
        resumable=True,
    ),
    events=(
        AdaptationEvent(
            at=T0 - timedelta(days=2),
            previous=12.0,
            new=13.0,
            reason=ChangeReason.TOO_COLD_FEEDBACK,
        ),
        AdaptationEvent(
            at=T0 - timedelta(days=1),
            previous=13.0,
            new=14.0,
            reason=ChangeReason.TOO_COLD_FEEDBACK,
        ),
    ),
)


@pytest.mark.parametrize(
    "state",
    [
        AdaptationState(),
        AdaptationState(baseline=12.0),
        AdaptationState(
            baseline=12.0,
            recommendation=Recommendation(number=1, started_at=T0),
        ),
        FULL,
    ],
)
def test_state_survives_being_stored_as_json(state: AdaptationState) -> None:
    stored = json.loads(json.dumps(state.as_dict()))

    assert AdaptationState.from_dict(stored) == state


def test_effective_minimum() -> None:
    assert AdaptationState().effective_minimum is None
    assert AdaptationState(baseline=12.0).effective_minimum == 12.0
    assert FULL.effective_minimum == 14.0


def test_stored_times_are_read_as_utc() -> None:
    data = FULL.as_dict()
    data["recommendation"]["started_at"] = datetime(
        2026, 12, 26, 13, 0, tzinfo=timezone(timedelta(hours=2))
    ).isoformat()

    state = AdaptationState.from_dict(data)

    assert state.recommendation is not None
    assert state.recommendation.started_at == T0 - timedelta(hours=1)
    assert state.recommendation.started_at.tzinfo is UTC


def test_overlong_log_is_cut_to_the_latest_changes() -> None:
    data = FULL.as_dict()
    data["events"] = [
        {"at": T0.isoformat(), "previous": n, "new": n + 1, "reason": "reset"}
        for n in range(MAX_EVENTS + 20)
    ]

    state = AdaptationState.from_dict(data)

    assert len(state.events) == MAX_EVENTS
    assert state.events[-1].new == MAX_EVENTS + 20


def _changed(path: tuple[Any, ...], value: Any) -> dict[str, Any]:
    data: Any = FULL.as_dict()
    target = data
    for key in path[:-1]:
        target = target[key]
    if value is ...:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return data


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        "text",
        {},
        _changed(("adjustment",), ...),
        _changed(("adjustment",), -1.0),
        _changed(("adjustment",), "1"),
        _changed(("adjustment",), True),
        _changed(("adjustment",), float("nan")),
        _changed(("baseline",), "12"),
        _changed(("baseline",), float("inf")),
        _changed(("ratings",), 3),
        _changed(("ratings",), -1),
        _changed(("ratings",), 1.5),
        _changed(("ratings",), True),
        _changed(("last_rated",), "7"),
        _changed(("last_rated",), True),
        _changed(("recommendation",), "now"),
        _changed(("recommendation", "number"), "5"),
        _changed(("recommendation", "number"), True),
        _changed(("recommendation", "number"), ...),
        _changed(("recommendation", "resumable"), "yes"),
        _changed(("recommendation", "recovered"), "yes"),
        _changed(("recommendation", "for_humidity"), "yes"),
        _changed(("recommendation", "started_at"), "yesterday"),
        _changed(("recommendation", "started_at"), "2026-12-26T12:00:00"),
        _changed(("recommendation", "ended_at"), 12),
        _changed(("events",), None),
        _changed(("events", 0, "reason"), "because"),
        _changed(("events", 0, "at"), None),
        _changed(("events", 0, "new"), "13"),
        _changed(("events", 0, "previous"), ...),
    ],
)
def test_damaged_state_is_rejected_as_a_whole(data: Any) -> None:
    with pytest.raises(ValueError, match="Invalid adaptation state"):
        AdaptationState.from_dict(data)


def test_state_written_by_an_earlier_version_is_read() -> None:
    data = _changed(("recommendation", "recovered"), ...)
    del data["recommendation"]["for_humidity"]

    assert AdaptationState.from_dict(data) == FULL


# Damaged data


def test_salvage_of_a_valid_state_changes_nothing() -> None:
    assert AdaptationState.salvage(FULL.as_dict()) == FULL


@pytest.mark.parametrize("data", [None, [], "text", 7])
def test_salvage_of_something_else_than_a_state_starts_again(data: Any) -> None:
    assert AdaptationState.salvage(data) == AdaptationState()


def test_one_damaged_change_does_not_cost_what_was_learned() -> None:
    data = _changed(("events", 0, "reason"), "because")

    state = AdaptationState.salvage(data)

    assert (state.baseline, state.adjustment, state.ratings) == (12.0, 2.0, 1)
    assert state.recommendation == FULL.recommendation
    assert state.last_rated == FULL.last_rated
    assert state.events == FULL.events[1:]


@pytest.mark.parametrize("events", [None, "many", {"a": 1}])
def test_unreadable_log_is_dropped_alone(events: Any) -> None:
    state = AdaptationState.salvage(_changed(("events",), events))

    assert (state.effective_minimum, state.ratings, state.events) == (14.0, 1, ())


def test_damaged_recommendation_is_dropped_alone() -> None:
    state = AdaptationState.salvage(_changed(("recommendation", "started_at"), 5))

    assert state.recommendation is None
    assert (state.effective_minimum, state.ratings) == (14.0, 1)
    assert state.last_rated == FULL.last_rated


def test_recommendation_with_a_lost_rating_counts_as_rated() -> None:
    """Otherwise a recommendation could be counted a second time."""
    state = AdaptationState.salvage(_changed(("last_rated",), "seven"))

    assert state.recommendation == FULL.recommendation
    assert state.last_rated == 7

    without = _changed(("last_rated",), "seven")
    without["recommendation"] = None
    assert AdaptationState.salvage(without).last_rated is None


def test_adjustment_is_not_kept_without_the_minimum_it_was_learned_on() -> None:
    state = AdaptationState.salvage(_changed(("baseline",), "twelve"))

    assert (state.baseline, state.adjustment) == (None, 0.0)
    assert state.ratings == 1


@pytest.mark.parametrize(
    ("path", "value", "kept"),
    [
        (("adjustment",), -3.0, (12.0, 0.0, 1)),
        (("adjustment",), ..., (12.0, 0.0, 1)),
        (("ratings",), 9, (12.0, 2.0, 0)),
    ],
)
def test_damaged_number_falls_back_to_its_default(
    path: tuple[Any, ...], value: Any, kept: tuple[float, float, int]
) -> None:
    state = AdaptationState.salvage(_changed(path, value))

    assert (state.baseline, state.adjustment, state.ratings) == kept
