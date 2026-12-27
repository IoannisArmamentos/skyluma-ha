"""Tests for feedback storage on real files, while an entry is removed or reloaded.

A write runs in a worker thread, so removing or reloading the entry can overlap
with it. These tests hold the write at that point instead of relying on timing.
"""

import asyncio
from collections.abc import Iterator
import json
from pathlib import Path
import threading
from typing import Any
from unittest.mock import patch

from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import issue_registry as ir, storage as ha_storage
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.skyluma.const import CONF_INDOOR_PM25, DOMAIN

from .conftest import make_entry, setup_integration

pytestmark = pytest.mark.usefixtures("recorded_time")

INDOOR = "sensor.living_room_pm25"
# The `hass` fixture replaces this with a store in memory.
REAL_FILES = ha_storage._FileStoreIO


@pytest.fixture(autouse=True)
def storage(hass: HomeAssistant, tmp_path: Path) -> Iterator[Path]:
    """Let Home Assistant store in a real, temporary directory."""
    hass.config.config_dir = str(tmp_path)
    with patch.object(ha_storage, "_FileStoreIO", REAL_FILES):
        yield tmp_path / ".storage"


async def give_time(task: asyncio.Task[Any]) -> None:
    """Let a task run for up to 0.2 s of real time; the clock is frozen."""
    loop = asyncio.get_running_loop()
    for _ in range(20):
        if task.done():
            return
        await loop.run_in_executor(None, threading.Event().wait, 0.01)


class HeldWrite:
    """Holds the next write of a feedback file just before it reaches the disk."""

    def __init__(self) -> None:
        """Initialize a holder that lets writes pass until it is armed."""
        self._loop = asyncio.get_running_loop()
        self._write = ha_storage.write_utf8_file
        self.armed = False
        self.reached = asyncio.Event()
        self.release = threading.Event()

    def __call__(self, path: str, *args: Any, **kwargs: Any) -> None:
        """Stand in for the function that writes a file."""
        if self.armed and Path(path).name.startswith(f"{DOMAIN}."):
            self.armed = False
            self._loop.call_soon_threadsafe(self.reached.set)
            assert self.release.wait(10)
        self._write(path, *args, **kwargs)


@pytest.fixture
async def held_write() -> Iterator[HeldWrite]:
    held = HeldWrite()
    with patch.object(ha_storage, "write_utf8_file", held):
        yield held
        held.release.set()


async def start(hass: HomeAssistant, serve: Any) -> MockConfigEntry:
    serve(temperature=18)
    hass.states.async_set(
        INDOOR, "40", {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
    )
    entry = make_entry({CONF_INDOOR_PM25: INDOOR})
    await setup_integration(hass, entry)
    return entry


def files(storage: Path) -> list[str]:
    return sorted(path.name for path in storage.glob(f"{DOMAIN}.*"))


@pytest.mark.parametrize("damaged_copy", [False, True])
async def test_removal_during_a_write_leaves_no_file(
    hass: HomeAssistant, serve, storage: Path, held_write: HeldWrite, damaged_copy: bool
) -> None:
    """The write must not bring back the file that the removal deleted."""
    entry = await start(hass, serve)
    context = entry.runtime_data.context
    assert files(storage) == [f"{DOMAIN}.{entry.entry_id}"]
    if damaged_copy:
        (storage / f"{DOMAIN}.{entry.entry_id}.damaged").write_text("{}")

    held_write.armed = True
    pressing = hass.async_create_task(context.async_submit_too_cold())
    await held_write.reached.wait()
    removing = hass.async_create_task(hass.config_entries.async_remove(entry.entry_id))
    # Without a common lock the removal finishes here, before the write does.
    await give_time(removing)
    held_write.release.set()
    await asyncio.gather(pressing, removing)
    await hass.async_block_till_done()

    assert files(storage) == []
    # Nor may a notice about an entry that no longer exists stay behind.
    issue_id = f"feedback_storage_{entry.entry_id}"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id) is None


async def test_write_waiting_behind_another_is_dropped_by_the_removal(
    hass: HomeAssistant, serve, storage: Path, held_write: HeldWrite
) -> None:
    entry = await start(hass, serve)
    context = entry.runtime_data.context
    store = context._store

    held_write.armed = True
    first = hass.async_create_task(store.async_save(context.adaptation))
    await held_write.reached.wait()
    second = hass.async_create_task(store.async_save(context.adaptation))
    removing = hass.async_create_task(hass.config_entries.async_remove(entry.entry_id))
    await give_time(removing)
    held_write.release.set()

    # What the first one wrote is gone when it returns or shortly after; the
    # second one must not write at all.
    await asyncio.gather(first, removing)
    assert await second is False
    assert files(storage) == []


async def test_rating_while_stopping_is_not_written_for_a_removed_entry(
    hass: HomeAssistant, serve, storage: Path
) -> None:
    """While stopping, a write is put off to the end; removal must cancel it."""
    entry = await start(hass, serve)
    hass.set_state(CoreState.stopping)
    await entry.runtime_data.context.async_submit_too_cold()

    await hass.config_entries.async_remove(entry.entry_id)
    hass.bus.async_fire_internal(EVENT_HOMEASSISTANT_FINAL_WRITE)
    await hass.async_block_till_done()

    assert files(storage) == []


async def test_reload_during_a_write_keeps_the_rating(
    hass: HomeAssistant, serve, storage: Path, held_write: HeldWrite
) -> None:
    """The reloaded entry must not start from the state before the write."""
    entry = await start(hass, serve)

    held_write.armed = True
    pressing = hass.async_create_task(
        entry.runtime_data.context.async_submit_too_cold()
    )
    await held_write.reached.wait()
    reloading = hass.async_create_task(hass.config_entries.async_reload(entry.entry_id))
    await give_time(reloading)
    held_write.release.set()
    await asyncio.gather(pressing, reloading)
    await hass.async_block_till_done()

    assert entry.runtime_data.context.adaptation.ratings == 1
    stored = json.loads((storage / f"{DOMAIN}.{entry.entry_id}").read_text())
    assert stored["data"]["ratings"] == 1
