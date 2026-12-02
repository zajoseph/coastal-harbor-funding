"""Offline tests for harborfund.ingest.usaspending (no network, synthetic files)."""

import json

import pandas as pd
import pytest

from harborfund import config
from harborfund.ingest import usaspending as us


@pytest.fixture
def cfg():
    return us.load_config()


@pytest.fixture
def inv():
    rows = [
        {
            "program_id": "pidp",
            "fy_start": "2019",
            "harbor_relevance_filter": "all (port program); split later",
        },
        {
            "program_id": "pidp_cpf",
            "fy_start": "2024",
            "harbor_relevance_filter": "all (port program)",
        },
        {
            "program_id": "bric",
            "fy_start": "2020",
            "harbor_relevance_filter": "crosswalk, or keyword regex (harbor|port|marina|dredg); counties",
        },
        {
            "program_id": "pdm_cpf",
            "fy_start": "2022",
            "harbor_relevance_filter": "keyword regex (harbor|seawall)",
        },
        {
            "program_id": "eda_public_works",
            "fy_start": "2010",
            "harbor_relevance_filter": "recipient in crosswalk, or keyword regex (harbor|port|wharf)",
        },
    ]
    return pd.DataFrame(rows).set_index("program_id", drop=False)


def test_config_downloads(cfg):
    names = [d["aln"] for d in cfg["downloads"]]
    assert names == ["20.823", "11.300", "11.307", "97.047"]


def test_window_and_filters(cfg, inv):
    bric = next(d for d in cfg["downloads"] if d["aln"] == "97.047")
    assert us.download_window(bric, cfg, inv) == (2020, 2026)
    eda = next(d for d in cfg["downloads"] if d["aln"] == "11.300")
    assert us.download_window(eda, cfg, inv) == (2010, 2026)
    f = us.build_filters("97.047", 2020, 2026, ["02"])
    assert f["time_period"] == [{"start_date": "2019-10-01", "end_date": "2026-09-30"}]
    assert f["program_numbers"] == ["97.047"]
    plan = us.request_plan(f)
    assert plan["primary"][0][1] == us.SEARCH_ENDPOINT
    assert set(plan["primary"][0][2]["spending_level"]) == {"awards", "transactions", "subawards"}


def test_harbor_regex(inv):
    assert us.harbor_regex(inv, "pidp") is None
    assert us.harbor_regex(inv, "bric") == "harbor|port|marina|dredg"
    assert us.harbor_regex(inv, "unknown") == ""


def test_norm_county_geoid():
    c = pd.Series(["041", "06041", "", "41"], dtype="str")
    s = pd.Series(["06", "06", "06", "53"], dtype="str")
    assert us.norm_county_geoid(c, s).tolist() == ["06041", "06041", "", "53041"]


def test_zcta_to_county():
    z = pd.DataFrame(
        {
            "GEOID_ZCTA5_20": ["95531", "95531", "98101"],
            "GEOID_COUNTY_20": ["06015", "06023", "53033"],
            "AREALAND_PART": ["900", "100", "50"],
        }
    )
    out = us.zcta_to_county(z).set_index("zip5")
    assert out.at["95531", "county_geoid"] == "06015"
    assert bool(out.at["95531", "zcta_multi_county"]) is True
    assert bool(out.at["98101", "zcta_multi_county"]) is False


