"""Data models of the adaptation."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
import math
from typing import Any

# "Too cold" ratings, each on a different recommendation, that raise the minimum.
RATINGS_NEEDED = 3
# How much one adaptation raises the minimum outdoor temperature, in °C.
STEP = 1.0
# The log keeps this many of the latest changes.
MAX_EVENTS = 50
# A recommendation can still be rated for this long after it has ended, so
# that somebody can air the room first and answer afterwards. One that was only
# interrupted by missing data continues as the same recommendation when it
# returns within this time: a late report, a sensor that drops out or a restart
# does not create a new one to announce and rate.
FEEDBACK_WINDOW = timedelta(hours=1)


class ChangeReason(StrEnum):
    """Why the effective minimum outdoor temperature changed."""

    TOO_COLD_FEEDBACK = "too_cold_feedback"
    RESET = "reset"
    BASELINE_CHANGED = "baseline_changed"


class FeedbackStatus(StrEnum):
    """Whether a "too cold" rating can be given now, and on what."""

    # Ventilation is recommended now and can be rated.
    ACTIVE = "active"
    # The latest recommendation has ended and can still be rated.
    PREVIOUS = "previous"
    ALREADY_RATED = "already_rated"
    # The latest recommendation ended too long ago.
    EXPIRED = "expired"
    # Ventilation has never been recommended.
    NO_RECOMMENDATION = "no_recommendation"
    # The minimum cannot be raised further.
    LIMIT_REACHED = "limit_reached"


@dataclass(frozen=True, slots=True, kw_only=True)
class FeedbackView:
    """What can be said about feedback at one moment."""

    status: FeedbackStatus
    # The latest recommendation, current or ended.
    recommended_at: datetime | None = None
    ended_at: datetime | None = None
    # The last moment the ended recommendation can be rated.
    rate_until: datetime | None = None


class FeedbackError(Exception):
    """A "too cold" rating was not accepted."""

    def __init__(self, problem: FeedbackStatus) -> None:
        """Initialize the error."""
        super().__init__(problem.value)
        self.problem = problem


class SupersededError(Exception):
    """A rating was about a recommendation that is no longer the latest."""


def _time(value: Any) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("time has no UTC offset")
    return parsed.astimezone(UTC)


def _number(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("not a number")
    if not math.isfinite(value):
        raise ValueError("not a finite number")
    return float(value)


def _whole(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("not a whole number")
    return value


def _ratings(value: Any) -> int:
    if not 0 <= _whole(value) < RATINGS_NEEDED:
        raise ValueError("ratings is out of range")
    return _whole(value)


def _adjustment(value: Any) -> float:
    if _number(value) < 0:
        raise ValueError("adjustment is negative")
    return _number(value)


def _optional[T](read: Callable[[Any], T], value: Any) -> T | None:
    return None if value is None else read(value)


@dataclass(frozen=True, slots=True, kw_only=True)
class AdaptationEvent:
    """One change of the effective minimum outdoor temperature, in °C."""

    at: datetime
    previous: float
    new: float
    reason: ChangeReason

    def as_dict(self) -> dict[str, Any]:
        """Return the event in a form that can be stored as JSON."""
        return {
            "at": self.at.isoformat(),
            "previous": self.previous,
            "new": self.new,
            "reason": self.reason.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AdaptationEvent:
        """Read a stored event. Raises KeyError, TypeError or ValueError."""
        return cls(
            at=_time(data["at"]),
            previous=_number(data["previous"]),
            new=_number(data["new"]),
            reason=ChangeReason(data["reason"]),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Recommendation:
    """One span of time in which ventilation is, or was, recommended."""

    # Counts up with every new recommendation of a location.
    number: int
    started_at: datetime
    # None while ventilation is recommended.
    ended_at: datetime | None = None
    # Whether it ended only because a reading is missing.
    resumable: bool = False
    # Whether humidity is what called for ventilation, and not indoor PM2.5.
    for_humidity: bool = False
    # Whether the indoor air has recovered since it began. The next bad air is
    # then another recommendation, also when this one ended for another reason.
    recovered: bool = False

    def as_dict(self) -> dict[str, Any]:
        """Return the recommendation in a form that can be stored as JSON."""
        return {
            "number": self.number,
            "started_at": self.started_at.isoformat(),
            "ended_at": None if self.ended_at is None else self.ended_at.isoformat(),
            "resumable": self.resumable,
            "recovered": self.recovered,
            "for_humidity": self.for_humidity,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Recommendation:
        """Read a stored recommendation. Raises KeyError, TypeError or ValueError."""
        if not isinstance(data["resumable"], bool):
            raise TypeError("resumable is not a truth value")
        # Neither is in what versions up to 0.3.0 wrote.
        recovered = data.get("recovered", False)
        for_humidity = data.get("for_humidity", False)
        if not isinstance(recovered, bool) or not isinstance(for_humidity, bool):
            raise TypeError("recovered or for_humidity is not a truth value")
        return cls(
            number=_whole(data["number"]),
            started_at=_time(data["started_at"]),
            ended_at=_optional(_time, data["ended_at"]),
            resumable=data["resumable"],
            recovered=recovered,
            for_humidity=for_humidity,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class AdaptationState:
    """Everything the adaptation remembers for one location."""

    # The configured minimum the adjustment was learned on top of. None until
    # the state has been used with a configuration.
    baseline: float | None = None
    # What feedback has added to the configured minimum, in °C.
    adjustment: float = 0.0
    # "Too cold" ratings since the last change of the adjustment.
    ratings: int = 0
    # The recommendation that was rated last, so that it is not rated twice.
    last_rated: int | None = None
    # The latest ventilation recommendation, current or ended.
    recommendation: Recommendation | None = None
    # The latest changes of the effective minimum, oldest first.
    events: tuple[AdaptationEvent, ...] = ()

    @property
    def effective_minimum(self) -> float | None:
        """Return the minimum outdoor temperature in use, in °C."""
        return None if self.baseline is None else self.baseline + self.adjustment

    def as_dict(self) -> dict[str, Any]:
        """Return the state in a form that can be stored as JSON."""
        return {
            "baseline": self.baseline,
            "adjustment": self.adjustment,
            "ratings": self.ratings,
            "last_rated": self.last_rated,
            "recommendation": (
                None if self.recommendation is None else self.recommendation.as_dict()
            ),
            "events": [event.as_dict() for event in self.events],
        }

    @classmethod
    def from_dict(cls, data: Any) -> AdaptationState:
        """Read a stored state. Raises ValueError when it cannot be trusted."""
        try:
            return cls(
                baseline=_optional(_number, data["baseline"]),
                adjustment=_adjustment(data["adjustment"]),
                ratings=_ratings(data["ratings"]),
                last_rated=_optional(_whole, data["last_rated"]),
                recommendation=_optional(
                    Recommendation.from_dict, data["recommendation"]
                ),
                events=tuple(
                    AdaptationEvent.from_dict(event)
                    for event in data["events"][-MAX_EVENTS:]
                ),
            )
        except (KeyError, TypeError, ValueError) as err:
            raise ValueError(f"Invalid adaptation state: {err!r}") from err

    @classmethod
    def salvage(cls, data: Any) -> AdaptationState:
        """Read what can be trusted of a stored state that `from_dict` refuses.

        Each part is read on its own and a part that is damaged is left out.
        What was learned is only kept together with the configured minimum it
        was learned on. A recommendation whose rating can no longer be told is
        taken as rated, so that it cannot count twice.
        """
        if not isinstance(data, dict):
            return cls()

        def part[T](key: str, read: Callable[[Any], T], default: T) -> T:
            try:
                return read(data[key])
            except KeyError, TypeError, ValueError:
                return default

        baseline = part("baseline", lambda value: _optional(_number, value), None)
        recommendation = part(
            "recommendation",
            lambda value: _optional(Recommendation.from_dict, value),
            None,
        )
        events: list[AdaptationEvent] = []
        stored_events = data.get("events")
        for event in stored_events if isinstance(stored_events, list) else []:
            try:
                events.append(AdaptationEvent.from_dict(event))
            except KeyError, TypeError, ValueError:
                continue
        return cls(
            baseline=baseline,
            adjustment=0.0
            if baseline is None
            else part("adjustment", _adjustment, 0.0),
            ratings=part("ratings", _ratings, 0),
            last_rated=part(
                "last_rated",
                lambda value: _optional(_whole, value),
                None if recommendation is None else recommendation.number,
            ),
            recommendation=recommendation,
            events=tuple(events[-MAX_EVENTS:]),
        )
