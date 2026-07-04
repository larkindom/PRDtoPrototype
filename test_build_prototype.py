import copy

import pytest

from build_prototype import PRDError, build_html, validate_prd

VALID_PRD = {
    "title": "Test Product",
    "problem": "Something is broken.",
    "goals": ["Fix it"],
    "personas": [{"name": "User", "needs": "It to work"}],
    "screens": [
        {
            "id": "home",
            "name": "Home",
            "description": "Landing screen",
            "key_elements": ["A button"],
            "actions": [{"label": "Go", "goes_to": "detail"}],
        },
        {
            "id": "detail",
            "name": "Detail",
            "description": "Detail screen",
            "key_elements": [],
            "actions": [{"label": "Back", "goes_to": "home"}],
        },
    ],
}


def _prd(**overrides):
    prd = copy.deepcopy(VALID_PRD)
    prd.update(overrides)
    return prd


def test_valid_prd_passes_validation():
    validate_prd(_prd())  # should not raise


def test_missing_title_is_rejected():
    prd = _prd()
    del prd["title"]
    with pytest.raises(PRDError, match="title"):
        validate_prd(prd)


def test_no_screens_is_rejected():
    with pytest.raises(PRDError, match="screens"):
        validate_prd(_prd(screens=[]))


def test_duplicate_screen_id_is_rejected():
    prd = _prd()
    prd["screens"][1]["id"] = "home"  # collides with screens[0]
    with pytest.raises(PRDError, match="duplicate screen id"):
        validate_prd(prd)


def test_dangling_action_target_is_rejected():
    prd = _prd()
    prd["screens"][0]["actions"][0]["goes_to"] = "nonexistent"
    with pytest.raises(PRDError, match="unknown screen"):
        validate_prd(prd)


def test_screen_missing_name_is_rejected():
    prd = _prd()
    del prd["screens"][0]["name"]
    with pytest.raises(PRDError, match="missing 'name'"):
        validate_prd(prd)


def test_build_html_includes_every_screen_id():
    out = build_html(_prd())
    assert 'id="screen-home"' in out
    assert 'id="screen-detail"' in out


def test_build_html_wires_actions_to_targets():
    out = build_html(_prd())
    assert 'data-goto="detail"' in out
    assert 'data-goto="home"' in out


def test_build_html_escapes_untrusted_prd_content():
    prd = _prd()
    prd["screens"][0]["name"] = '<script>alert(1)</script>'
    out = build_html(prd)
    assert "<script>alert(1)</script>" not in out
    assert "&lt;script&gt;" in out
