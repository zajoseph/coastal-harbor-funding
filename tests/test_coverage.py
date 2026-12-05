"""Offline tests for harborfund.link.coverage (synthetic tables)."""

import pandas as pd

from harborfund.link import coverage as cv


def _cw():
    rows = [
        # harbor-specific district
        ("H1", "WA", "53009", "Port A", "owner", "port_district", "UEIA"),
        # county-wide owner UEI
        ("H2", "CA", "06059", "County B", "owner", "county", "UEIB"),
        # tenant operator
        ("H1", "WA", "53009", "Tenant T", "tenant_operator", "private", "UEIT"),
        # override: harbor dept UEI that is really city-wide
        ("H3", "CA", "06037", "LB Harbor", "owner", "city_department", "DBSHZ2LVFAE6"),
    ]
    cols = ["harbor_id", "state", "county_fips", "entity_name", "entity_role", "entity_type", "uei"]
    cw = pd.DataFrame(rows, columns=cols)
    cw["legacy_duns"] = ""
    cw["match_confidence"] = "high"
    cw["notes"] = ""
    return cw


def _uni():
    return pd.DataFrame(
        {
            "harbor_id": ["H1", "H2", "H3", "H4"],
            "county_fips": ["53009", "06059", "06037", "53009"],
            "state": ["WA", "CA", "CA", "WA"],
            "core": [True, True, True, False],
        }
    )


def _award(aid, uei, county, kw, src="prime", prime=None, amt=1.0, fy=2020):
    return {
        "award_id": aid,
        "award_source": src,
        "program_id": "pidp",
        "fy": fy,
        "amount_nominal": amt,
        "recipient_name": "x",
        "uei": uei,
        "duns": pd.NA,
        "recipient_state": "",
        "recipient_county": county,
        "pop_state": "",
        "pop_county": "",
        "pop_city": "",
        "description": "",
        "harbor_kw_flag": kw,
        "earmark_candidate_year": False,
        "geo_match_basis": "",
        "prime_award_id": prime,
    }


def test_uei_scope():
    s = cv.uei_scope(_cw()).tolist()
    assert s == ["harbor_specific", "government_wide", "harbor_specific", "government_wide"]


def test_candidate_kinds_and_measures():
    aw = pd.DataFrame(
        [
            _award("a1", "UEIA", "53009", True),  # entity_pass + strict
            _award("a2", "UEIA", "41001", False),  # entity_fail
            _award("a3", "UEIB", "06059", True),  # govwide (county-wide owner UEI)
            _award("a4", None, "53009", True),  # kw_only -> H1 and H4
            _award("a5", "UEIT", "53009", False),  # tenant entity_pass, not strict
            _award("s1", "UEIA", "53009", True, src="subaward", prime="a1"),  # pass-through
        ]
    )
    p = cv.candidate_pairs(aw, _cw(), _uni())
    got = sorted(zip(p["award_id"], p["harbor_id"], p["kind"]))
    assert got == [
        ("a1", "H1", "entity_pass"),
        ("a2", "H1", "entity_fail"),
        ("a3", "H2", "govwide"),
        ("a4", "H1", "kw_only"),
        ("a4", "H4", "kw_only"),
        ("a5", "H1", "entity_pass"),
    ]
    assert p.loc[p["award_id"] == "a1", "strict"].item()
    assert not p.loc[p["award_id"] == "a5", "strict"].item()
    ht = cv.harbor_table(p, _uni())
    h1 = ht.set_index("harbor_id").loc["H1"]
    assert h1["broad_n"] == 4 and h1["strict_n"] == 1
    sh = cv.share_with_candidate(ht).set_index("core")
    assert abs(sh.loc[True, "broad"] - 2 / 3) < 1e-9  # H1, H2 of H1-H3
    assert sh.loc[True, "strict"] == 1 / 3


def test_period():
    assert cv.period(pd.Series([2010, 2021, 2022, 2024, 2025, 2026])).tolist() == [
        "pre-IIJA",
        "pre-IIJA",
        "IIJA",
        "IIJA",
        "rollback",
        "rollback",
    ]


def test_subapplicant_award_flag_excludes_not_selected_and_unfunded():
    sa = pd.DataFrame(
        {
            "status": [
                "Subaward Accepted",
                "Closed",
                "Closed",
                "Not Selected",
                "Submitted to FEMA",
                "Obligated",
            ],
            "selectionStatus": [
                "Identified for Further Review",
                None,
                None,
                "Not Selected",
                "Identified for Further Review",
                None,
            ],
            "totalObligatedAmount_nominal": ["10", "5", "0", "0", "0", "7"],
        }
    )
    assert cv.subapplicant_award_flag(sa).tolist() == [True, True, False, False, False, True]


def test_strict_govwide_groups_zeros_concentration_countyline():
    aw = pd.DataFrame(
        [
            _award("a1", "UEIA", "53009", True, amt=10.0),  # H1 strict
            _award("a3", "UEIB", "06059", True, amt=5.0),  # H2 govwide + kw -> strict_govwide
            _award("a6", "UEIA", "53031", False, amt=1.0),  # H1 entity_fail, adjacent county
        ]
    )
    uni = _uni()
    p = cv.candidate_pairs(aw, _cw(), uni)
    assert p.loc[p["award_id"] == "a3", "strict_govwide"].item()
    ht = cv.harbor_table(p, uni)
    g = cv.harbor_uei_groups(_cw(), uni).set_index("harbor_id")
    assert g.loc["H1", "uei_group"] == "harbor_specific"
    assert g.loc["H2", "uei_group"] == "government_wide_only"
    assert g.loc["H3", "uei_group"] == "government_wide_only"  # LB override
    assert g.loc["H4", "uei_group"] == "no_uei"
    sbg = cv.strict_by_group(ht, g.reset_index()).set_index("denominator")
    assert sbg.loc["all core", "strict"] == 1 / 3
    assert sbg.loc["core with harbor-specific UEI", "strict"] == 1.0
    assert sbg.loc["all core", "strict_govwide"] == 1 / 3
    z = cv.zeros_table(ht, g.reset_index(), "strict")
    assert int(z["zero"].sum()) == 2
    c = cv.concentration(ht, "broad", top=1).set_index("set")
    assert c.loc["with LA/LB", "top1_harbors"] == "H1"
    cl = cv.county_line_count(p, uni, {("53009", "53031")})
    assert int(cl["adjacent_only"].sum()) == 1


