import logging
from datetime import timedelta

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .lib import TelecoDaisy

_LOGGER = logging.getLogger(__name__)


class TelecoDaisyHub:
    def __init__(self, hass: HomeAssistant, email: str, password: str):
        self.hass = hass

        self.client = TelecoDaisy(
            email=email, password=password, session=async_get_clientsession(hass)
        )

        self.devices = []

        self.coordinator = DataUpdateCoordinator(
            hass,
            _LOGGER,
            name="Teleco Daisy Update",
            update_method=self.async_update_data,
            update_interval=timedelta(seconds=60),
        )

    async def async_setup(self) -> bool:
        """Raises ConfigEntryNotReady on cloud errors so HA retries setup."""
        try:
            await self.client.login()
            installations = await self.client.get_account_installation_list()
        except Exception as err:
            raise ConfigEntryNotReady(
                f"Cannot reach Teleco Daisy cloud: {err}"
            ) from err

        if not installations:
            _LOGGER.error("No installations found for this account.")
            return False

        devices = []
        try:
            for installation in installations:
                rooms = await self.client.get_room_list(installation)
                for room in rooms:
                    devices.extend(room.deviceList)
        except Exception as err:
            raise ConfigEntryNotReady(f"Cannot load Teleco Daisy rooms: {err}") from err

        self.devices = devices
        return True

    async def async_update_data(self):
        try:
            for device in self.devices:
                await device.update_state()
            return self.devices
        except Exception as err:
            raise UpdateFailed(f"Error communicating with Daisy API: {err}") from err
