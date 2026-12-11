# Data collector

Service for retrieving data from finished games and data about upcoming games
of English Premier League.

This is only a part of the `Match Predictor` monorepo. The project overview is
here - [README](../README.md) and each service is documented in detail in its
own subfolder of [`docs/`](../docs/) - for this service that is
[`docs/data-collector/`](../docs/data-collector/).

## Running locally

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                    # creates .venv and installs the dependencies
uv run data-collector      # runs the service
uv run pytest              # runs the tests
```

Configuration is read from environment variables and from `.env` in this folder,
which is gitignored. Copy [`.env.example`](.env.example) to `.env` and fill in the
values.