def test_subaward_of_matched_prime_is_not_keyword_only():
    # Prime matched to H1 (WA 53009); its subaward sits in CA 06037 with a keyword flag.
    aw = pd.DataFrame(
        [
            _award("P1", "UEIA", "53009", True),
            _award("S1", "UEIX", "06037", True, src="subaward", prime="P1"),
            _award("S2", "UEIX", "06037", True, src="subaward", prime="P9"),
        ]
    )
    pairs = cv.candidate_pairs(aw, _cw(), _uni())
    assert ("S1", "H3") not in set(zip(pairs["award_id"], pairs["harbor_id"]))
    assert ("S2", "H3") in set(zip(pairs["award_id"], pairs["harbor_id"]))


def test_size_proxy(tmp_path):
    rows = []
    for pid, unit, n, v, scheme in [
        ("A", "A", 1, 10.0, "all"),
        ("B", "B", 1, 20.0, "all"),
        ("C", "C", 1, 30.0, "all"),
        ("D", "U", 2, 40.0, "all"),
        ("E", "W", 5, 50.0, "Dungeness crab"),
    ]:
        for y in range(2019, 2025):
            rows.append(
                {
                    "port_id": pid,
                    "month": f"{y}-01",
                    "unit_id": unit,
                    "species_scheme": scheme,
                    "n_ports_in_unit": n,
                    "value_usd": v,
                }
            )
    f = tmp_path / "port_month.csv"
    pd.DataFrame(rows).to_csv(f, index=False)
    s = cv.size_proxy(f).set_index("harbor_id")["size_class"].to_dict()
    assert s == {
        "A": "small",
        "B": "medium",
        "C": "large",
        "D": "shared unit",
        "E": "no all-species value",
    }


def test_big_facility_assignment_replaces_county_pairs():
    # H1 and H4 share county 53009. A BIG row assigned to H1 lands only at H1; one
    # assigned "none" lands nowhere; one with a subrecipient UEI matching H1's owner
    # but assigned "none" (site rule: other facility of the same owner) lands nowhere.
    rows = [
        _award("B1", pd.NA, "53009", True, src="agency_list"),
        _award("B2", pd.NA, "53009", True, src="agency_list"),
        _award("B3", "UEIA", "53009", True, src="agency_list_sub"),
    ]
    aw = pd.DataFrame(rows)
    aw["program_id"] = "fws_big"
    aw["harbor_id_assigned"] = ["H1", "none", "none"]
    aw["big_tier"] = ["2", "1", "not stated"]
    pairs = cv.candidate_pairs(aw, _cw(), _uni())
    got = set(zip(pairs["award_id"], pairs["harbor_id"], pairs["kind"]))
    assert got == {("B1", "H1", "big_facility")}
    assert not pairs["strict"].any()
    # Same subrecipient match, assignment agrees: entity_pass kept (strict).
    aw["harbor_id_assigned"] = ["H1", "none", "H1"]
    pairs = cv.candidate_pairs(aw, _cw(), _uni())
    got = set(zip(pairs["award_id"], pairs["harbor_id"], pairs["kind"]))
    assert got == {("B1", "H1", "big_facility"), ("B3", "H1", "entity_pass")}


def test_department_wide_parks_uei_is_government_wide():
    cw = pd.DataFrame(
        {
            "entity_type": ["county_department", "county_department"],
            "entity_role": ["operator", "operator"],
            "uei": ["LXKMK5ZYAYY7", "OTHER"],
        }
    )
    assert list(cv.uei_scope(cw)) == ["government_wide", "harbor_specific"]


def test_ncrf_site_and_name_candidates():
    # N1 assigned to H1 by site rule -> ncrf_site (broad). N2 assigned "none" with a name
    # candidate H4 -> ncrf_name only: in the queue, not in broad. N3 none, no candidate.
    rows = [
        _award("N1", pd.NA, "53009", True, src="agency_list_ncrf"),
        _award("N2", pd.NA, "53009", True, src="agency_list_ncrf"),
        _award("N3", pd.NA, "53009", False, src="agency_list_ncrf"),
    ]
    aw = pd.DataFrame(rows)
    aw["program_id"] = "ncrf"
    aw["harbor_id_assigned"] = ["H1", "none", "none"]
    aw["ncrf_name_candidate"] = ["", "H4", ""]
    pairs = cv.candidate_pairs(aw, _cw(), _uni())
    got = set(zip(pairs["award_id"], pairs["harbor_id"], pairs["kind"]))
    assert got == {("N1", "H1", "ncrf_site"), ("N2", "H4", "ncrf_name")}
    assert not pairs["strict"].any()
    pairs["core"] = pairs["harbor_id"].map({"H1": True, "H4": False})
    assert len(cv.review_queue(pairs)) == 2
    ht = cv.harbor_table(pairs, _uni()).set_index("harbor_id")
    assert ht.loc["H1", "broad_n"] == 1
    assert ht.loc["H4", "broad_n"] == 0
