# Contributing

Issues and pull requests are welcome.

## Development Notes

- Keep changes scoped to the integration under `custom_components/anova_precision_oven_2`.
- Do not commit Anova Personal Access Tokens, Home Assistant tokens, diagnostics containing private IDs, or local Home Assistant config.
- Prefer small pull requests with a clear description and testing notes.
- Run the basic local checks from the README before opening a pull request.

## Testing

At minimum, validate:

- Python syntax with `python3 -m compileall custom_components`
- JSON files with `python3 -m json.tool`
- YAML structure for `services.yaml`
- Home Assistant setup flow against a test instance when touching config flow or runtime code

