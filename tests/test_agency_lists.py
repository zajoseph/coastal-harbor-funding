"""Offline test for harborfund.ingest.agency_lists (synthetic tables)."""

import pandas as pd

from harborfund.ingest import agency_lists as al


def test_big_awards_prefers_subawards_and_skips_unlocated():
    fac = pd.DataFrame(
        {
            "award_id": ["P1", "P2", "P3"],
            "fy": ["2020", "2015", "2019"],
            "tier": ["2", "", "1"],
            "state": ["WA", "OR", "CA"],
            "facility": ["Marina A", "Dock B", "Inland C"],
            "county_fips": ["53035", "41011", ""],
            "source": ["usaspending_description"] * 3,
            "notes": [""] * 3,
        }
    )
    primes = pd.DataFrame(
        {
            "aln": ["15.622"] * 3,
            "award_id_fain": ["P1", "P2", "P3"],
            "total_obligated_amount": ["100", "-5", "50"],
        }
    )
    subs = pd.DataFrame(
        {
            "aln": ["15.622"],
            "in_scope": ["True"],
            "prime_award_fain": ["P1"],
            "subaward_number": ["S1"],
            "subaward_sam_report_id": ["R1"],
            "program_id": ["fws_big"],
            "fy": ["2020"],
            "subaward_amount_nominal": ["90"],
            "subaward_amount": ["90"],
            "subawardee_name": ["PORT A"],
            "subawardee_uei": ["UEIA00000001"],
            "subawardee_duns": [""],
            "recipient_state": ["WA"],
            "recipient_county_geoid": ["53035"],
            "pop_state": ["WA"],
            "pop_county_geoid": ["53035"],
            "subaward_primary_place_of_performance_city_name": ["X"],
            "subaward_description": ["d"],
            "harbor_kw_flag": ["True"],
            "earmark_candidate_year": ["False"],
            "geo_match_basis": ["recipient"],
            "subaward_action_date": ["2020-01-01"],
        }
    )
    b = al.big_awards(fac, primes, subs)
    assert b["award_source"].tolist() == ["agency_list_sub", "agency_list"]
    assert b["harbor_kw_flag"].all()
    assert b.loc[b["award_source"] == "agency_list", "amount_incomplete"].item()


def test_big_awards_uses_fws_amount_when_usaspending_has_none():
    fac = pd.DataFrame(
        {
            "award_id": ["P9", "FWS-T2-2010-CA-X"],
            "fy": ["2011", "2010"],
            "tier": ["2", "2"],
            "state": ["CA", "CA"],
            "facility": ["Dock Y", "Dock X"],
            "county_fips": ["06111", "06111"],
            "fws_amount_nominal": ["500", "700"],
            "source": ["fws_list"] * 2,
            "notes": [""] * 2,
        }
    )
    primes = pd.DataFrame(
        {"aln": ["15.622"], "award_id_fain": ["P9"], "total_obligated_amount": ["-3"]}
    )
    subs = pd.DataFrame(columns=["aln", "in_scope", "prime_award_fain"])
    b = al.big_awards(fac, primes, subs).set_index("award_id")
    assert b.loc["P9", "amount_nominal"] == 500
    assert b.loc["FWS-T2-2010-CA-X", "amount_basis"] == "fws_list"
    assert not b["amount_incomplete"].any()
