# fetools
d1g1t Financial Engineering tools

Data downloading and handling built on [pandas](https://pandas.pydata.org/),
[s3fs](https://s3fs.readthedocs.io/) and
[drf_client](https://github.com/dkarchmer/django-rest-framework-client).

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync                 # create .venv and install everything (incl. dev tools)
cp .env.example .env    # then fill in AWS settings
uv run python -m fetools.set_profile   # add a d1g1t API profile
```

Profiles are saved to `~/.fetools/profiles.json`. Passwords are never stored:
they are asked for only when an API call is made.

## Common commands

```sh
uv run pytest           # run tests
uv run ruff check .     # lint
uv run ruff format .    # format
uv add <package>        # add a runtime dependency
uv add --dev <package>  # add a dev-only dependency
```

## Layout

```
src/fetools/   package code
tests/         pytest tests
```
