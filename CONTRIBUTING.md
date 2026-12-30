# Contributing

Bug reports, ideas and pull requests are welcome.

## Development setup

You need [uv](https://docs.astral.sh/uv/). It installs the right Python version
and all development dependencies, including Home Assistant itself:

```shell
uv sync --locked
```

## Checks

Run these before opening a pull request. CI runs the same checks (the
formatter with `--check`), and also Hassfest and the HACS validation.

```shell
uv run ruff format .     # format
uv run ruff check .      # lint
uv run mypy              # type-check the integration
uv run pytest --cov      # tests, with a 95 % coverage floor
```

The tests of the dashboard card run as a part of pytest when
[Node](https://nodejs.org/) is installed and are skipped otherwise. Nothing has to be
installed with npm.

To validate the integration's metadata the way Home Assistant does:

```shell
docker run --rm -v "$PWD":/github/workspace ghcr.io/home-assistant/hassfest
```

## Guidelines

- Follow the current
  [Home Assistant integration guidelines](https://contributors.home-assistant.io/).
- Keep the layers apart as described in [docs/architecture.md](docs/architecture.md):
  everything marked "no Home Assistant imports" there must stay free of them. That
  is the clients and models, the rules, the texts and what is worked out from an answer.
- Tests never call a real SkyLuma server or Open-Meteo. Mock HTTP with the `aioclient_mock`
  fixture and reuse the recorded answers in `tests/fixtures/`.
- Test through Home Assistant (config entries, states) rather than through
  internal details where that is practical.
- For Home Assistant labels, forms, and repairs, edit
  `custom_components/skyluma/translations/`. Keep the regional copies in sync.
- For recommendation text, see [Units and language](docs/architecture.md#units-and-language)
  and the catalogues under `custom_components/skyluma/languages/`. English
  phrases live alongside the code that renders them.
- Check card strings in `custom_components/skyluma/www/skyluma-card.js` and
  notification text in `blueprints/automation/skyluma/` where relevant.
  Test the rendered text, including units, times and threshold wording.
- Before sharing diagnostics, review [what they contain](docs/data-source.md#the-diagnostics-download)
  and remove personal readings and location details from attachments.
- Keep pull requests small and focused, with a
  [conventional commit](https://www.conventionalcommits.org/) style title such
  as `fix: handle a missing forecast hour`.

## Trying it in Home Assistant

Copy or symlink `custom_components/skyluma` into the `custom_components`
directory of a development Home Assistant instance and restart it. Do not test
unreleased changes on an instance you depend on.
