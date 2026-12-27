"""The ventilation rules.

In order:

1. All three inputs (indoor PM2.5, outdoor PM2.5 and outdoor temperature) must
   be fresh. If one is not, the data is insufficient, whatever the others say.
2. Outdoor PM2.5 at or above the polluted limit, or an outdoor temperature
   below the minimum, advises against ventilating.
3. Indoor PM2.5 below its limit needs no action.
4. Outdoor PM2.5 at or below the clean limit recommends short ventilation.
5. What remains is outdoor PM2.5 between the two limits: no recommendation.
"""

from dataclasses import replace
import math

from ..context import ContextSnapshot, Measurement, Status
from .explanation import explain
from .models import Decision, ReasonCode, VentilationThresholds, Verdict

DEFAULT_THRESHOLDS = VentilationThresholds()


def absolute_humidity(temperature: float, relative_humidity: float) -> float:
    """Return the water vapour in air in g/m³, from °C and % (Magnus formula)."""
    saturation_pressure = 6.112 * math.exp(17.62 * temperature / (243.12 + temperature))
    vapour_pressure = saturation_pressure * relative_humidity / 100
    return 216.7 * vapour_pressure / (273.15 + temperature)


def _status(measurement: Measurement) -> Status:
    """Return the status, counting a fresh measurement without a value as missing."""
    return Status.MISSING if measurement.is_fresh else measurement.status


def _usable(measurement: Measurement) -> float | None:
    """Return the value of a measurement that may be used for a decision."""
    return measurement.value if measurement.is_fresh else None


def _absolute_humidity(temperature: Measurement, humidity: Measurement) -> float | None:
    degrees, percent = _usable(temperature), _usable(humidity)
    if degrees is None or percent is None:
        return None
    return round(absolute_humidity(degrees, percent), 2)


def evaluate_ventilation(
    snapshot: ContextSnapshot, thresholds: VentilationThresholds = DEFAULT_THRESHOLDS
) -> Decision:
    """Decide whether to ventilate now, and say why."""
    indoor = snapshot.indoor.pm25
    outdoor = snapshot.outdoor.pm25
    temperature = snapshot.outdoor.temperature
    inputs = (
        ("indoor_pm25", indoor),
        ("outdoor_pm25", outdoor),
        ("outdoor_temperature", temperature),
    )
    indoor_pm25, outdoor_pm25, degrees = (_usable(m) for _, m in inputs)
    indoor_humidity = _absolute_humidity(
        snapshot.indoor.temperature, snapshot.indoor.humidity
    )
    outdoor_humidity = _absolute_humidity(temperature, snapshot.outdoor.humidity)

    def decide(verdict: Verdict, reasons: list[ReasonCode]) -> Decision:
        decision = Decision(
            verdict=verdict,
            reasons=tuple(reasons),
            decided_at=snapshot.created_at,
            thresholds=thresholds,
            indoor_pm25=indoor,
            outdoor_pm25=outdoor,
            outdoor_temperature=temperature,
            indoor_absolute_humidity=indoor_humidity,
            outdoor_absolute_humidity=outdoor_humidity,
            valid_until=min(
                (
                    measurement.valid_until
                    for _, measurement in inputs
                    if measurement.valid_until is not None
                ),
                default=None,
            ),
        )
        return replace(decision, explanation=explain(decision))

    if indoor_pm25 is None or outdoor_pm25 is None or degrees is None:
        return decide(
            Verdict.INSUFFICIENT_DATA,
            [
                ReasonCode(f"{key}_{_status(m)}")
                for key, m in inputs
                if _usable(m) is None
            ],
        )

    blockers: list[ReasonCode] = []
    if outdoor_pm25 >= thresholds.outdoor_pm25_polluted:
        blockers.append(ReasonCode.OUTDOOR_PM25_HIGH)
    if degrees < thresholds.effective_outdoor_temperature_min:
        blockers.append(ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW)
    if blockers:
        return decide(Verdict.DO_NOT_VENTILATE, blockers)

    if indoor_pm25 < thresholds.indoor_pm25:
        return decide(Verdict.NO_ACTION_NEEDED, [ReasonCode.INDOOR_PM25_ACCEPTABLE])

    if outdoor_pm25 <= thresholds.outdoor_pm25_clean:
        return decide(
            Verdict.VENTILATE,
            [
                ReasonCode.INDOOR_PM25_ELEVATED,
                ReasonCode.OUTDOOR_PM25_LOW,
                ReasonCode.OUTDOOR_TEMPERATURE_ACCEPTABLE,
            ],
        )

    return decide(
        Verdict.NO_RECOMMENDATION,
        [ReasonCode.INDOOR_PM25_ELEVATED, ReasonCode.OUTDOOR_PM25_MODERATE],
    )
