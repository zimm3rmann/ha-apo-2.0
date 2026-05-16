# Release Prep

## First Public Release

1. Confirm the repository URL is `https://github.com/zimm3rmann/ha-apo-2.0`.
2. Confirm `manifest.json` documentation and issue tracker URLs match the repository.
3. Run local validation:
   - `python3 -m compileall custom_components`
   - `python3 -m json.tool hacs.json`
   - `python3 -m json.tool custom_components/anova_precision_oven_2/manifest.json`
   - YAML validation for `services.yaml`
4. Install through HACS as a custom repository.
5. Add the integration through Home Assistant's UI.
6. Validate discovery, telemetry, diagnostics, and stop control.
7. Validate the climate entity in an area dashboard.
8. Tag the release as `v0.1.0`.
9. Create a GitHub release with the changelog entry.

## Before Each Release

- Check that no credentials or unredacted diagnostics were committed.
- Bump `version` in `manifest.json`.
- Update `CHANGELOG.md`.
- Re-run the HACS install path from a clean Home Assistant instance when possible.
