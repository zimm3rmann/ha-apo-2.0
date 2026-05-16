# Live Test Checklist

## Preconditions

- Home Assistant can load this repo as a HACS custom integration.
- The Anova Precision Oven 2.0 is online and visible in the Anova Oven app.
- A Personal Access Token from the Anova Oven app is available.

## Setup Validation

1. Install the integration through HACS as a custom repository.
2. Restart Home Assistant.
3. Add `Anova Precision Oven 2.0` from Devices & services.
4. Paste the Anova Personal Access Token.
5. Confirm the config flow discovers at least one `oven_v2` device.
6. Confirm Home Assistant creates one device per discovered oven.

## Current Live Findings

- Home Assistant API is reachable at `http://homeassistant.local:8123/`.
- Home Assistant authenticated successfully and reports version `2026.5.1`.
- HACS is loaded in Home Assistant.
- The Anova Personal Access Token connects to Anova's WebSocket API.
- Anova discovery reports one paired `oven_v2` device named `Anova Precision Oven`.
- Live state events use `EVENT_APO_STATE` with telemetry under `payload.state.nodes` and mode information under `payload.state.state`.
- Direct installation into Home Assistant is still blocked until the integration is available from a GitHub repository or filesystem access to `/config/custom_components` is provided.

## Telemetry Validation

1. Open the created oven device.
2. Confirm the state, temperature, humidity, fan, timer, and binary sensors populate while the oven is idle.
3. Start a short manual cook from the oven UI and confirm telemetry updates in Home Assistant.
4. Download diagnostics from the integration if any entity stays unknown.
5. Compare diagnostics payload paths to the entity extractors in `state.py`.

## Control Validation

1. Call `anova_precision_oven_2.start_roast` with a low temperature and short duration.
2. Confirm the oven receives the cook request and the timer starts.
3. Call `anova_precision_oven_2.stop`.
4. Confirm the oven stops.
5. Repeat for `start_steam` and `start_sous_vide` only after the basic roast path is confirmed.

## Items To Confirm

- Exact Anova telemetry paths while an active cook is running.
- Whether command responses include `requestId`.
- Whether heartbeat pings are enough to keep the Anova WebSocket open beyond 30 minutes.
- Whether Home Assistant service device selectors render correctly in the target installation.
