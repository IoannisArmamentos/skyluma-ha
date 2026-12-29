"""The rules of the adaptation.

A ventilation recommendation lasts from the moment the verdict becomes
"ventilate" until it becomes something else. Polls and sensor reports that
leave the verdict unchanged do not start a new one, and neither does a reading
that is missing for a while. High indoor PM2.5 during a recommendation because
of humidity does. Three "too cold" ratings,
each on a different recommendation, raise the minimum outdoor temperature by
one degree.
"""

from dataclasses import replace
from datetime import datetime

from ..decision import Airing, Verdict
from .models import (
    FEEDBACK_WINDOW,
    MAX_EVENTS,
    RATINGS_NEEDED,
    STEP,
    AdaptationEvent,
    AdaptationState,
    ChangeReason,
    FeedbackError,
    FeedbackStatus,
    FeedbackView,
    Recommendation,
    SupersededError,
)


def _continues(current: Recommendation, now: datetime, *, for_humidity: bool) -> bool:
    """Return whether ventilating now belongs to the latest recommendation."""
    if current.for_humidity and not for_humidity:
        # High indoor PM2.5 is a reason of its own, and is told as such.
        return False
    if current.ended_at is None:
        return True
    return current.resumable and now - current.ended_at <= FEEDBACK_WINDOW


def _next(
    current: Recommendation | None,
    verdict: Verdict,
    now: datetime,
    *,
    humidity: bool | None,
    heat_unchecked: bool,
) -> Recommendation | None:
    if verdict is Verdict.VENTILATE:
        for_humidity = humidity is True
        if current is not None and _continues(current, now, for_humidity=for_humidity):
            return replace(
                current,
                ended_at=None,
                resumable=False,
                for_humidity=for_humidity,
            )
        return Recommendation(
            number=1 if current is None else current.number + 1,
            started_at=now,
            for_humidity=for_humidity,
        )

    if current is None or (current.ended_at is not None and not current.resumable):
        return current
    interrupted = (
        verdict is Verdict.INSUFFICIENT_DATA
        or heat_unchecked
        or (current.for_humidity and humidity is None)
    )
    if current.ended_at is None:
        return replace(current, ended_at=now, resumable=interrupted)
    if interrupted:
        return current
    # Conditions changed while the data was back: it will not resume.
    return replace(current, resumable=False)


def track(
    state: AdaptationState,
    verdict: Verdict,
    now: datetime,
    *,
    humidity: bool | None = False,
    heat_unchecked: bool = False,
) -> AdaptationState:
    """Return the state after a decision with this verdict was made at `now`.

    `humidity` says whether humidity calls for ventilation; None when that could
    not be checked, which does not end a recommendation because of humidity.
    `heat_unchecked` says that only the missing temperature of the room keeps
    ventilating from being recommended, which does not end one either.
    """
    recommendation = _next(
        state.recommendation,
        verdict,
        now,
        humidity=humidity,
        heat_unchecked=heat_unchecked,
    )
    if recommendation == state.recommendation:
        return state
    return replace(state, recommendation=recommendation)


def recover(state: AdaptationState) -> AdaptationState:
    """Return the state after the indoor air no longer called for ventilation.

    A recommendation that has ended is then over for good, whatever ended it and
    whatever was missing: air that gets bad again is another episode.
    """
    current = state.recommendation
    if current is None or current.ended_at is None or current.recovered:
        return state
    return replace(
        state, recommendation=replace(current, resumable=False, recovered=True)
    )


def airing(state: AdaptationState, now: datetime) -> Airing | None:
    """Return the recommendation that is going on, if there is one.

    It is also while a missing reading interrupts it, for as long as it can
    resume. The next reading is then judged as if none had been missing.
    """
    current = state.recommendation
    if current is None or not _continues(
        current, now, for_humidity=current.for_humidity
    ):
        return None
    return Airing(
        for_humidity=current.for_humidity, interrupted=current.ended_at is not None
    )


