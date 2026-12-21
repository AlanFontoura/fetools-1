import json

import pytest

from fetools import set_profile as sp


@pytest.fixture
def answers(monkeypatch):
    """Feed scripted answers to input(), in order."""
    queue: list[str] = []
    monkeypatch.setattr("builtins.input", lambda _prompt: queue.pop(0))
    return queue


def test_creates_profile(tmp_path, answers):
    path = tmp_path / "profiles.json"
    answers += ["acme-prod", "Acme", "d1g1t", "prod", "api.acme.com", "alan", "y"]

    sp.set_profile(path=path)

    assert json.loads(path.read_text()) == {
        "acme-prod": {
            "client": "Acme",
            "firm": "d1g1t",
            "environment": "prod",
            "server": "api.acme.com",
            "username": "alan",
            "is_default": True,
        }
    }


def test_no_password_field():
    assert not any("password" in f.key for f in sp.FIELDS)


def test_invalid_answers_reprompt(tmp_path, answers):
    path = tmp_path / "profiles.json"
    # blank client, bad environment, bad yes/no, blank is_default -> default False
    answers += ["", "Acme", "f", "qa", "dev", "s", "u", "maybe", ""]

    profile = sp.set_profile("p", path=path)

    assert profile["client"] == "Acme"
    assert profile["environment"] == "dev"
    assert profile["is_default"] is False


def _two_profiles(path):
    path.write_text(
        json.dumps({"a": {"is_default": True}, "b": {"is_default": False, "client": "C"}})
    )


def test_set_default_moves_flag(tmp_path):
    path = tmp_path / "profiles.json"
    _two_profiles(path)

    sp.set_default("b", path=path)

    saved = json.loads(path.read_text())
    assert saved == {"a": {"is_default": False}, "b": {"is_default": True, "client": "C"}}


def test_set_default_unknown_profile(tmp_path):
    path = tmp_path / "profiles.json"
    _two_profiles(path)

    with pytest.raises(KeyError, match="Existing profiles: a, b"):
        sp.set_default("nope", path=path)
    assert json.loads(path.read_text())["a"]["is_default"] is True


def test_cli_default(tmp_path):
    path = tmp_path / "profiles.json"
    _two_profiles(path)

    sp.main(["--default", "b"], path=path)
    assert json.loads(path.read_text())["b"]["is_default"] is True

    with pytest.raises(SystemExit):
        sp.main(["--default", "nope"], path=path)


def test_update_keeps_blanks_extra_keys_and_moves_default(tmp_path, answers):
    path = tmp_path / "profiles.json"
    old = {"client": "C", "firm": "F", "environment": "dev", "server": "s", "username": "u"}
    path.write_text(
        json.dumps(
            {
                "a": {**old, "is_default": True},
                "b": {**old, "is_default": False, "extra": "kept"},
            }
        )
    )
    answers += ["", "", "staging", "", "", "y"]

    sp.set_profile("b", path=path)

    saved = json.loads(path.read_text())
    assert saved["b"] == {**old, "environment": "staging", "is_default": True, "extra": "kept"}
    assert saved["a"]["is_default"] is False