def test_classify_97047(inv):
    df = pd.DataFrame(index=range(5))
    fy = pd.Series([2022, 2024, 2023, 2021, 2023], dtype="Int64")
    text = pd.Series(
        [
            "BRIC harbor seawall project",
            "EMERGENCY MANAGEMENT PERFORMANCE GRANTS",  # mislabeled PDM earmark
            "BRIC: BUILDING RESILIENT INFRASTRUCTURE",  # PDM earmark described as BRIC
            "PRE-DISASTER MITIGATION",
            "support for transportation opportunity",
        ]
    )
    fain = pd.Series(
        [
            "EMS-2020-BR-131-0006",
            "EMS-2022-PD-0001",
            "EMF-2023-PD-0004",
            "EMS-2021-PC-0002",
            "EMS-2021-BR-028",
        ]
    )
    c = us.classify(df, "97.047", fy, text, inv, fain=fain)
    assert c["program_id"].tolist() == ["bric", "pdm_cpf", "pdm_cpf", "pdm_competitive", "bric"]
    assert c["earmark_flag"].tolist() == [False, True, True, False, False]
    assert c["fema_round_fy"].tolist() == [2020, 2022, 2023, 2021, 2021]
    assert c.loc[0, "harbor_kw_flag"]
    assert not c.loc[4, "harbor_kw_flag"]  # 'port' inside other words does not count


def test_whole_words():
    rx = us.whole_words("harbor|port|dredg")
    t = pd.Series(
        ["Port of Newport", "ports and docks", "dredging", "support", "transportation", "harbors"]
    )
    assert us.text_flag(t, rx).tolist() == [True, True, True, False, False, True]


def test_marad_fon_family():
    f = pd.Series(
        [
            "MA-PID-22-001",
            "MAPID22001",
            "MA PID-22 001",
            "693JF7-20-BAA-0001",
            "DTOS59-19-RA-BUILD",
            "",
        ]
    )
    assert us.marad_fon_family(f).tolist() == [
        "MA-PID-22",
        "MA-PID-22",
        "MA-PID-22",
        "MARAD BAA 2020",
        "DOT BUILD",
        "blank",
    ]


def test_classify_20823(inv):
    df = pd.DataFrame(index=range(2))
    fy = pd.Series([2024, 2022], dtype="Int64")
    text = pd.Series(["Community Project Funding: dock repair", "Port of Newport terminal"])
    c = us.classify(df, "20.823", fy, text, inv, fon=pd.Series(["MA-PID-23-001", "MAPID21001"]))
    assert c["program_id"].tolist() == ["pidp_cpf", "pidp"]
    assert c["fon_family"].tolist() == ["MA-PID-23", "MA-PID-21"]
    assert c["harbor_kw_flag"].all()
    assert c["earmark_candidate_year"].tolist() == [True, False]


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)


