"""The rules of the adaptation.

A ventilation recommendation lasts from the moment the verdict becomes
"ventilate" until it becomes something else. Polls and sensor reports that
leave the verdict unchanged do not start a new one. Three "too cold" ratings,
each on a different recommendation, raise the minimum outdoor temperature by
one degree.
"""

from dataclasses import replace
from datetime import datetime

from ..decision import Verdict
from .models import (
    FEEDBACK_WINDOW,
    MAX_EVENTS,
    RATINGS_NEEDED,
    RESUME_WINDOW,
    STEP,
    AdaptationEvent,
    AdaptationState,
    ChangeReason,
    FeedbackError,
    FeedbackStatus,
    FeedbackView,
    Recommendation,
)


def _next(
    current: Recommendation | None, verdict: Verdict, now: datetime
) -> Recommendation | None:
    if verdict is Verdict.VENTILATE:
        if current is None or current.ended_at is not None:
            if (
                current is not None
                and current.ended_at is not None
                and current.resumable
                and now - current.ended_at <= RESUME_WINDOW
            ):
                return replace(current, ended_at=None, resumable=False)
            number = 1 if current is None else current.number + 1
            return Recommendation(number=number, started_at=now)
        return current

    insufficient = verdict is Verdict.INSUFFICIENT_DATA
    if current is not None and current.ended_at is None:
        return replace(current, ended_at=now, resumable=insufficient)
    if current is not None and current.resumable and not insufficient:
        # Conditions changed while the data was back: it will not resume.
        return replace(current, resumable=False)
    return current


def track(state: AdaptationState, verdict: Verdict, now: datetime) -> AdaptationState:
    """Return the state after a decision with this verdict was made at `now`."""
    recommendation = _next(state.recommendation, verdict, now)
    if recommendation == state.recommendation:
        return state
    return replace(state, recommendation=recommendation)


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
    state: AdaptationState, *, now: datetime, maximum: float
) -> AdaptationState:
    """Return the state after rating the latest recommendation as too cold.

    `maximum` is the highest minimum temperature that may be reached. Raises
    FeedbackError when the rating cannot be accepted.
    """
    status = feedback_view(state, now=now, maximum=maximum).status
    recommendation, effective = state.recommendation, state.effective_minimum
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
    same recommendation and not a new one to rate.
    """
    recommendation = state.recommendation
    if (
        recommendation is not None
        and recommendation.ended_at is not None
        and recommendation.number == state.last_rated
    ):
        return replace(recommendation, resumable=True)
    return recommendation


def reset(state: AdaptationState, *, now: datetime) -> AdaptationState:
    """Return the state with the learned adjustment and the ratings removed.

    The recommendation that was rated last stays rated: a reset is no reason
    to count the same recommendation again.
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
        recommendation=_continuing(state),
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
