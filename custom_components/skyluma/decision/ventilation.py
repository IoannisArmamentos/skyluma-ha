"""The ventilation rules.

In order:

1. Outdoor PM2.5, outdoor temperature and indoor PM2.5 must be fresh. If one is
   not, the data is insufficient, whatever the others say. Where no indoor PM2.5
   sensor is selected but a limit for indoor humidity is set, what the humidity
   is judged by must be fresh instead.
2. Outdoor PM2.5 at or above the polluted limit, or an outdoor temperature
   below the minimum, advises against ventilating.
3. Indoor PM2.5 at or above its limit: outdoor PM2.5 at or below the clean limit
   recommends short ventilation, between the two limits there is no
   recommendation.
4. Indoor humidity at or above its limit, where one is set: ventilating is advised
   against when outdoor air holds clearly more water, and recommended when it
   holds clearly less and is clean. In between there is no recommendation. A
   recommendation of this rule goes on until lower limits are reached.
5. What remains needs no action.
"""

from collections.abc import Mapping
from dataclasses import replace
import math

from ..context import ContextSnapshot, Measurement, Reason, Status
from .explanation import explain
from .models import (
    HUMIDITY_RELEASE,
    MOISTURE_MARGIN,
    MOISTURE_MARGIN_CONTINUING,
    Decision,
    ReasonCode,
    VentilationThresholds,
    Verdict,
)

DEFAULT_THRESHOLDS = VentilationThresholds()


def absolute_humidity(temperature: float, relative_humidity: float) -> float:
    """Return the water vapour in air in g/m³, from °C and % relative humidity.

    The saturation pressure in hPa over water is equation 4.B.1 of the WMO Guide
    to Instruments and Methods of Observation (WMO-No. 8). The rest is the ideal
    gas law: 216.7 g·K/(hPa·m³) is 100 / 0.4615, the gas constant of water vapour
    in J/(g·K). Air pressure, and so altitude, plays no part.
    """
    saturation_pressure = 6.112 * math.exp(17.62 * temperature / (243.12 + temperature))
    vapour_pressure = saturation_pressure * relative_humidity / 100
    return 216.7 * vapour_pressure / (273.15 + temperature)


def _status(measurement: Measurement) -> Status:
    """Return the status, counting a fresh measurement without a value as missing."""
    return Status.MISSING if measurement.is_fresh else measurement.status


def _usable(measurement: Measurement) -> float | None:
    """Return the value of a measurement that may be used for a decision."""
    return measurement.value if measurement.is_fresh else None


def _problems(inputs: Mapping[str, Measurement]) -> list[ReasonCode]:
    """Name the inputs that cannot be used."""
    return [
        ReasonCode(f"{name}_{_status(measurement)}")
        for name, measurement in inputs.items()
        if _usable(measurement) is None
    ]


def _absolute_humidity(temperature: Measurement, humidity: Measurement) -> float | None:
    degrees, percent = _usable(temperature), _usable(humidity)
    if degrees is None or percent is None:
        return None
    return round(absolute_humidity(degrees, percent), 2)


type _Judgement = tuple[Verdict, list[ReasonCode]]


def evaluate_ventilation(
    snapshot: ContextSnapshot,
    thresholds: VentilationThresholds = DEFAULT_THRESHOLDS,
    *,
    continuing: bool = False,
) -> Decision:
    """Decide whether to ventilate now, and say why.

    `continuing` says that the decision before this one recommended ventilating
    because of humidity.
    """
    indoor, outdoor = snapshot.indoor, snapshot.outdoor
    outdoor_inputs = {
        "outdoor_pm25": outdoor.pm25,
        "outdoor_temperature": outdoor.temperature,
    }
    humidity_inputs = (
        {}
        if thresholds.indoor_humidity is None
        else {
            "indoor_temperature": indoor.temperature,
            "indoor_humidity": indoor.humidity,
            "outdoor_humidity": outdoor.humidity,
        }
    )
    if humidity_inputs and indoor.pm25.reason is Reason.NOT_CONFIGURED:
        needed = humidity_inputs | outdoor_inputs
    else:
        needed = {"indoor_pm25": indoor.pm25} | outdoor_inputs

    decision = Decision(
        verdict=Verdict.INSUFFICIENT_DATA,
        reasons=tuple(_problems(needed)),
        decided_at=snapshot.created_at,
        thresholds=thresholds,
        indoor_pm25=indoor.pm25,
        outdoor_pm25=outdoor.pm25,
        outdoor_temperature=outdoor.temperature,
        indoor_temperature=indoor.temperature,
        indoor_humidity=indoor.humidity,
        outdoor_humidity=outdoor.humidity,
        indoor_absolute_humidity=_absolute_humidity(
            indoor.temperature, indoor.humidity
        ),
        outdoor_absolute_humidity=_absolute_humidity(
            outdoor.temperature, outdoor.humidity
        ),
        valid_until=min(
            (
                measurement.valid_until
                for measurement in (needed | humidity_inputs).values()
                if measurement.valid_until is not None
            ),
            default=None,
        ),
    )
    if not decision.reasons:
        verdict, reasons = (
            _judge_outdoors(decision)
            or _judge_pm25(decision)
            or _judge_humidity(decision, continuing=continuing)
            # Nothing calls for ventilation. What kept the humidity from being
            # checked is named.
            or (Verdict.NO_ACTION_NEEDED, _problems(humidity_inputs))
        )
        if verdict is Verdict.NO_ACTION_NEEDED and indoor.pm25.is_fresh:
            reasons.insert(0, ReasonCode.INDOOR_PM25_ACCEPTABLE)
        decision = replace(decision, verdict=verdict, reasons=tuple(reasons))
    return replace(decision, explanation=explain(decision))


