"""Integration checks on the ingested database; skipped when it is down."""
import pytest

from rag import chunking, db

try:
    _conn = db.connect()
except Exception:  # noqa: BLE001
    _conn = None

pytestmark = pytest.mark.skipif(_conn is None, reason="database not up")


def _collections():
    return [r[0] for r in _conn.execute(
        "SELECT DISTINCT collection FROM chunks ORDER BY 1")]


def test_offsets_match_stored_text():
    bad = _conn.execute(
        """SELECT count(*) FROM chunks k JOIN documents d ON d.id = k.doc_id
           WHERE substr(d.body, k.start_char + 1,
                        k.end_char - k.start_char) <> k.text""").fetchone()[0]
    assert bad == 0


def test_every_chunk_embedded():
    assert _conn.execute(
        "SELECT count(*) FROM chunks WHERE embedding IS NULL").fetchone()[0] \
        == 0


@pytest.mark.parametrize("coll", _collections() if _conn else [])
def test_chunk_count_matches_chunker(coll):
    strategy = coll.split("/")[1].split("+")[0]
    corpus = coll.split("/")[0]
    bodies = [r[0] for r in _conn.execute(
        "SELECT body FROM documents WHERE corpus = %s", (corpus,))]
    expected = sum(len(chunking.chunk(b, strategy)) for b in bodies)
    got = _conn.execute("SELECT count(*) FROM chunks WHERE collection = %s",
                        (coll,)).fetchone()[0]
    assert got == expected
