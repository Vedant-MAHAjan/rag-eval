from rag import answers, generate


def test_parse_answer_and_citations():
    t = ("Answer: Sam Bankman-Fried\n"
         "Explanation: He faced trial [1][3]. Prosecutors cited fraud [2]. "
         "Bogus cite [9].")
    p = generate.parse(t, k=3)
    assert p.answer == "Sam Bankman-Fried" and not p.abstained
    assert [c.cites for c in p.claims] == [[1, 3], [2], []]
    assert p.cited == [1, 3, 2] and p.bad_cites == 1
    assert p.claims[0].text == "He faced trial."


def test_parse_abstention_and_markdown():
    p = generate.parse("**Answer:** Insufficient information.\n"
                       "**Explanation:** Nothing on Egypt.", k=8)
    assert p.abstained and p.cited == []


def test_parse_without_format():
    p = generate.parse("Yes, both did.", k=2)
    assert p.answer == "Yes, both did."


def test_answer_rules():
    assert answers.correct("Yes", "Yes")
    assert answers.correct("yes, both reported it", "Yes")
    assert not answers.correct("No", "yes")
    assert answers.correct("It was Sam Bankman-Fried.", "Sam Bankman-Fried")
    assert not answers.correct("SBF", "Sam Bankman-Fried")
    assert not answers.correct("", "Google")
    assert answers.exact("The Google", "google")