def feedback_view(
    state: AdaptationState, *, now: datetime, maximum: float
) -> FeedbackView:
    """Return whether a "too cold" rating can be given at `now`, and on what.

    `maximum` is the highest minimum temperature that may be reached.
    """
    recommendation, effective = state.recommendation, state.effective_minimum
    if recommendation is None:
        return FeedbackView(status=FeedbackStatus.NO_RECOMMENDATION)
    ended_at = recommendation.ended_at
    rate_until = None if ended_at is None else ended_at + FEEDBACK_WINDOW

    def view(status: FeedbackStatus) -> FeedbackView:
        return FeedbackView(
            status=status,
            recommended_at=recommendation.started_at,
            ended_at=ended_at,
            rate_until=rate_until,
        )

    if rate_until is not None and now > rate_until:
        return view(FeedbackStatus.EXPIRED)
    if recommendation.number == state.last_rated:
        return view(FeedbackStatus.ALREADY_RATED)
    if effective is None or effective + STEP > maximum:
        return view(FeedbackStatus.LIMIT_REACHED)
    return view(FeedbackStatus.ACTIVE if ended_at is None else FeedbackStatus.PREVIOUS)


def _with_event(
    state: AdaptationState,
    *,
    now: datetime,
    previous: float,
    new: float,
    reason: ChangeReason,
) -> tuple[AdaptationEvent, ...]:
    event = AdaptationEvent(at=now, previous=previous, new=new, reason=reason)
    return (*state.events, event)[-MAX_EVENTS:]


def submit_too_cold(
    state: AdaptationState,
    *,
    now: datetime,
    maximum: float,
    recommended_at: datetime | None = None,
) -> AdaptationState:
    """Return the state after rating the latest recommendation as too cold.

    `maximum` is the highest minimum temperature that may be reached.
    `recommended_at` is when the recommendation began that the rating is about;
    without it, it is about whichever is the latest. Raises SupersededError when
    another one has begun since, and FeedbackError when it cannot be accepted.
    """
    recommendation, effective = state.recommendation, state.effective_minimum
    if (
        recommended_at is not None
        and recommendation is not None
        and recommendation.started_at != recommended_at
    ):
        raise SupersededError
    status = feedback_view(state, now=now, maximum=maximum).status
    if (
        status not in (FeedbackStatus.ACTIVE, FeedbackStatus.PREVIOUS)
        or recommendation is None
        or effective is None
    ):
        raise FeedbackError(status)
    if state.ratings + 1 < RATINGS_NEEDED:
        return replace(
            state, ratings=state.ratings + 1, last_rated=recommendation.number
        )
    return replace(
        state,
        adjustment=state.adjustment + STEP,
        ratings=0,
        last_rated=recommendation.number,
        events=_with_event(
            state,
            now=now,
            previous=effective,
            new=effective + STEP,
            reason=ChangeReason.TOO_COLD_FEEDBACK,
        ),
    )


def _continuing(state: AdaptationState) -> Recommendation | None:
    """Return the recommendation as it is after the minimum was lowered.

    Raising the minimum may have ended the recommendation that was just rated.
    If lowering it brings the same advice back shortly afterwards, that is the
    same recommendation and not a new one to rate. Bad air that came after the
    air had recovered is not the same.
    """
    recommendation = state.recommendation
    if (
        recommendation is not None
        and recommendation.ended_at is not None
        and recommendation.number == state.last_rated
        and not recommendation.recovered
    ):
        return replace(recommendation, resumable=True)
    return recommendation


def reset(state: AdaptationState, *, now: datetime) -> AdaptationState:
    """Return the state with the learned adjustment and the ratings removed.

    The recommendation that was rated last stays rated: a reset is no reason
    to count the same recommendation again. Without an adjustment the minimum
    stays as it is, and a recommendation that has ended has ended for good.
    """
    events = state.events
    if state.adjustment and state.baseline is not None:
        events = _with_event(
            state,
            now=now,
            previous=state.baseline + state.adjustment,
            new=state.baseline,
            reason=ChangeReason.RESET,
        )
    return replace(
        state,
        adjustment=0.0,
        ratings=0,
        recommendation=_continuing(state) if state.adjustment else state.recommendation,
        events=events,
    )


def rebase(
    state: AdaptationState, baseline: float, *, now: datetime
) -> AdaptationState:
    """Return the state for a configured minimum of `baseline`.

    A minimum that the user has changed by hand is a new statement of what
    they want, so it replaces what was learned on top of the old one: the
    adjustment and the ratings start again from zero. As with a reset, the
    recommendation that was rated last stays rated.
    """
    if state.baseline == baseline:
        return state
    if state.baseline is None:
        return replace(state, baseline=baseline)
    events = state.events
    if state.adjustment:
        events = _with_event(
            state,
            now=now,
            previous=state.baseline + state.adjustment,
            new=baseline,
            reason=ChangeReason.BASELINE_CHANGED,
        )
    return replace(
        state,
        baseline=baseline,
        adjustment=0.0,
        ratings=0,
        recommendation=_continuing(state),
        events=events,
    )
