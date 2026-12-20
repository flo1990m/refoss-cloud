from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .channels import channel_name, device_channels
from .const import DOMAIN
from .entity import RefossEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    known = set()

    def add_devices(device_uuids):
        entities = []

        for device_uuid in device_uuids:
            if device_uuid in known:
                continue

            known.add(device_uuid)
            channels = device_channels(coordinator.devices[device_uuid])

            for channel in channels:
                entities.append(
                    RefossSwitch(coordinator, device_uuid, channel, len(channels) > 1)
                )

        if entities:
            async_add_entities(entities)

    add_devices(coordinator.devices.keys())

    unsubscribe = async_dispatcher_connect(
        hass,
        f"{DOMAIN}_{entry.entry_id}_new_devices",
        add_devices,
    )

    entry.async_on_unload(unsubscribe)


class RefossSwitch(RefossEntity, SwitchEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, device_uuid, channel=0, multi_channel=False):
        super().__init__(coordinator, device_uuid)
        self.channel = channel

        # Channel 0 keeps the historical unique_id so existing automations keep working.
        if channel == 0:
            self._attr_unique_id = f"{device_uuid}_switch"
        else:
            self._attr_unique_id = f"{device_uuid}_{channel}"

        if not multi_channel:
            # Single-outlet plug: the entity keeps the device name, as before.
            self._attr_name = None
        elif channel == 0:
            self._attr_translation_key = "main"
        elif self.device["channels"][channel].get("type") == "USB":
            self._attr_translation_key = "usb"
        else:
            self._attr_translation_key = "outlet"
            self._attr_translation_placeholders = {"channel": str(channel)}

    @property
    def name(self):
        # Name set in the Refoss app, read again on each cloud device list refresh.
        if self.channel:
            app_name = channel_name(self.device, self.channel)

            if app_name:
                return app_name

        return super().name

    @property
    def is_on(self):
        if self.channel == 0:
            return self.refoss_state.get("onoff")

        return self.refoss_state.get("channels", {}).get(self.channel)

    @property
    def extra_state_attributes(self):
        attributes = {}

        # Electricity readings belong to the whole device and stay on channel 0.
        if self.channel != 0:
            return attributes

        power = self.refoss_state.get("power")
        supports_electricity = self.refoss_state.get("supports_electricity")

        if supports_electricity is True:
            attributes["power"] = power

            if self.is_on and power is not None:
                attributes["power_display"] = f"{power:.0f} W"
            else:
                attributes["power_display"] = ""

        return attributes

    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_set_switch(
            self.device_uuid,
            True,
            self.channel,
        )

    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_set_switch(
            self.device_uuid,
            False,
            self.channel,
        )
