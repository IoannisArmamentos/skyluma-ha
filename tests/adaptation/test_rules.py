"""Tests for the rules of the adaptation."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from custom_components.skyluma.adaptation import (
    MAX_EVENTS,
    AdaptationEvent,
    AdaptationState,
    ChangeReason,
    FeedbackError,
    FeedbackStatus,
    FeedbackView,
    SupersededError,
    airing,
    feedback_view,
    rebase,
    recover,
    reset,
    submit_too_cold,
    track,
)
from custom_components.skyluma.decision import (
    Airing,
    VentilationThresholds,
    Verdict,
    evaluate_ventilation,
)

from ..decision.conftest import snapshot

T0 = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
MAXIMUM = 40.0
START = AdaptationState(baseline=12.0)


def minutes(count: float) -> datetime:
    return T0 + timedelta(minutes=count)


def rate(state: AdaptationState, at: float) -> AdaptationState:
    """Start a new recommendation at minute `at` and rate it a minute later."""
    state = track(state, Verdict.NO_ACTION_NEEDED, minutes(at - 1))
    state = track(state, Verdict.VENTILATE, minutes(at))
    return submit_too_cold(state, now=minutes(at + 1), maximum=MAXIMUM)


def status(state: AdaptationState, at: float) -> FeedbackStatus:
    return feedback_view(state, now=minutes(at), maximum=MAXIMUM).status


def problem(state: AdaptationState, at: float) -> FeedbackStatus | None:
    """Return why a rating would be refused at minute `at`, or None."""
    found = status(state, at)
    rateable = (FeedbackStatus.ACTIVE, FeedbackStatus.PREVIOUS)
    return None if found in rateable else found


# Recommendations


def test_recommendation_starts_when_ventilation_is_recommended() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))

    assert state.recommendation is not None
    assert state.recommendation.number == 1
    assert state.recommendation.started_at == T0
    assert state.recommendation.ended_at is None


def test_repeated_decisions_do_not_start_a_new_recommendation() -> None:
    """Polls and unchanged sensor reports leave the recommendation as it is."""
    first = track(START, Verdict.VENTILATE, minutes(0))

    state = first
    for minute in range(1, 120):
        state = track(state, Verdict.VENTILATE, minutes(minute))

    assert state is first


@pytest.mark.parametrize(
    "verdict",
    [Verdict.DO_NOT_VENTILATE, Verdict.NO_ACTION_NEEDED, Verdict.NO_RECOMMENDATION],
)
def test_changed_conditions_end_the_recommendation(verdict: Verdict) -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))

    state = track(state, verdict, minutes(10))
    again = track(state, Verdict.VENTILATE, minutes(11))

    assert state.recommendation is not None
    assert state.recommendation.ended_at == minutes(10)
    assert not state.recommendation.resumable
    assert again.recommendation is not None
    assert again.recommendation.number == state.recommendation.number + 1
    assert again.recommendation.started_at == minutes(11)


@pytest.mark.parametrize(
    ("gap", "same"),
    [
        (timedelta(seconds=5), True),
        (timedelta(minutes=16), True),
        (timedelta(hours=1), True),
        (timedelta(hours=1, seconds=1), False),
        (timedelta(hours=8), False),
    ],
)
def test_loss_of_data_for_an_hour_does_not_create_a_new_recommendation(
    gap: timedelta, same: bool
) -> None:
    """A sensor that drops out, or a restart, is the same recommendation."""
    before = track(START, Verdict.VENTILATE, minutes(0))
    lost = track(before, Verdict.INSUFFICIENT_DATA, minutes(10))
    assert lost.recommendation is not None
    assert lost.recommendation.resumable

    back = track(lost, Verdict.VENTILATE, minutes(10) + gap)

    assert back.recommendation is not None
    assert (back.recommendation == before.recommendation) is same


def humid(state: AdaptationState, at: float) -> AdaptationState:
    return track(state, Verdict.VENTILATE, minutes(at), humidity=True)


def unchecked(state: AdaptationState, at: float) -> AdaptationState:
    """PM2.5 alone needs no action, and the humidity is not known."""
    return track(state, Verdict.NO_ACTION_NEEDED, minutes(at), humidity=None)


def number(state: AdaptationState) -> int:
    assert state.recommendation is not None
    return state.recommendation.number


@pytest.mark.parametrize(("gap", "same"), [(45, True), (60, True), (60.1, False)])
@pytest.mark.parametrize("verdict", ["unchecked", "insufficient"])
def test_unknown_humidity_interrupts_a_recommendation_because_of_it(
    verdict: str, gap: float, same: bool
) -> None:
    state = humid(START, 0)
    assert airing(state, minutes(0)) == Airing(for_humidity=True)
    # Reports of other sensors meanwhile change nothing.
    for minute in (15, 20, 30):
        state = (
            unchecked(state, minute)
            if verdict == "unchecked"
            else track(state, Verdict.INSUFFICIENT_DATA, minutes(minute))
        )

    waiting = Airing(for_humidity=True, interrupted=True) if same else None
    assert airing(state, minutes(15 + gap)) == waiting
    assert number(humid(state, 15 + gap)) == (1 if same else 2)


def test_known_end_of_the_humidity_is_final() -> None:
    state = unchecked(humid(START, 0), 15)
    state = track(state, Verdict.NO_ACTION_NEEDED, minutes(20))
    state = unchecked(state, 35)

    assert not airing(state, minutes(36))
    assert number(humid(state, 40)) == 2


@pytest.mark.parametrize("interrupted", [False, True])
def test_pm25_during_a_recommendation_because_of_humidity_is_a_new_one(
    interrupted: bool,
) -> None:
    state = humid(START, 0)
    if interrupted:
        state = unchecked(state, 15)

    state = track(state, Verdict.VENTILATE, minutes(16))
    assert number(state) == 2
    assert airing(state, minutes(16)) == Airing(for_humidity=False)

    # The humidity that is left when PM2.5 has fallen is no news.
    assert number(humid(state, 30)) == 2


def test_unknown_humidity_does_not_keep_a_recommendation_because_of_pm25() -> None:
    state = unchecked(track(START, Verdict.VENTILATE, minutes(0)), 10)

    assert number(track(state, Verdict.VENTILATE, minutes(11))) == 2


@pytest.mark.parametrize("ended", [False, True])
def test_reason_is_stored(ended: bool) -> None:
    state = humid(START, 0)
    if ended:
        state = track(state, Verdict.DO_NOT_VENTILATE, minutes(5))

    assert AdaptationState.from_dict(state.as_dict()) == state


# A rating that names its recommendation


@pytest.mark.parametrize("ended", [False, True])
def test_named_recommendation_is_rated_while_it_is_the_latest(ended: bool) -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    if ended:
        state = track(state, Verdict.NO_ACTION_NEEDED, minutes(10))

    rated = submit_too_cold(
        state, now=minutes(20), maximum=MAXIMUM, recommended_at=minutes(0)
    )

    assert rated == submit_too_cold(state, now=minutes(20), maximum=MAXIMUM)
    with pytest.raises(FeedbackError, match="already_rated"):
        submit_too_cold(
            rated, now=minutes(21), maximum=MAXIMUM, recommended_at=minutes(0)
        )


@pytest.mark.parametrize("rated", [False, True])
def test_rating_that_names_an_earlier_recommendation_is_refused(rated: bool) -> None:
    state = rate(START, 0) if rated else track(START, Verdict.VENTILATE, minutes(0))
    state = track(state, Verdict.NO_ACTION_NEEDED, minutes(5))
    state = track(state, Verdict.VENTILATE, minutes(6))

    with pytest.raises(SupersededError):
        submit_too_cold(
            state, now=minutes(7), maximum=MAXIMUM, recommended_at=minutes(0)
        )
    assert status(state, 7) is FeedbackStatus.ACTIVE


def test_named_rating_without_any_recommendation_says_so() -> None:
    with pytest.raises(FeedbackError, match="no_recommendation"):
        submit_too_cold(START, now=minutes(1), maximum=MAXIMUM, recommended_at=T0)


# The indoor air recovers


def test_recovered_air_ends_an_interrupted_recommendation_for_good() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    # While ventilating is recommended there is nothing to end.
    assert recover(state) is state

    state = recover(track(state, Verdict.INSUFFICIENT_DATA, minutes(5)))

    assert airing(state, minutes(5)) is None
    assert recover(state) is state
    assert number(track(state, Verdict.VENTILATE, minutes(6))) == 2


@pytest.mark.parametrize("recovered", [False, True])
@pytest.mark.parametrize("stored", [False, True])
@pytest.mark.parametrize("lowered_by", ["reset", "rebase"])
def test_lowered_minimum_brings_back_only_what_has_not_recovered(
    recovered: bool, stored: bool, lowered_by: str
) -> None:
    state = rate(rate(rate(START, 10), 20), 30)
    state = track(state, Verdict.DO_NOT_VENTILATE, minutes(32))
    if recovered:
        state = recover(state)
    if stored:
        state = AdaptationState.from_dict(state.as_dict())

    if lowered_by == "reset":
        state = reset(state, now=minutes(40))
    else:
        state = rebase(state, 11.0, now=minutes(40))
    state = track(state, Verdict.VENTILATE, minutes(41))

    assert number(state) == (4 if recovered else 3)
    assert status(state, 41) is (
        FeedbackStatus.ACTIVE if recovered else FeedbackStatus.ALREADY_RATED
    )


# The heat outside, while the room's temperature is not known


def hot(state: AdaptationState, at: float, *, unchecked: bool) -> AdaptationState:
    return track(
        state, Verdict.NO_RECOMMENDATION, minutes(at), heat_unchecked=unchecked
    )


@pytest.mark.parametrize(("gap", "same"), [(45, True), (60, True), (60.1, False)])
def test_silent_room_sensor_interrupts_a_recommendation_in_the_heat(
    gap: float, same: bool
) -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    for minute in (15, 20, 30):
        state = hot(state, minute, unchecked=True)

    waiting = Airing(for_humidity=False, interrupted=True) if same else None
    assert airing(state, minutes(15 + gap)) == waiting
    resumed = track(state, Verdict.VENTILATE, minutes(15 + gap))
    assert number(resumed) == (1 if same else 2)


def test_known_heat_ends_a_recommendation() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))

    assert airing(hot(state, 5, unchecked=False), minutes(5)) is None
    # Also when it was interrupted before.
    state = hot(hot(state, 15, unchecked=True), 20, unchecked=False)
    assert airing(state, minutes(20)) is None
    assert number(track(state, Verdict.VENTILATE, minutes(21))) == 2


def test_dropout_after_a_resumed_recommendation_has_an_hour_of_its_own() -> None:
    state = hot(track(START, Verdict.VENTILATE, minutes(0)), 15, unchecked=True)
    state = track(state, Verdict.VENTILATE, minutes(60))
    state = track(state, Verdict.INSUFFICIENT_DATA, minutes(70))

    assert number(track(state, Verdict.VENTILATE, minutes(130))) == 1
    assert number(track(state, Verdict.VENTILATE, minutes(130.1))) == 2


def test_heat_teaches_nothing() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    state = hot(state, 5, unchecked=False)

    assert (state.ratings, state.adjustment, state.events) == (0, 0.0, ())
    assert status(state, 10) is FeedbackStatus.PREVIOUS


def test_other_verdict_after_lost_data_ends_the_recommendation_for_good() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    state = track(state, Verdict.INSUFFICIENT_DATA, minutes(10))
    state = track(state, Verdict.NO_ACTION_NEEDED, minutes(11))
    assert state.recommendation is not None
    assert state.recommendation.ended_at == minutes(10)
    assert not state.recommendation.resumable

    back = track(state, Verdict.VENTILATE, minutes(12))

    assert back.recommendation is not None
    assert back.recommendation.started_at == minutes(12)


def test_lost_data_after_another_verdict_does_not_make_it_resumable() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    ended = track(state, Verdict.NO_ACTION_NEEDED, minutes(10))

    assert track(ended, Verdict.INSUFFICIENT_DATA, minutes(11)) is ended


@pytest.mark.parametrize("verdict", list(Verdict)[1:])
def test_nothing_is_tracked_before_the_first_recommendation(verdict: Verdict) -> None:
    assert track(START, verdict, minutes(0)) is START


def test_recommendations_at_the_same_instant_are_still_different() -> None:
    state = track(START, Verdict.VENTILATE, T0)
    state = track(state, Verdict.NO_ACTION_NEEDED, T0)
    state = track(state, Verdict.VENTILATE, T0)

    assert state.recommendation is not None
    assert state.recommendation.number == 2


# Feedback


def test_one_and_two_ratings_do_not_change_the_minimum() -> None:
    one = rate(START, 10)
    two = rate(one, 20)

    assert (one.ratings, one.adjustment, one.effective_minimum) == (1, 0.0, 12.0)
    assert (two.ratings, two.adjustment, two.effective_minimum) == (2, 0.0, 12.0)
    assert two.events == ()


def test_third_rating_raises_the_minimum_by_one_degree() -> None:
    state = rate(rate(rate(START, 10), 20), 30)

    assert state.adjustment == 1.0
    assert state.effective_minimum == 13.0
    assert state.baseline == 12.0
    # The count starts again.
    assert state.ratings == 0
    assert state.events == (
        AdaptationEvent(
            at=minutes(31),
            previous=12.0,
            new=13.0,
            reason=ChangeReason.TOO_COLD_FEEDBACK,
        ),
    )


def test_several_adaptations_in_a_row() -> None:
    state = START
    for index in range(7):
        state = rate(state, 10 * (index + 1))

    assert state.effective_minimum == 14.0
    assert state.ratings == 1
    assert [(event.previous, event.new) for event in state.events] == [
        (12.0, 13.0),
        (13.0, 14.0),
    ]


def test_same_recommendation_cannot_be_rated_twice() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    state = submit_too_cold(state, now=minutes(1), maximum=MAXIMUM)

    # Not later, not after further decisions, not after it ended.
    for at, verdict in (
        (2, Verdict.VENTILATE),
        (30, Verdict.VENTILATE),
        (31, Verdict.NO_ACTION_NEEDED),
    ):
        state = track(state, verdict, minutes(at))
        assert problem(state, at) is FeedbackStatus.ALREADY_RATED
        with pytest.raises(FeedbackError) as error:
            submit_too_cold(state, now=minutes(at), maximum=MAXIMUM)
        assert error.value.problem is FeedbackStatus.ALREADY_RATED
    assert state.ratings == 1


def test_recommendation_that_resumed_after_lost_data_is_still_rated() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    state = submit_too_cold(state, now=minutes(1), maximum=MAXIMUM)
    state = track(state, Verdict.INSUFFICIENT_DATA, minutes(2))
    state = track(state, Verdict.VENTILATE, minutes(3))

    assert problem(state, 4) is FeedbackStatus.ALREADY_RATED


def test_third_rating_cannot_be_repeated_on_the_same_recommendation() -> None:
    """After an adaptation the count is zero, but the recommendation stays rated."""
    state = rate(rate(rate(START, 10), 20), 30)

    assert problem(state, 32) is FeedbackStatus.ALREADY_RATED


def test_rating_without_any_recommendation_is_refused() -> None:
    assert problem(START, 0) is FeedbackStatus.NO_RECOMMENDATION
    with pytest.raises(FeedbackError, match="no_recommendation"):
        submit_too_cold(START, now=T0, maximum=MAXIMUM)


@pytest.mark.parametrize(
    ("after", "expected"),
    [
        (timedelta(minutes=1), None),
        (timedelta(hours=1), None),
        (timedelta(hours=1, seconds=1), FeedbackStatus.EXPIRED),
        (timedelta(days=2), FeedbackStatus.EXPIRED),
    ],
)
def test_ended_recommendation_can_be_rated_for_one_hour(
    after: timedelta, expected: FeedbackStatus | None
) -> None:
    """Somebody who aired the room can still answer afterwards."""
    state = track(START, Verdict.VENTILATE, minutes(0))
    state = track(state, Verdict.NO_ACTION_NEEDED, minutes(10))

    view = feedback_view(state, now=minutes(10) + after, maximum=MAXIMUM)

    assert view.status is (expected or FeedbackStatus.PREVIOUS)
    assert view.recommended_at == minutes(0)
    assert view.ended_at == minutes(10)
    assert view.rate_until == minutes(70)
    if expected is not None:
        with pytest.raises(FeedbackError, match="expired"):
            submit_too_cold(state, now=minutes(10) + after, maximum=MAXIMUM)


def test_recommendation_interrupted_by_lost_data_can_be_rated() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    state = track(state, Verdict.INSUFFICIENT_DATA, minutes(10))

    assert problem(state, 11) is None


@pytest.mark.parametrize(
    ("baseline", "adjustment", "expected"),
    [
        (38.0, 0.0, None),
        (38.0, 1.0, None),  # 39 -> 40 is still allowed
        (39.5, 0.0, FeedbackStatus.LIMIT_REACHED),
        (38.0, 2.0, FeedbackStatus.LIMIT_REACHED),
        (40.0, 0.0, FeedbackStatus.LIMIT_REACHED),
    ],
)
def test_minimum_is_never_raised_above_the_supported_maximum(
    baseline: float, adjustment: float, expected: FeedbackStatus | None
) -> None:
    state = AdaptationState(baseline=baseline, adjustment=adjustment, ratings=2)
    state = track(state, Verdict.VENTILATE, minutes(0))

    assert problem(state, 1) is expected
    if expected is None:
        adapted = submit_too_cold(state, now=minutes(1), maximum=MAXIMUM)
        assert adapted.effective_minimum == baseline + adjustment + 1.0
        assert adapted.effective_minimum <= MAXIMUM
    else:
        with pytest.raises(FeedbackError, match="limit_reached"):
            submit_too_cold(state, now=minutes(1), maximum=MAXIMUM)


def test_state_without_a_baseline_accepts_no_rating() -> None:
    state = track(AdaptationState(), Verdict.VENTILATE, minutes(0))

    assert problem(state, 1) is FeedbackStatus.LIMIT_REACHED


def test_rating_leaves_the_given_state_untouched() -> None:
    before = track(START, Verdict.VENTILATE, minutes(0))

    after = submit_too_cold(before, now=minutes(1), maximum=MAXIMUM)

    assert before.ratings == 0
    assert after is not before


def test_feedback_view_tells_the_situations_apart() -> None:
    assert feedback_view(START, now=T0, maximum=MAXIMUM) == FeedbackView(
        status=FeedbackStatus.NO_RECOMMENDATION
    )

    active = track(START, Verdict.VENTILATE, minutes(0))
    assert feedback_view(active, now=minutes(5), maximum=MAXIMUM) == FeedbackView(
        status=FeedbackStatus.ACTIVE, recommended_at=minutes(0)
    )

    ended = track(active, Verdict.DO_NOT_VENTILATE, minutes(10))
    assert feedback_view(ended, now=minutes(20), maximum=MAXIMUM) == FeedbackView(
        status=FeedbackStatus.PREVIOUS,
        recommended_at=minutes(0),
        ended_at=minutes(10),
        rate_until=minutes(70),
    )

    rated = submit_too_cold(ended, now=minutes(20), maximum=MAXIMUM)
    assert status(rated, 21) is FeedbackStatus.ALREADY_RATED
    # Once the time is over it no longer matters whether it was rated.
    assert status(rated, 71) is FeedbackStatus.EXPIRED
    assert status(ended, 71) is FeedbackStatus.EXPIRED


# Reset and manual changes


def test_reset_restores_the_configured_minimum() -> None:
    adapted = rate(rate(rate(rate(START, 10), 20), 30), 40)
    assert (adapted.effective_minimum, adapted.ratings) == (13.0, 1)

    state = reset(adapted, now=minutes(50))

    assert state.effective_minimum == 12.0
    assert (state.adjustment, state.ratings) == (0.0, 0)
    assert state.events[-1] == AdaptationEvent(
        at=minutes(50), previous=13.0, new=12.0, reason=ChangeReason.RESET
    )
    # A reset is no way to count the same recommendation twice.
    assert state.last_rated == adapted.last_rated
    assert problem(state, 51) is FeedbackStatus.ALREADY_RATED
    assert rate(state, 60).ratings == 1
    # The recommendation itself is not forgotten.
    assert state.recommendation is not None
    assert state.recommendation.number == 4


def test_reset_after_an_adaptation_does_not_offer_the_same_advice_for_rating() -> None:
    """Raising the minimum ended the recommendation; the reset brings it back."""
    adapted = rate(rate(rate(START, 10), 20), 30)
    ended = track(adapted, Verdict.DO_NOT_VENTILATE, minutes(31))

    state = reset(ended, now=minutes(32))
    back = track(state, Verdict.VENTILATE, minutes(32))

    assert back.recommendation is not None
    assert back.recommendation.number == 3
    assert back.recommendation.ended_at is None
    assert problem(back, 33) is FeedbackStatus.ALREADY_RATED
    # Later, or after the advice changed for another reason, it is a new one.
    late = track(state, Verdict.VENTILATE, minutes(91) + timedelta(seconds=1))
    assert late.recommendation is not None
    assert late.recommendation.number == 4
    other = track(state, Verdict.NO_ACTION_NEEDED, minutes(32))
    again = track(other, Verdict.VENTILATE, minutes(33))
    assert again.recommendation is not None
    assert again.recommendation.number == 4


def test_reset_with_nothing_learned_does_not_reopen_what_has_ended() -> None:
    """Clean air ended it, so the next smoke is a new recommendation."""
    ended = track(rate(START, 10), Verdict.NO_ACTION_NEEDED, minutes(20))

    state = reset(ended, now=minutes(21))
    assert (state.ratings, state.recommendation) == (0, ended.recommendation)

    missing = track(state, Verdict.INSUFFICIENT_DATA, minutes(22))
    again = track(missing, Verdict.VENTILATE, minutes(40))
    assert again.recommendation is not None
    assert again.recommendation.number == 2
    assert problem(again, 41) is None


def test_reset_with_nothing_learned_keeps_an_interrupted_recommendation() -> None:
    missing = track(rate(START, 10), Verdict.INSUFFICIENT_DATA, minutes(20))

    back = track(reset(missing, now=minutes(21)), Verdict.VENTILATE, minutes(40))

    assert back.recommendation is not None
    assert back.recommendation.number == 1
    assert problem(back, 41) is FeedbackStatus.ALREADY_RATED


def test_reset_leaves_an_unrated_ended_recommendation_as_it_is() -> None:
    state = track(START, Verdict.VENTILATE, minutes(0))
    ended = track(state, Verdict.NO_ACTION_NEEDED, minutes(10))

    assert reset(ended, now=minutes(11)).recommendation == ended.recommendation


def test_reset_of_ratings_alone_is_not_logged_as_a_change() -> None:
    state = reset(rate(START, 10), now=minutes(20))

    assert (state.ratings, state.events) == (0, ())


def test_reset_of_an_untouched_state_changes_nothing() -> None:
    assert reset(START, now=T0) == START


def test_first_use_takes_the_configured_minimum() -> None:
    state = rebase(AdaptationState(), 12.0, now=T0)

    assert (state.baseline, state.effective_minimum, state.events) == (12.0, 12.0, ())


def test_unchanged_configuration_keeps_what_was_learned() -> None:
    adapted = rate(rate(rate(START, 10), 20), 30)

    assert rebase(adapted, 12.0, now=minutes(40)) is adapted


@pytest.mark.parametrize("baseline", [10.0, 12.5, 13.0, 15.0])
def test_changed_configuration_replaces_what_was_learned(baseline: float) -> None:
    adapted = rate(rate(rate(rate(START, 10), 20), 30), 40)

    state = rebase(adapted, baseline, now=minutes(50))

    assert state.baseline == baseline
    assert state.effective_minimum == baseline
    assert (state.adjustment, state.ratings) == (0.0, 0)
    assert problem(state, 51) is FeedbackStatus.ALREADY_RATED
    assert state.events[-1] == AdaptationEvent(
        at=minutes(50),
        previous=13.0,
        new=baseline,
        reason=ChangeReason.BASELINE_CHANGED,
    )


def test_changed_configuration_without_adjustment_clears_ratings_quietly() -> None:
    state = rebase(rate(START, 10), 14.0, now=minutes(20))

    assert (state.baseline, state.ratings, state.events) == (14.0, 0, ())


def test_log_keeps_only_the_latest_changes() -> None:
    state = AdaptationState(baseline=-30.0)
    for index in range(3 * (MAX_EVENTS + 5)):
        state = rate(state, 10 * (index + 1))

    assert len(state.events) == MAX_EVENTS
    assert state.events[-1].new == state.effective_minimum == -30.0 + MAX_EVENTS + 5
    assert state.events[0].previous == -25.0


# The approved scenario


def test_t4_three_ratings_turn_the_recommendation_into_advice_against() -> None:
    """T4: indoor 40 μg/m³, outdoor 8 μg/m³, 12.5 °C, minimum 12 °C."""
    conditions = snapshot(indoor=40, outdoor=8, temperature=12.5)

    def decide(state: AdaptationState):
        assert state.baseline is not None
        return evaluate_ventilation(
            conditions,
            VentilationThresholds(
                outdoor_temperature_min=state.baseline,
                outdoor_temperature_adjustment=state.adjustment,
            ),
        )

    state = START
    before = decide(state)
    assert before.verdict is Verdict.VENTILATE
    assert before.thresholds.effective_outdoor_temperature_min == 12.0

    # Three different recommendations, each rated "too cold".
    for at in (10, 20, 30):
        assert decide(state).verdict is Verdict.VENTILATE
        state = rate(state, at)

    assert state.effective_minimum == 13.0
    after = decide(state)
    assert after.verdict is Verdict.DO_NOT_VENTILATE
    assert after.explanation == (
        "Avoid ventilating because of the low outdoor temperature: "
        "the outdoor temperature is estimated at 12.5 °C "
        "(below 13, raised from 12 by your feedback)."
    )
    # Nothing but the learned adjustment differs.
    assert after.indoor_pm25 is before.indoor_pm25
    assert after.outdoor_pm25 is before.outdoor_pm25
    assert after.outdoor_temperature is before.outdoor_temperature
    assert after.thresholds == replace(
        before.thresholds, outdoor_temperature_adjustment=1.0
    )

    restored = decide(reset(state, now=minutes(60)))
    assert restored == before
