# Project Overview

## Goal

Build a HACS-installable Home Assistant custom integration for the Anova Precision Oven 2.0.

## Integration Shape

- Domain: `anova_precision_oven_2`
- Install path: `custom_components/anova_precision_oven_2`
- I/O model: Anova cloud WebSocket
- Home Assistant class: cloud push
- Setup method: config flow with Anova Personal Access Token

## Current Capability

- Connects to Anova's WebSocket API with `supportedAccessories=APO`.
- Discovers `oven_v2` devices from `EVENT_APO_WIFI_LIST`.
- Tracks live APO 2.0 state from `EVENT_APO_STATE`.
- Exposes Home Assistant entities for oven state and common telemetry.
- Exposes a climate entity for compact area and thermostat-style control.
- Provides explicit service actions for oven control.
- Includes local brand images under the integration `brand/` directory.

## Known Follow-Up Work

- Validate active-cook telemetry paths with a real cook in progress.
- Confirm all service command payloads against real oven behavior.
- Add Home Assistant integration tests once the repository has a standard test harness.
- Add release packaging after the first public tag.
