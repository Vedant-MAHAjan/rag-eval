import datetime as dt

from rag.pipeline import round_robin
from rag.query_meta import MetaParser, aliases, near
from rag.retrieve import Passage

SOURCES = ["The Verge", "TechCrunch", "FOX News - Lifestyle",
           "FOX News - Health", "The Independent - Sports",
           "Cnbc | World Business News Leader"]


def test_aliases_short_names():
    a = aliases(SOURCES)
    assert a["fox news"] == {"FOX News - Lifestyle", "FOX News - Health"}
    assert a["cnbc"] == {"Cnbc | World Business News Leader"}
    assert a["the independent"] == {"The Independent - Sports"}


def test_parse_outlets_in_order_and_dates():
    m = MetaParser(SOURCES).parse(
        "Did TechCrunch on October 7, 2023 and The Verge (and CNBC) "
        "agree after TechCrunch reported it?")
    assert m.groups == [{"TechCrunch"}, {"The Verge"},
                        {"Cnbc | World Business News Leader"}]
    assert m.dates == [dt.date(2023, 10, 7)]


def test_parse_ignores_word_fragments_and_bad_dates():
    m = MetaParser(SOURCES).parse("The Vergeland report, February 30, 2023")
    assert m.outlets == [] and m.dates == []


def test_near_window():
    assert near("2023-10-09", [dt.date(2023, 10, 7)])
    assert not near("2023-10-10", [dt.date(2023, 10, 7)])
    assert not near(None, [dt.date(2023, 10, 7)])


def _p(i):
    return Passage(i, "d", "", None, None, 0, 1, 1, "")


def test_round_robin_interleaves_and_dedupes():
    out = round_robin([[_p(1), _p(2), _p(3)], [_p(2), _p(9)]])
    assert [p.chunk_id for p in out] == [1, 2, 9, 3]
    assert round_robin([[_p(5)]])[0].chunk_id == 5
