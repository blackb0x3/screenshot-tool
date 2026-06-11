"""Display-free unit tests for screenshot.py.

These exercise only the pure selection/parsing helpers, so they run on headless
CI (importing `mss` is fine; only `mss.MSS()`/`grab` need a real display).
"""

import argparse
import re

import pytest

import screenshot


# Three monitors; the primary (origin 0,0) is index 1, to prove the default
# does not just pick index 0.
MONITORS = [
    {"left": 3840, "top": 0, "width": 3840, "height": 2160},
    {"left": 0, "top": 0, "width": 3840, "height": 2160},
    {"left": -3840, "top": 0, "width": 3840, "height": 2160},
]


def make_args(**overrides) -> argparse.Namespace:
    base = {
        "index": None,
        "output": None,
        "list_only": False,
        "region": None,
        "all": False,
        "delay": 0.0,
    }
    base.update(overrides)
    return argparse.Namespace(**base)


# --- primary_index -----------------------------------------------------------

def test_primary_index_picks_origin_monitor():
    assert screenshot.primary_index(MONITORS) == 1


def test_primary_index_falls_back_to_zero():
    no_origin = [{"left": 10, "top": 10, "width": 100, "height": 100}]
    assert screenshot.primary_index(no_origin) == 0


# --- parse_region ------------------------------------------------------------

def test_parse_region_valid():
    assert screenshot.parse_region("10,20,800,600") == {
        "left": 10,
        "top": 20,
        "width": 800,
        "height": 600,
    }


def test_parse_region_allows_negative_origin():
    region = screenshot.parse_region("-3840,0,100,100")
    assert region["left"] == -3840


@pytest.mark.parametrize("bad", ["1,2,3", "1,2,3,4,5", "a,b,c,d", "0,0,0,100", "0,0,100,-1"])
def test_parse_region_rejects_bad_input(bad):
    with pytest.raises(argparse.ArgumentTypeError):
        screenshot.parse_region(bad)


# --- select_targets ----------------------------------------------------------

def test_default_selects_primary():
    targets, error = screenshot.select_targets(make_args(), MONITORS)
    assert error is None
    assert targets == [("1", MONITORS[1])]


def test_explicit_index_in_range():
    targets, error = screenshot.select_targets(make_args(index=2), MONITORS)
    assert error is None
    assert targets == [("2", MONITORS[2])]


def test_explicit_index_out_of_range():
    targets, error = screenshot.select_targets(make_args(index=9), MONITORS)
    assert targets == []
    assert "out of range" in error


def test_all_expands_to_every_monitor():
    targets, error = screenshot.select_targets(make_args(all=True), MONITORS)
    assert error is None
    assert targets == [("0", MONITORS[0]), ("1", MONITORS[1]), ("2", MONITORS[2])]


def test_region_target():
    region = {"left": 0, "top": 0, "width": 800, "height": 600}
    targets, error = screenshot.select_targets(make_args(region=region), MONITORS)
    assert error is None
    assert targets == [("region", region)]


def test_no_monitors_is_an_error():
    targets, error = screenshot.select_targets(make_args(), [])
    assert targets == []
    assert error


@pytest.mark.parametrize(
    "overrides",
    [
        {"all": True, "index": 0},
        {"all": True, "region": {"left": 0, "top": 0, "width": 10, "height": 10}},
        {"region": {"left": 0, "top": 0, "width": 10, "height": 10}, "index": 1},
        {"all": True, "output": "-"},
    ],
)
def test_invalid_mode_combinations(overrides):
    targets, error = screenshot.select_targets(make_args(**overrides), MONITORS)
    assert targets == []
    assert error


# --- default_output ----------------------------------------------------------

def test_default_output_shape():
    name = screenshot.default_output("2")
    assert re.fullmatch(r"screenshot-2-\d{8}-\d{6}\.png", name)
