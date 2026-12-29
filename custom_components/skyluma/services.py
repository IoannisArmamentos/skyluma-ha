"""The action that rates one named recommendation as too cold.

The "Too cold" button rates whichever recommendation is the latest when the press
arrives. A dashboard or a notification can be behind, so they name the
recommendation they are about.
"""

from datetime import datetime
from enum import StrEnum
from typing import Any

from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import (
    ServiceValidationError,
    Unauthorized,
    UnknownUser,
)
from homeassistant.helpers import (
    config_validation as cv,
    entity_registry as er,
    service,
)
import probatio

from .adaptation import FeedbackError, SupersededError
from .const import DOMAIN, TOO_COLD_KEY
from .coordinator import SkyLumaConfigEntry
from .manager import SkyLumaContext


class SkyLumaService(StrEnum):
    """The actions of the integration."""

    RATE_TOO_COLD = "rate_too_cold"


class SkyLumaServiceArgument(StrEnum):
    """The fields of the actions."""

    RECOMMENDED_AT = "recommended_at"


def _moment(value: Any) -> datetime:
    """Return a time that can be compared, whatever its time zone."""
    moment = cv.datetime(value)
    if moment.tzinfo is None:
        raise probatio.Invalid("the time has no UTC offset")
    return moment


_SCHEMA = probatio.Schema(
    {
        # One button. Areas, devices and several entities are refused: a rating
        # is about one location.
        probatio.Required(ATTR_ENTITY_ID): probatio.All(
            cv.entity_ids, probatio.Length(min=1, max=1)
        ),
        probatio.Required(SkyLumaServiceArgument.RECOMMENDED_AT): _moment,
    }
)


async def async_rate(
    context: SkyLumaContext, recommended_at: datetime | None = None
) -> None:
    """Count a "too cold" rating, or tell the user why it cannot be counted."""
    try:
        await context.async_submit_too_cold(recommended_at)
    except SupersededError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="feedback_superseded"
        ) from err
    except FeedbackError as err:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key=f"feedback_{err.problem}"
        ) from err


async def _async_check_permission(call: ServiceCall, entity_id: str) -> None:
    """Ask for what pressing the button asks for."""
    if call.context.user_id is None:
        return
    user = await call.hass.auth.async_get_user(call.context.user_id)
    if user is None:
        raise UnknownUser(context=call.context, entity_id=entity_id)
    if not user.permissions.check_entity(entity_id, POLICY_CONTROL):
        raise Unauthorized(
            context=call.context, entity_id=entity_id, permission=POLICY_CONTROL
        )


async def _async_rate_too_cold(call: ServiceCall) -> None:
    (entity_id,) = call.data[ATTR_ENTITY_ID]
    await _async_check_permission(call, entity_id)
    button = er.async_get(call.hass).async_get(entity_id)
    if (
        button is None
        or button.platform != DOMAIN
        or button.translation_key != TOO_COLD_KEY
    ):
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="not_a_too_cold_button",
            translation_placeholders={"entity_id": entity_id},
        )
    entry: SkyLumaConfigEntry = service.async_get_config_entry(
        call.hass, DOMAIN, button.config_entry_id
    )
    await async_rate(
        entry.runtime_data.context, call.data[SkyLumaServiceArgument.RECOMMENDED_AT]
    )


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""
    hass.services.async_register(
        DOMAIN, SkyLumaService.RATE_TOO_COLD, _async_rate_too_cold, schema=_SCHEMA
    )
