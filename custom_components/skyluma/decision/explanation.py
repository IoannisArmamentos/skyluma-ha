"""Puts a decision into words.

The wording lives in a catalogue of phrases, one per language, so that a
translation is another catalogue (`languages/`) and no second set of rules.
Temperatures are shown in the unit asked for; the decision itself is always in °C.
"""

from collections.abc import Mapping

from ..context import Measurement, Reason, Source, Status
from ..languages import LANGUAGES, capitalized
from .models import (
    HOTTER_BY,
    HUMIDITY_RELEASE,
    MOISTURE_MARGIN,
    MOISTURE_MARGIN_CONTINUING,
    VERY_HOT,
    Decision,
    ReasonCode,
    Verdict,
)

CELSIUS = "°C"
FAHRENHEIT = "°F"

ENGLISH: Mapping[str, str] = {
    "decimal_point": ".",
    "first_letters": "",
    "ventilate": "Ventilate briefly: {indoor}, {outdoor} and {temperature}.",
    "do_not_ventilate": "Avoid ventilating because of {causes}: {facts}.",
    "no_action_needed": "No need to ventilate: {indoor}.",
    "no_recommendation": (
        "No recommendation: {indoor}, but outdoor PM2.5 is forecast at "
        "{value} μg/m³, between the limit for clean air ({clean}) and the "
        "limit for polluted air ({polluted})."
    ),
    "ventilate_humidity": (
        "Ventilate briefly: {humidity}, {moisture}, {outdoor} and {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Avoid ventilating because of humid outdoor air: {humidity} and {moisture}."
    ),
    "outdoor_air_not_drier": (
        "No recommendation: {humidity}, but ventilating would hardly lower it, "
        "because {moisture}."
    ),
    "too_hot_for_pm25": (
        "No recommendation: {indoor}, but ventilating would let heat in, because "
        "{heat}.{moderate} Reduce the source if you can, and use an extractor hood "
        "or an air cleaner if you have one."
    ),
    "too_hot_for_humidity": (
        "Avoid ventilating because of the heat outside: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, hotter than the room at {room} {unit}",
    "hotter_than_last": (
        "{outside}, and the room was at {room} {unit} at its last report"
    ),
    "hot_room_unknown": (
        "{outside} (at or above {limit}) and the present temperature of the room "
        "is not known"
    ),
    "outside_estimate": "the outdoor temperature is estimated at {value} {unit}",
    "outside_forecast": "the outdoor temperature is forecast at {value} {unit}",
    "and_moderate": (
        " Outdoor PM2.5 is forecast at {value} μg/m³, above the limit for clean "
        "air ({clean})."
    ),
    "insufficient_data": "Not enough data for a recommendation: {problems}.",
    "and": " and ",
    "next_problem": "; ",
    "indoor_pm25": "indoor PM2.5 is {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "outdoor PM2.5 is forecast at {value} μg/m³ ({comparison} {limit})"
    ),
    # SkyLuma's current weather is the provider's estimate for the location,
    # not a reading of a nearby station.
    "outdoor_temperature_estimate": (
        "the outdoor temperature is estimated at {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "the outdoor temperature is forecast at {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "indoor humidity is {value}% ({comparison} {limit})",
    # Below the limit advice begins at, but not yet at the one it ends at.
    "indoor_humidity_continuing": (
        "indoor humidity is {value}% (advice began at {limit} and ends below {end})"
    ),
    "drier": "outdoor air holds {value} g/m³ less moisture ({comparison} {limit})",
    "more_humid": (
        "outdoor air holds {value} g/m³ more moisture ({comparison} {limit})"
    ),
    "hardly_drier": (
        "outdoor air holds only {value} g/m³ less moisture ({comparison} {limit})"
    ),
    "similar_moisture": "outdoor air holds about as much moisture",
    "not_drier": "outdoor air holds no less moisture",
    "limit_raised": "{limit}, raised from {configured} by your feedback",
    "at_or_above": "at or above",
    "at_or_below": "at or below",
    "below": "below",
    "at_least": "at least",
    "cause_outdoor_pm25_high": "outdoor air pollution",
    "cause_outdoor_temperature_too_low": "the low outdoor temperature",
    "name_indoor_pm25": "indoor PM2.5",
    "name_indoor_temperature": "the indoor temperature",
    "name_indoor_humidity": "indoor humidity",
    "name_outdoor_humidity": "outdoor humidity",
    "name_outdoor_pm25": "outdoor PM2.5",
    "name_outdoor_temperature": "the outdoor temperature",
    "unusable": "{name} is {status}",
    "unusable_because": "{name} is {status} ({why})",
    "status_missing": "missing",
    "status_stale": "stale",
    "status_invalid": "invalid",
    "why_not_configured": (
        "no sensor is selected; choose one under Configure on the integration's page"
    ),
    "why_entity_not_found": "the selected sensor does not exist",
    "why_entity_removed": (
        "the selected sensor was removed; select another under Configure"
    ),
    "why_entity_disabled": (
        "the selected sensor is disabled; enable it or select another under Configure"
    ),
    "why_entity_replaced": (
        "the selected sensor was replaced by another entity; "
        "confirm or change it under Configure"
    ),
    "why_unavailable": "the sensor is unavailable",
    "why_unknown": "the sensor has no value yet",
    "why_no_data": "SkyLuma has not delivered it",
    "why_value_not_reported": "SkyLuma reports no value",
    "why_period_not_covered": "the forecast does not cover the present",
    "why_not_numeric": "the value is not a number",
    "why_unsupported_unit": "the unit is not supported",
    "why_out_of_range": "the value is implausible",
    "why_future_timestamp": "its time lies in the future",
    "why_too_old": "the last value is too old",
    "moisture_less": (
        " Outdoor air holds less moisture than indoor air "
        "({outdoor} against {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Outdoor air holds no less moisture than indoor air "
        "({outdoor} against {indoor} g/m³)."
    ),
    "pm25_not_measured": " Indoor PM2.5 is not measured.",
    "humidity_not_checked": " Indoor humidity was not checked: {problems}.",
    "room_not_checked": (
        " Whether the room is much cooler than the heat outside could not be "
        "checked: {problem}."
    ),
    "drier_but_cold": (
        " Indoor humidity is high and outdoor air holds less moisture, but it is "
        "colder outside than your minimum."
    ),
    # The line under the advice on a dashboard and in a notification. The
    # reason comes first: what does not fit on a narrow screen is cut off.
    "brief_ventilate": "High indoor PM2.5 · {indoor} μg/m³",
    "brief_no_action_needed": "Low indoor PM2.5 · {indoor} μg/m³",
    "brief_no_recommendation": "Outdoor PM2.5 · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "High outdoor PM2.5 · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Too cold outside · {temperature}",
    "brief_room_unchecked": "Indoors: PM2.5 {indoor} μg/m³ · Temp. unknown",
    "brief_too_hot_for_pm25": "Indoor PM2.5 {indoor} μg/m³ · Hot outside",
    "brief_outdoor_temperature_too_high": "Too hot outside · {temperature}",
    "brief_ventilate_humidity": "High indoor humidity · {humidity}%",
    "brief_continuing": "Indoor humidity still raised · {humidity}%",
    "brief_outdoor_air_more_humid": "More humid outside than inside",
    "brief_outdoor_air_not_drier": "High indoor humidity · Not clearly drier",
    "brief_humidity_acceptable": "Indoor humidity not high · {humidity}%",
    "brief_humidity_not_checked": "Low indoor PM2.5 · Humidity not checked",
    "brief_both": "High outdoor PM2.5 · Too cold",
    "brief_more": "{problem} · {count} more",
    "brief_missing": "No {name} data",
    "brief_stale": "Old {name} data",
    "brief_invalid": "Invalid {name} data",
    "brief_not_configured": "No {name} sensor",
    "brief_entity_not_found": "{name} sensor not found",
    "brief_entity_removed": "{name} sensor removed",
    "brief_entity_disabled": "{name} sensor disabled",
    "brief_entity_replaced": "{name} sensor replaced",
    "brief_name_outdoor_temperature": "outdoor temperature",
    "brief_name_indoor_temperature": "indoor temperature",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {
    "en": ENGLISH,
    **{code: words.decision for code, words in LANGUAGES.items() if words.decision},
}

# The same for a location that asks Open-Meteo itself, without a SkyLuma server.
DIRECT_PHRASES: Mapping[str, Mapping[str, str]] = {
    "en": {
        **ENGLISH,
        "why_no_data": "Open-Meteo has not delivered it",
        "why_value_not_reported": "Open-Meteo reports no value",
    },
    **{
        code: {**words.decision, **words.direct}
        for code, words in LANGUAGES.items()
        if words.decision
    },
}


def _number(value: float) -> str:
    return f"{round(value, 1):g}"


def _number_beside(value: float, limit: float) -> str:
    """Return the value with the digits it takes to tell it from the limit."""
    said = _number(value)
    return said if value == limit or float(said) != limit else f"{round(value, 2):g}"


def _degrees(celsius: float, unit: str, *, digits: int = 1) -> str:
    value = celsius * 9 / 5 + 32 if unit == FAHRENHEIT else celsius
    return f"{round(value, digits):g}"


def _status(measurement: Measurement) -> Status:
    """Return the status, counting a fresh measurement without a value as missing."""
    return Status.MISSING if measurement.is_fresh else measurement.status


class _Explainer:
    def __init__(
        self, decision: Decision, phrases: Mapping[str, str], unit: str
    ) -> None:
        self._decision = decision
        self._phrases = phrases
        self._unit = unit

    def _say(self, key: str, **values: str) -> str:
        return self._phrases.get(key, ENGLISH[key]).format(**values)

    def _written(self, number: str) -> str:
        return number.replace(".", self._say("decimal_point"))

    def _capitalized(self, text: str) -> str:
        return capitalized(text, self._say("first_letters"))

    def _number(self, value: float) -> str:
        return self._written(_number(value))

    def _beside(self, value: float, limit: float) -> str:
        return self._written(_number_beside(value, limit))

    def _degrees(self, celsius: float, *, digits: int = 1) -> str:
        return self._written(_degrees(celsius, self._unit, digits=digits))

    def _value(self, measurement: Measurement) -> float:
        # The engine names a value in a verdict other than "insufficient data"
        # only when there is one.
        return measurement.value if measurement.value is not None else float("nan")

    def _indoor(self, comparison: str) -> str:
        decision = self._decision
        return self._say(
            "indoor_pm25",
            value=self._number(self._value(decision.indoor_pm25)),
            comparison=self._say(comparison),
            limit=self._number(decision.thresholds.indoor_pm25),
        )

    def _outdoor(self, comparison: str, limit: float) -> str:
        return self._say(
            "outdoor_pm25",
            value=self._number(self._value(self._decision.outdoor_pm25)),
            comparison=self._say(comparison),
            limit=self._number(limit),
        )

    def _humidity(self) -> str:
        value = self._value(self._decision.indoor_humidity)
        limit = self._decision.thresholds.indoor_humidity or 0.0
        if self._decision.airs_humidity and value < limit:
            return self._say(
                "indoor_humidity_continuing",
                value=self._number(value),
                limit=self._number(limit),
                end=self._number(limit - HUMIDITY_RELEASE),
            )
        return self._say(
            "indoor_humidity",
            value=self._beside(value, limit),
            comparison=self._say("at_or_above" if value >= limit else "below"),
            limit=self._number(limit),
        )

    def _moisture_difference(self) -> str:
        drier_by = self._decision.moisture_difference or 0.0
        if self._decision.airs_humidity:
            enough = drier_by >= MOISTURE_MARGIN
            key, comparison = "drier", "at_least"
            limit = MOISTURE_MARGIN if enough else MOISTURE_MARGIN_CONTINUING
        elif drier_by <= -MOISTURE_MARGIN:
            key, comparison, limit = "more_humid", "at_least", MOISTURE_MARGIN
        elif drier_by > 0 and _number(drier_by) == "0":
            return self._say("similar_moisture")
        elif drier_by > 0:
            key, comparison, limit = "hardly_drier", "below", MOISTURE_MARGIN
        else:
            return self._say("not_drier")
        return self._say(
            key,
            value=self._beside(abs(drier_by), limit),
            comparison=self._say(comparison),
            limit=self._number(limit),
        )

    def _temperature(self, comparison: str) -> str:
        decision, thresholds = self._decision, self._decision.thresholds
        limit = self._degrees(thresholds.effective_outdoor_temperature_min)
        if thresholds.outdoor_temperature_adjustment:
            limit = self._say(
                "limit_raised",
                limit=limit,
                configured=self._degrees(thresholds.outdoor_temperature_min),
            )
        forecast = decision.outdoor_temperature.source is Source.WEATHER_FORECAST
        return self._say(
            "outdoor_temperature_" + ("forecast" if forecast else "estimate"),
            value=self._degrees(self._value(decision.outdoor_temperature)),
            unit=self._unit,
            comparison=self._say(comparison),
            limit=limit,
        )

    def _heat(self) -> str:
        """Say how hot it is outside, and what is known of the room."""
        decision = self._decision
        forecast = decision.outdoor_temperature.source is Source.WEATHER_FORECAST
        value = self._value(decision.outdoor_temperature)
        room, last = decision.indoor_temperature, decision.last_indoor_temperature
        present = decision.room_is_present
        known = room if room.is_fresh else last
        inside = None if known is None else known.value
        outside_said = self._degrees(value)
        inside_said = "" if inside is None else self._degrees(inside)
        if inside is not None and inside_said == outside_said:
            outside_said = self._degrees(value, digits=2)
            inside_said = self._degrees(inside, digits=2)
        outside = self._say(
            "outside_" + ("forecast" if forecast else "estimate"),
            value=outside_said,
            unit=self._unit,
        )
        difference = decision.last_difference
        if not present and (difference is None or difference < HOTTER_BY):
            return self._say(
                "hot_room_unknown",
                outside=outside,
                limit=self._degrees(VERY_HOT),
            )
        return self._say(
            "hotter_than_room" if present else "hotter_than_last",
            outside=outside,
            room=inside_said,
            unit=self._unit,
        )

    def _unusable(self, name: str, measurement: Measurement) -> str:
        values = {
            "name": self._say(f"name_{name}"),
            "status": self._say(f"status_{_status(measurement)}"),
        }
        if measurement.reason is None:
            return self._say("unusable", **values)
        why = self._say(f"why_{measurement.reason}")
        return self._say("unusable_because", why=why, **values)

    def _moisture(self) -> str:
        indoor = self._decision.indoor_absolute_humidity
        outdoor = self._decision.outdoor_absolute_humidity
        if indoor is None or outdoor is None:
            return ""
        return self._say(
            "moisture_less" if outdoor < indoor else "moisture_no_less",
            outdoor=self._number(outdoor),
            indoor=self._number(indoor),
        )

    def _unusable_inputs(self) -> dict[str, Measurement]:
        """Return the inputs the decision names as unusable, in its order."""
        decision = self._decision
        inputs = {
            "indoor_pm25": decision.indoor_pm25,
            "indoor_temperature": decision.indoor_temperature,
            "indoor_humidity": decision.indoor_humidity,
            "outdoor_humidity": decision.outdoor_humidity,
            "outdoor_pm25": decision.outdoor_pm25,
            "outdoor_temperature": decision.outdoor_temperature,
        }
        return {
            name: measurement
            for name, measurement in inputs.items()
            if f"{name}_{_status(measurement)}" in decision.reasons
        }

    def _problems(self) -> str:
        return self._say("next_problem").join(
            self._unusable(name, measurement)
            for name, measurement in self._unusable_inputs().items()
        )

    def _brief_problem(self) -> str:
        problems = self._unusable_inputs()
        name, measurement = next(iter(problems.items()))
        # What the user can put right is named; the rest is in the explanation.
        key = f"brief_{measurement.reason}"
        if key not in ENGLISH:
            key = f"brief_{_status(measurement)}"
        named = f"brief_name_{name}"
        said = self._say(
            key, name=self._say(named if named in ENGLISH else f"name_{name}")
        )
        said = self._capitalized(said)
        if len(problems) == 1:
            return said
        return self._say("brief_more", problem=said, count=str(len(problems) - 1))

    def _brief_key(self) -> str:
        decision, reasons = self._decision, self._decision.reasons
        key = str(decision.verdict)
        if ReasonCode.OUTDOOR_AIR_NOT_DRIER in reasons:
            key = "outdoor_air_not_drier"
        elif decision.airs_humidity:
            limit = decision.thresholds.indoor_humidity or 0.0
            begun = self._value(decision.indoor_humidity) < limit
            key = "continuing" if begun else "ventilate_humidity"
        elif decision.room_unchecked:
            key = "room_unchecked"
        elif decision.verdict is Verdict.NO_RECOMMENDATION and decision.too_hot_outside:
            key = "too_hot_for_pm25"
        elif decision.verdict is Verdict.DO_NOT_VENTILATE:
            two_blockers = ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW in reasons[1:]
            key = "both" if two_blockers else str(decision.reason)
        elif decision.reason is ReasonCode.INDOOR_HUMIDITY_ACCEPTABLE:
            key = "humidity_acceptable"
        elif self._unusable_inputs():
            key = "humidity_not_checked"
        return key

    def brief(self) -> str:
        decision = self._decision
        if decision.verdict is Verdict.INSUFFICIENT_DATA:
            return self._brief_problem()
        degrees = self._degrees(self._value(decision.outdoor_temperature))
        return self._say(
            f"brief_{self._brief_key()}",
            indoor=self._number(self._value(decision.indoor_pm25)),
            outdoor=self._number(self._value(decision.outdoor_pm25)),
            humidity=self._number(self._value(decision.indoor_humidity)),
            temperature=f"{degrees} {self._unit}",
        )

    def text(self) -> str:
        decision = self._decision
        if decision.verdict is Verdict.INSUFFICIENT_DATA:
            return self._say("insufficient_data", problems=self._problems())
        said = self._advice()
        if decision.verdict is Verdict.NO_ACTION_NEEDED and self._unusable_inputs():
            said += self._say("humidity_not_checked", problems=self._problems())
        if decision.indoor_pm25.reason is Reason.NOT_CONFIGURED:
            said += self._say("pm25_not_measured")
        return said

    def _advice(self) -> str:
        match self._decision.verdict:
            case Verdict.DO_NOT_VENTILATE:
                return self._advice_against()
            case Verdict.VENTILATE:
                return self._advice_for()
            case Verdict.NO_RECOMMENDATION:
                return self._no_advice()
            case _:
                return self._say("no_action_needed", indoor=self._indoor_fine())

    def _indoor_fine(self) -> str:
        said = {
            ReasonCode.INDOOR_PM25_ACCEPTABLE: lambda: self._indoor("below"),
            ReasonCode.INDOOR_HUMIDITY_ACCEPTABLE: self._humidity,
        }
        return self._say("and").join(
            said[code]() for code in self._decision.reasons if code in said
        )

    def _advice_against(self) -> str:
        decision, thresholds = self._decision, self._decision.thresholds
        if decision.reason is ReasonCode.OUTDOOR_AIR_MORE_HUMID:
            return self._say(
                "outdoor_air_more_humid",
                humidity=self._humidity(),
                moisture=self._moisture_difference(),
            )
        if decision.too_hot_outside:
            humidity = self._humidity()
            return self._say(
                "too_hot_for_humidity",
                heat=self._heat(),
                humidity=self._capitalized(humidity),
            )
        facts = {
            ReasonCode.OUTDOOR_PM25_HIGH: lambda: self._outdoor(
                "at_or_above", thresholds.outdoor_pm25_polluted
            ),
            ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW: lambda: self._temperature("below"),
        }
        joiner = self._say("and")
        said = self._say(
            "do_not_ventilate",
            causes=joiner.join(self._say(f"cause_{code}") for code in decision.reasons),
            facts=joiner.join(facts[code]() for code in decision.reasons),
        )
        if (
            decision.reasons == (ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW,)
            and thresholds.indoor_humidity is not None
            and decision.indoor_humidity.is_fresh
            and self._value(decision.indoor_humidity) >= thresholds.indoor_humidity
            and (decision.moisture_difference or 0.0) >= MOISTURE_MARGIN
        ):
            said += self._say("drier_but_cold")
        return said

    def _advice_for(self) -> str:
        outdoor = self._outdoor(
            "at_or_below", self._decision.thresholds.outdoor_pm25_clean
        )
        temperature = self._temperature("at_least")
        if self._decision.airs_humidity:
            return self._say(
                "ventilate_humidity",
                humidity=self._humidity(),
                moisture=self._moisture_difference(),
                outdoor=outdoor,
                temperature=temperature,
            )
        return (
            self._say(
                "ventilate",
                indoor=self._indoor("at_or_above"),
                outdoor=outdoor,
                temperature=temperature,
            )
            + self._moisture()
            + self._room_unchecked()
        )

    def _room_unchecked(self) -> str:
        decision = self._decision
        if not decision.room_unchecked:
            return ""
        return self._say(
            "room_not_checked",
            problem=self._unusable("indoor_temperature", decision.indoor_temperature),
        )

    def _no_advice(self) -> str:
        decision, thresholds = self._decision, self._decision.thresholds
        if ReasonCode.OUTDOOR_AIR_NOT_DRIER in decision.reasons:
            return self._say(
                "outdoor_air_not_drier",
                humidity=self._humidity(),
                moisture=self._moisture_difference(),
            )
        if decision.too_hot_outside:
            moderate = ReasonCode.OUTDOOR_PM25_MODERATE in decision.reasons
            return self._say(
                "too_hot_for_pm25",
                indoor=self._indoor("at_or_above"),
                heat=self._heat(),
                moderate=self._say(
                    "and_moderate",
                    value=self._number(self._value(decision.outdoor_pm25)),
                    clean=self._number(thresholds.outdoor_pm25_clean),
                )
                if moderate
                else "",
            )
        return self._say(
            "no_recommendation",
            indoor=(
                self._humidity()
                if decision.reason is ReasonCode.INDOOR_HUMIDITY_HIGH
                else self._indoor("at_or_above")
            ),
            value=self._number(self._value(decision.outdoor_pm25)),
            clean=self._number(thresholds.outdoor_pm25_clean),
            polluted=self._number(thresholds.outdoor_pm25_polluted),
        )


def explain(
    decision: Decision,
    *,
    phrases: Mapping[str, str] = ENGLISH,
    temperature_unit: str = CELSIUS,
) -> str:
    """Return the decision as a sentence.

    `temperature_unit` is "°C" or "°F". A phrase missing from `phrases` is
    taken from the English catalogue.
    """
    return _Explainer(decision, phrases, temperature_unit).text()


def summarize_decision(
    decision: Decision,
    *,
    phrases: Mapping[str, str] = ENGLISH,
    temperature_unit: str = CELSIUS,
) -> str:
    """Return the deciding factor in a few words, for one line under the advice."""
    return _Explainer(decision, phrases, temperature_unit).brief()