def _judge_outdoors(decision: Decision) -> _Judgement | None:
    """Advise against ventilating while it is polluted or too cold outside."""
    pm25, degrees = (
        _usable(decision.outdoor_pm25),
        _usable(decision.outdoor_temperature),
    )
    thresholds = decision.thresholds
    blockers: list[ReasonCode] = []
    if pm25 is not None and pm25 >= thresholds.outdoor_pm25_polluted:
        blockers.append(ReasonCode.OUTDOOR_PM25_HIGH)
    if degrees is not None and degrees < thresholds.effective_outdoor_temperature_min:
        blockers.append(ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW)
    return (Verdict.DO_NOT_VENTILATE, blockers) if blockers else None


def _outdoor_air_is_clean(decision: Decision) -> bool:
    pm25 = _usable(decision.outdoor_pm25)
    return pm25 is not None and pm25 <= decision.thresholds.outdoor_pm25_clean


def _judge_pm25(decision: Decision) -> _Judgement | None:
    """Judge ventilating against indoor PM2.5, when there is reason to."""
    pm25 = _usable(decision.indoor_pm25)
    if pm25 is None or pm25 < decision.thresholds.indoor_pm25:
        return None
    if _outdoor_air_is_clean(decision):
        return Verdict.VENTILATE, [
            ReasonCode.INDOOR_PM25_ELEVATED,
            ReasonCode.OUTDOOR_PM25_LOW,
            ReasonCode.OUTDOOR_TEMPERATURE_ACCEPTABLE,
        ]
    return Verdict.NO_RECOMMENDATION, [
        ReasonCode.INDOOR_PM25_ELEVATED,
        ReasonCode.OUTDOOR_PM25_MODERATE,
    ]


def _judge_humidity(decision: Decision, *, continuing: bool) -> _Judgement | None:
    """Judge ventilating against humidity, when it is to be and can be judged."""
    limit = decision.thresholds.indoor_humidity
    humidity, drier_by = _usable(decision.indoor_humidity), decision.moisture_difference
    if limit is None or humidity is None or drier_by is None:
        return None
    clean, high = _outdoor_air_is_clean(decision), humidity >= limit
    begins = high and drier_by >= MOISTURE_MARGIN
    goes_on = (
        continuing
        and humidity >= limit - HUMIDITY_RELEASE
        and drier_by >= MOISTURE_MARGIN_CONTINUING
    )
    if clean and (begins or goes_on):
        return Verdict.VENTILATE, [
            ReasonCode.INDOOR_HUMIDITY_HIGH,
            ReasonCode.OUTDOOR_AIR_DRIER,
            ReasonCode.OUTDOOR_PM25_LOW,
            ReasonCode.OUTDOOR_TEMPERATURE_ACCEPTABLE,
        ]
    if not high:
        return Verdict.NO_ACTION_NEEDED, [ReasonCode.INDOOR_HUMIDITY_ACCEPTABLE]
    if drier_by <= -MOISTURE_MARGIN:
        return Verdict.DO_NOT_VENTILATE, [
            ReasonCode.OUTDOOR_AIR_MORE_HUMID,
            ReasonCode.INDOOR_HUMIDITY_HIGH,
        ]
    return Verdict.NO_RECOMMENDATION, [
        ReasonCode.INDOOR_HUMIDITY_HIGH,
        ReasonCode.OUTDOOR_PM25_MODERATE
        if drier_by >= MOISTURE_MARGIN
        else ReasonCode.OUTDOOR_AIR_NOT_DRIER,
    ]
