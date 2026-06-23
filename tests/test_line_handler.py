from loinc_query.line import handler
from loinc_query.models import LoincMapping
from loinc_query.repository import MappingRepository


def _repo() -> MappingRepository:
    records = [
        LoincMapping(1, "06001C", "pH", "pH", None, "Pleural fluid",
                     "2750-8", "pH", "LsCnc", "Pt", "Plr fld", "SemiQn", None),
        LoincMapping(2, "06004C", "Urine sugar", "Glucose", None, "Urine",
                     "53328-1", "Glucose", "MCnc", "Pt", "Urine", "SemiQn", "Test strip"),
    ]
    return MappingRepository(records)


def _text(messages):
    return messages[0]["text"]


def test_routes_nhi_code():
    msgs = handler.build_messages("06001c", _repo())   # 小寫也應命中
    assert "2750-8" in _text(msgs)


def test_routes_loinc_code():
    msgs = handler.build_messages("53328-1", _repo())
    assert "06004C" in _text(msgs)


def test_routes_keyword_search():
    msgs = handler.build_messages("glucose", _repo())
    assert "53328-1" in _text(msgs)


def test_empty_input_returns_hint():
    msgs = handler.build_messages("   ", _repo())
    assert "請輸入" in _text(msgs)


def test_no_match_message():
    msgs = handler.build_messages("99999Z", _repo())
    assert "查無" in _text(msgs)
