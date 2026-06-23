from loinc_query.models import LoincMapping
from loinc_query.repository import MappingRepository


def _make_repo() -> MappingRepository:
    records = [
        LoincMapping(1, "06001C", "pH", "pH", None, "Pleural fluid",
                     "2750-8", "pH", "LsCnc", "Pt", "Plr fld", "SemiQn", None),
        LoincMapping(2, "06001C", "pH", "酸鹼度反應", None, "Urine",
                     "50560-2", "pH", "LsCnc", "Pt", "Urine", "SemiQn", "Test strip"),
        LoincMapping(3, "06002C", "Sp.gr", "Leukocytes", None, "Urine",
                     "53316-6", "Leukocytes", "PrThr", "Pt", "Urine", "Ord", "Automated"),
    ]
    return MappingRepository(records)


def test_by_nhi_returns_all_loinc_for_code():
    repo = _make_repo()
    hits = repo.by_nhi("06001c")          # 不分大小寫
    assert {h.loinc_code for h in hits} == {"2750-8", "50560-2"}


def test_by_loinc_reverse_lookup():
    repo = _make_repo()
    assert repo.by_loinc("53316-6")[0].nhi_code == "06002C"


def test_search_matches_component_and_name():
    repo = _make_repo()
    assert len(repo.search("leuko")) == 1
    assert len(repo.search("pH")) == 2


def test_loinc_long_name_skips_missing_axes():
    m = LoincMapping(1, "X", "n", None, None, None, "2750-8",
                     "pH", "LsCnc", "Pt", "Plr fld", "SemiQn", None)
    assert m.loinc_long_name == "pH:LsCnc:Pt:Plr fld:SemiQn"


def test_stats_counts_unique_codes():
    s = _make_repo().stats()
    assert s["nhi_codes"] == 2
    assert s["loinc_codes"] == 3
