"""harbor_universe.csv: ID consistency with the crosswalk and the core flag (T2.1b)."""

import pandas as pd

from harborfund.reference import universe as u


def read(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def test_committed_universe_is_consistent():
    uni = read(u.UNIVERSE_PATH)
    problems = u.check(uni, read(u.CROSSWALK_PATH), read(u.COUNTIES_PATH))
    assert problems == []
    assert (uni["core"] == "true").sum() == 58  # the inventory (decisions log, 2026-11-23)
    assert list(uni.columns) == u.COLUMNS


def test_additions_match_additions_table():
    uni = read(u.UNIVERSE_PATH)
    add = read(u.ADDITIONS_PATH)
    assert set(uni.loc[uni["source"] == "addition", "harbor_id"]) == set(
        add.loc[add["decision"] == "added", "port_id"]
    )


def test_check_catches_problems():
    counties = read(u.COUNTIES_PATH)
    uni = pd.DataFrame(
        [
            ["CA-a", "A", "CA", "06001", "37.8", "-122.3", "inventory", "true", "x", "src", ""],
            ["CA-add-b", "B", "CA", "06001", "", "", "addition", "true", "", "", ""],
        ],
        columns=u.COLUMNS,
    )
    cw = pd.DataFrame(
        [["CA-a", "A", "CA", "06001"], ["CA-c", "C", "CA", "06001"]],
        columns=["harbor_id", "harbor_name", "state", "county_fips"],
    )
    text = " | ".join(u.check(uni, cw, counties))
    assert "not in universe: ['CA-c']" in text
    assert "not in crosswalk: ['CA-add-b']" in text
    assert "core flag disagrees" in text
    assert "blank coordinate must say" in text
