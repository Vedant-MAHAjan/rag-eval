import pytest

from rag import chunking
from rag.labels import covers, find_span

BODY = (
    "Market Update\n\n"
    "Stocks rose on Monday. The Nasdaq gained 2%. Analysts were surprised.\n\n"
    "Tech shares led the rally, with Apple up 3% and Microsoft up 1.5%. "
    "\u201cIt was a strong day,\u201d one trader said. Volumes were light.\n\n"
    "What comes next\n\n"
    "The Fed meets on Wednesday. Rates are expected to hold."
)


@pytest.mark.parametrize("strategy", list(chunking.STRATEGIES))
def test_offsets_round_trip(strategy):
    for c in chunking.chunk(BODY, strategy):
        assert 0 <= c.ctx_start <= c.start < c.end <= c.ctx_end <= len(BODY)
        assert c.text(BODY) == BODY[c.start:c.end]
        assert c.text(BODY) == c.text(BODY).strip()


@pytest.mark.parametrize("strategy", list(chunking.STRATEGIES))
def test_every_word_is_covered(strategy):
    chunks = chunking.chunk(BODY, strategy)
    covered = set()
    for c in chunks:
        covered.update(range(c.ctx_start, c.ctx_end))
    for i, ch in enumerate(BODY):
        if not ch.isspace():
            # Headings are carried as metadata by structure-aware chunks.
            if strategy == "structure" and (
                    BODY.find("Market Update") <= i < 13
                    or BODY.find("What comes next") <= i
                    < BODY.find("What comes next") + 15):
                continue
            assert i in covered, (strategy, i, ch)


def test_fixed_size_overlap_and_count():
    body = " ".join(f"w{i}" for i in range(500))
    chunks = chunking.fixed_size(body, size=200, overlap=40)
    # steps of 160 words: starts 0,160,320 -> last window reaches 500
    assert len(chunks) == 3
    assert chunks[0].text(body).split()[-40:] == \
        chunks[1].text(body).split()[:40]
    assert chunks[-1].text(body).endswith("w499")


def test_fixed_size_rejects_bad_overlap():
    with pytest.raises(ValueError):
        chunking.fixed_size("a b c", size=10, overlap=10)


def test_sentence_window_context():
    chunks = chunking.sentence_window(BODY, window=1)
    texts = [c.text(BODY) for c in chunks]
    assert "The Nasdaq gained 2%." in texts
    i = texts.index("The Nasdaq gained 2%.")
    ctx = chunks[i].context(BODY)
    assert ctx.startswith("Stocks rose") or "Stocks rose" in ctx
    assert ctx.endswith("Analysts were surprised.")


def test_sentence_split_keeps_closing_quote():
    spans = chunking.sentences(BODY)
    texts = [BODY[s:e] for s, e in spans]
    assert any(t.startswith("\u201cIt was a strong day") for t in texts)


def test_structure_aware_headings_and_boundaries():
    chunks = chunking.structure_aware(BODY, max_words=200)
    assert [c.heading for c in chunks] == ["Market Update", "What comes next"]
    assert "Fed" not in chunks[0].text(BODY)


def test_structure_aware_splits_long_paragraph():
    para = " ".join(f"Sentence number {i} is here." for i in range(100))
    chunks = chunking.structure_aware(para, max_words=50)
    assert len(chunks) > 1
    assert all(len(c.text(para).split()) <= 50 for c in chunks)
    assert all(c.text(para).endswith(".") for c in chunks)


def test_index_text_prefix():
    t = chunking.index_text("body", "Title", "The Verge", "Heading")
    assert t == "Title (The Verge) | Heading\nbody"
    assert chunking.index_text("body", "T", None, None, prefix=False) == \
        "body"


def test_find_span_whitespace_tolerant():
    body = "Alpha beta\n gamma delta."
    assert find_span(body, "beta gamma") == (6, 17)
    assert find_span(body, "missing words") is None


def test_covers_threshold():
    fact = (100, 200)
    assert covers((50, 150), fact)        # exactly 50%
    assert not covers((50, 149), fact)
    assert covers((0, 1000), fact)
    assert not covers((300, 400), fact)