def test_process_end_to_end(tmp_path, monkeypatch, cfg):
    raw = tmp_path / "raw"
    proc = tmp_path / "processed"
    monkeypatch.setattr(config, "RAW_DIR", raw)
    monkeypatch.setattr(config, "PROCESSED_DIR", proc)
    date = "2026-11-18"
    d = raw / "usaspending" / date / "aln_97.047" / "x"
    _write(
        d / "Assistance_PrimeAwardSummaries_1.csv",
        [
            {
                "assistance_award_unique_key": "A1",
                "award_id_fain": "EMF-2020-BR-001-0001",
                "cfda_numbers_and_titles": "97.047: BRIC",
                "award_base_action_date": "2021-03-01",
                "award_base_action_date_fiscal_year": "2021",
                "total_obligated_amount": "1000000",
                "recipient_uei": "UEI1",
                "recipient_name": "CALIFORNIA GOVERNOR'S OFFICE OF EMERGENCY SERVICES",
                "recipient_state_code": "CA",
                "prime_award_summary_recipient_state_fips_code": "06",
                "prime_award_summary_recipient_county_fips_code": "067",
                "prime_award_summary_place_of_performance_state_fips_code": "06",
                "prime_award_summary_place_of_performance_county_fips_code": "",
                "business_types_description": "State Government",
                "prime_award_base_transaction_description": "BRIC FY2020 award",
            },
            {
                "assistance_award_unique_key": "A2",
                "cfda_numbers_and_titles": "97.047: BRIC",
                "award_base_action_date": "2021-03-01",
                "award_base_action_date_fiscal_year": "2021",
                "total_obligated_amount": "5",
                "recipient_uei": "",
                "recipient_state_code": "TX",
                "prime_award_summary_recipient_state_fips_code": "48",
                "prime_award_summary_recipient_county_fips_code": "201",
                "prime_award_summary_place_of_performance_state_fips_code": "48",
                "prime_award_summary_place_of_performance_county_fips_code": "201",
                "business_types_description": "State Government",
                "prime_award_base_transaction_description": "BRIC",
            },
        ],
    )
    _write(
        d / "Assistance_Subawards_1.csv",
        [
            {
                "prime_award_unique_key": "A1",
                "prime_award_fain": "EMF-2020-BR-001-0001",
                "prime_award_cfda_numbers_and_titles": "97.047: BRIC",
                "subaward_amount": "250000",
                "subaward_action_date": "2022-01-15",
                "subaward_action_date_fiscal_year": "2022",
                "subawardee_uei": "SUB1",
                "subawardee_zip_code": "955311234",
                "subawardee_state_code": "CA",
                "sub_place_of_performance_zip": "95531",
                "sub_place_of_perform_state_code": "CA",
                "subaward_description": "Crescent City harbor seawall",
                "prime_awardee_business_types": "State Government",
            },
        ],
    )
    zdir = raw / "census" / date
    zdir.mkdir(parents=True)
    (zdir / "tab20_zcta520_county20_natl.txt").write_text(
        "OID_ZCTA5_20|GEOID_ZCTA5_20|GEOID_COUNTY_20|AREALAND_PART\n1|95531|06015|900\n"
    )
    cfg = {**cfg, "downloads": [d_ for d_ in cfg["downloads"] if d_["aln"] == "97.047"]}
    log = us.process(cfg, date)
    a = pd.read_csv(proc / "usaspending_pilot" / "prime_awards.csv", dtype=str)
    assert a["assistance_award_unique_key"].tolist() == ["A1"]  # TX award dropped
    assert a.loc[0, "in_scope"] == "True"  # state-level BRIC prime kept
    assert a.loc[0, "in_coastal_county"] == "False"  # Sacramento is not coastal
    assert a.loc[0, "recipient_is_state_gov"] == "True"
    s = pd.read_csv(proc / "usaspending_pilot" / "subawards.csv", dtype=str)
    assert s.loc[0, "recipient_county_geoid"] == "06015"
    assert s.loc[0, "in_coastal_county"] == "True"
    assert s.loc[0, "harbor_kw_flag"] == "True"
    assert log["downloads"]["aln_97.047"]["in_scope_rows"]["subawards"] == 1
    assert (
        json.loads((proc / "usaspending_pilot" / "process_log.json").read_text())["subawards"][
            "rows"
        ]
        == 1
    )


# --- T2.2 competitive config -------------------------------------------------

COMPETITIVE = config.ROOT / "src/harborfund/ingest/usaspending_competitive.toml"


def test_competitive_config_covers_inventory():
    """Every competitive inventory row sourced from USAspending has a download."""
    cfg = us.load_config(COMPETITIVE)
    inv = us.load_inventory()
    want = set(
        inv.loc[
            (inv["channel"] == "competitive")
            & (inv["award_data_source"] == "usaspending_assistance"),
            "program_id",
        ]
    )
    have = {p for d in cfg["downloads"] for p in d["program_ids"]}
    assert want <= have
    assert us.out_subdir(cfg) == "usaspending_competitive"
    assert us.task_id(cfg) == "T2.2"
    assert us.out_subdir(us.load_config()) == "usaspending_pilot"


def test_classify_fon_programs(inv):
    dl = {
        "program_id": "noaa_ocm_resilience",
        "fon_default": "other_11473",
        "fon_review_text": "resilien",
        "fon_programs": {"NOAA-NOS-OCM-2015-2004324": "noaa_ocm_resilience"},
    }
    df = pd.DataFrame(index=range(3))
    fon = pd.Series(["noaa-nos-ocm-2015-2004324", "NOAA-NOS-OCM-2016-9", ""])
    text = pd.Series(["x", "coastal resilience grants", "B-WET"])
    c = us.classify(df, "11.473", pd.Series([2015, 2016, 2017]), text, inv, fon=fon, dl=dl)
    assert c["program_id"].tolist() == ["noaa_ocm_resilience", "other_11473", "other_11473"]
    assert c["fon_review"].tolist() == [False, True, False]


