# Anova Precision Oven 2.0 for Home Assistant

A custom Home Assistant integration for the Anova Precision Oven 2.0. It uses Anova's official Wi-Fi WebSocket API and is intended for installation through HACS.

This project is unofficial and is not affiliated with or endorsed by Anova Culinary.

## Features

- UI setup from Home Assistant
- Personal Access Token authentication from the Anova Oven app
- Discovery of paired `oven_v2` devices
- Home Assistant device entries for discovered ovens
- A climate entity for compact area and thermostat-style control
- Temperature, humidity, timer, state, and diagnostic sensors
- Door, running, heating, and steam binary sensors
- Stop cook button, disabled by default because the climate entity provides off control
- Service actions for roast, steam, sous vide, stop, and display temperature unit

## Requirements

- Home Assistant 2024.8.0 or newer
- HACS
- Anova Precision Oven 2.0 paired to your Anova account
- Anova Personal Access Token

Create a token in the Anova Oven app from `More > Developer > Personal Access Tokens`. Tokens start with `anova-`.

## HACS Installation

1. Open HACS.
2. Add `https://github.com/zimm3rmann/ha-apo-2.0` as a custom repository.
3. Select category `Integration`.
4. Install `Anova Precision Oven 2.0`.
5. Restart Home Assistant.
6. Go to `Settings > Devices & services > Add integration`.
7. Search for `Anova Precision Oven 2.0`.
8. Paste your Anova Personal Access Token.

## Entities

Each discovered oven creates:

- Oven climate control
- State
- Dry bulb temperature
- Dry bulb setpoint
- Wet bulb temperature
- Wet bulb setpoint
- Probe temperature
- Relative humidity
- Steam percentage
- Fan speed
- Timer remaining
- Last seen
- Running
- Door
- Heating
- Steam
- Stop cook

Some values may be unknown until the oven reports that field. Diagnostics can be downloaded from Home Assistant if a payload path needs to be checked.

## Climate Control

The main oven entity is exposed as a Home Assistant climate entity so area dashboards show one compact control instead of separate controls.

It supports:

- On and off
- Current temperature
- Target temperature
- Target humidity, defaulting to 0
- Fan speed
- Heating element preset

Heating element presets are:

- Rear
- Top
- Bottom
- Top + bottom
- Top + rear
- Bottom + rear

Anova's Personal Access Token API currently documents start and stop commands, not in-place edit commands. When the oven is already running, changing climate settings sends a new single-stage manual cook with the updated settings.

## Service Actions

The integration registers these service actions:

- `anova_precision_oven_2.start_roast`
- `anova_precision_oven_2.start_steam`
- `anova_precision_oven_2.start_sous_vide`
- `anova_precision_oven_2.stop`
- `anova_precision_oven_2.set_temperature_unit`

Start actions require an explicit Home Assistant device target, temperature, and duration. Temperatures are sent to Anova in Celsius.

## Safety

Starting an oven remotely has real-world risk. Confirm settings on the oven before relying on automations, and keep cook automations conservative.

## Brand Assets

The repository includes Anova logo assets in `brand/` for HACS and `custom_components/anova_precision_oven_2/brand/` for Home Assistant's local brand image support. The logo is used only to identify Anova-compatible devices and may still be subject to trademark restrictions.

## Development

The integration code lives in `custom_components/anova_precision_oven_2`.

Useful checks:

```bash
python3 -m compileall custom_components
python3 -m json.tool hacs.json
python3 -m json.tool custom_components/anova_precision_oven_2/manifest.json
python3 -m json.tool custom_components/anova_precision_oven_2/translations/en.json
```

Project notes and live-test steps are in `aidocs/`.

## API References

- https://developer.anovaculinary.com/docs/devices/wifi/overview
- https://developer.anovaculinary.com/docs/devices/wifi/authentication
- https://developer.anovaculinary.com/docs/devices/wifi/oven-commands
- https://github.com/anova-culinary/developer-project-wifi
