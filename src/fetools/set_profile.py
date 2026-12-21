"""Interactively create or update API access profiles stored in a JSON file.

The file maps profile names to a dict of fields, e.g.::

    {
        "acme-prod": {
            "client": "...", "firm": "...", "environment": "prod",
            "server": "...", "username": "...", "is_default": true
        }
    }

Passwords are never stored here: they are asked for only when an API call is made.

Usage::

    python -m fetools.set_profile                       # create or edit a profile
    python -m fetools.set_profile --default PROFILE     # make PROFILE the default
"""

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

PROFILES_PATH = Path.home() / ".fetools" / "profiles.json"


@dataclass(frozen=True)
class Field:
    """One profile entry to prompt for.

    Args:
        key: Key the answer is saved under.
        label: Text shown in the prompt.
        choices: If given, the answer must be one of these.
        is_bool: Ask a yes/no question and save ``true``/``false``.
        default: Value used when the answer is blank and the profile has none yet.
    """

    key: str
    label: str
    choices: tuple[str, ...] | None = None
    is_bool: bool = False
    default: str | bool | None = None


# Add new entries here; existing profiles get prompted for them on their next update.
FIELDS: tuple[Field, ...] = (
    Field("client", "Client"),
    Field("firm", "Firm"),
    Field("environment", "Environment", choices=("prod", "staging", "dev")),
    Field("server", "Server"),
    Field("username", "Username"),
    Field("is_default", "Default profile", is_bool=True, default=False),
)


def load_profiles(path: Path = PROFILES_PATH) -> dict[str, dict]:
    """Return all saved profiles, or an empty dict if the file does not exist."""
    if not path.exists():
        return {}
    # utf-8-sig also accepts a BOM, which some Windows editors add on save.
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _parse(field: Field, answer: str) -> str | bool | None:
    """Turn a non-empty answer into the value to save, or None if it is invalid."""
    if field.is_bool:
        return {"y": True, "yes": True, "n": False, "no": False}.get(answer.lower())
    if field.choices is not None and answer not in field.choices:
        return None
    return answer


def _prompt(field: Field, current: str | bool | None) -> str | bool:
    """Ask for one field until a valid answer is given; blank keeps the current value."""
    fallback = current if current is not None else field.default
    if field.is_bool:
        options = " (y/n)"
    elif field.choices is not None:
        options = f" ({'/'.join(field.choices)})"
    else:
        options = ""
    if fallback is None:
        hint = ""
    elif isinstance(fallback, bool):
        hint = f" [{'y' if fallback else 'n'}]"
    else:
        hint = f" [{fallback}]"

    while True:
        answer = input(f"{field.label}{options}{hint}: ").strip()
        if not answer:
            if fallback is not None:
                return fallback
            print(f"{field.label} cannot be empty.")
            continue
        value = _parse(field, answer)
        if value is not None:
            return value
        print(f"Invalid answer for {field.label}.")


def set_profile(
    profile_name: str | None = None,
    fields: tuple[Field, ...] = FIELDS,
    path: Path = PROFILES_PATH,
) -> dict:
    """Prompt for each field of a profile and save it to ``path``.

    Setting ``is_default`` on this profile clears it on every other profile.

    Args:
        profile_name: Profile name. Prompted for when not given.
        fields: The entries to prompt for.
        path: JSON file holding all profiles. Other profiles in it are kept.

    Returns:
        The saved profile.
    """
    profiles = load_profiles(path)
    if profile_name is None:
        if profiles:
            print(f"Existing profiles: {', '.join(sorted(profiles))}")
        profile_name = str(_prompt(Field("profile_name", "Profile name"), None))

    # Start from the stored profile so keys not in ``fields`` are kept.
    profile = dict(profiles.get(profile_name, {}))
    for field in fields:
        profile[field.key] = _prompt(field, profile.get(field.key))

    if profile.get("is_default"):
        _clear_defaults(profiles)

    profiles[profile_name] = profile
    _save_profiles(profiles, path)
    print(f"Saved profile '{profile_name}' to {path}")
    return profile


def set_default(profile_name: str, path: Path = PROFILES_PATH) -> None:
    """Make an existing profile the default and clear the flag on all others.

    Raises:
        KeyError: If no profile with that name exists.
    """
    profiles = load_profiles(path)
    if profile_name not in profiles:
        available = ", ".join(sorted(profiles)) or "none"
        raise KeyError(f"No profile named '{profile_name}'. Existing profiles: {available}")
    _clear_defaults(profiles)
    profiles[profile_name]["is_default"] = True
    _save_profiles(profiles, path)
    print(f"'{profile_name}' is now the default profile")


def _clear_defaults(profiles: dict[str, dict]) -> None:
    for profile in profiles.values():
        profile["is_default"] = False


def _save_profiles(profiles: dict[str, dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(profiles, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None, path: Path = PROFILES_PATH) -> None:
    parser = argparse.ArgumentParser(description="Manage d1g1t API access profiles.")
    parser.add_argument(
        "--default",
        metavar="PROFILE_NAME",
        help="make an existing profile the default instead of creating or editing one",
    )
    args = parser.parse_args(argv)

    if args.default is None:
        set_profile(path=path)
        return
    try:
        set_default(args.default, path=path)
    except KeyError as exc:
        parser.error(exc.args[0])


if __name__ == "__main__":
    main()