def test_classify_default_program_from_config(inv):
    df = pd.DataFrame(index=range(1))
    c = us.classify(
        df, "20.934", pd.Series([2020]), pd.Series(["x"]), inv, dl={"program_id": "infra"}
    )
    assert c["program_id"].tolist() == ["infra"]


def test_classify_20823_award_id_rounds(inv):
    """Early PIDP rounds identified by MARAD award ID when the FON is loose (T2.2)."""
    fain = pd.Series(["693JF72040022", "693JF72140018", "DTMA1G10007", "693JF72150003"])
    fon = pd.Series(["693JF72040022", "", "", "693JF72150003"])
    text = pd.Series(["berth", "terminal 5", "green trade corridor", "ballast water"])
    df = pd.DataFrame(index=fain.index)
    c = us.classify(df, "20.823", pd.Series([2021] * 4), text, inv, fain=fain, fon=fon)
    assert c["program_id"].tolist() == ["pidp", "pidp", "raise_build_tiger", "other_20823"]
    assert c["program_basis"].tolist()[:2] == ["fain:PIDP FY2019 round", "fain:PIDP FY2020 round"]


def test_state_gov_flag():
    names = pd.Series(
        [
            "PORT OF BELLINGHAM",
            "CITY OF LONG BEACH",
            "PORT DEPARTMENT OF THE CITY OF OAKLAND",
            "OREGON MILITARY DEPARTMENT",
            "CALIFORNIA GOVERNOR'S OFFICE OF EMERGENCY SERVICES",
            "WASHINGTON STATE RECREATION AND CONSERVATION OFFICE",
            "OREGON STATE MARINE BOARD",
            "WASHINGTON STATE UNIVERSITY",
            "DEPARTMENT OF TRANSPORTATION CALIFORNIA",
        ]
    )
    typ = pd.Series([True] * len(names))
    assert us.state_gov_flag(names, typ).tolist() == [
        False,
        False,
        False,
        True,
        True,
        True,
        True,
        False,
        True,
    ]
    assert not us.state_gov_flag(names[3:4], pd.Series([False], index=[3])).any()


def test_apply_record_corrections_guarded():
    import pandas as pd

    from harborfund.ingest import usaspending as us

    raw = pd.DataFrame(
        {
            "award_id_fain": ["A1", "A1", "B2"],
            "transaction_description": ["WRONG TEXT copied", "right text already", "other"],
            "primary_place_of_performance_city_name": ["ABERDEEN", "ABERDEEN", "X"],
        }
    )
    corr = pd.DataFrame(
        {
            "award_id": ["A1", "A1"],
            "field": ["description", "pop_city"],
            "old_value": ["wrong text", "ABERDEEN"],
            "new_value": ["FIXED", "TACOMA"],
        }
    )
    out, log = us.apply_record_corrections(raw, corr, "prime_transactions")
    assert out["transaction_description"].tolist() == ["FIXED", "right text already", "other"]
    assert out["primary_place_of_performance_city_name"].tolist() == ["TACOMA", "TACOMA", "X"]
    assert raw["transaction_description"].iloc[0] == "WRONG TEXT copied"  # input untouched
    d = {x["field"]: x for x in log}
    assert d["description"]["rows_guard_failed"] == 1


def test_harbor_regex_unparenthesised_form():
    import pandas as pd

    from harborfund.ingest import usaspending as us

    inv = pd.DataFrame(
        {"harbor_relevance_filter": ["keep ports; keyword regex: harbor|port|wharf"]},
        index=["raise_build_tiger"],
    )
    assert us.harbor_regex(inv, "raise_build_tiger") == "harbor|port|wharf"
    assert us.harbor_regex(us.load_inventory(), "raise_build_tiger").startswith("harbor|port")
    assert us.harbor_regex(us.load_inventory(), "infra") == ""
