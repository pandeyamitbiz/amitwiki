from paper_import import build, px, sizes, to_sql

S = {s["slug"]: s for s in sizes()}


def pixels(slug, dpi):
    return px(S[slug]["w_mm"], dpi), px(S[slug]["h_mm"], dpi)


# The Dart tests use the same sizes and answers.
def test_known_pixel_sizes():
    assert pixels("a4", 300) == (2480, 3508)
    assert pixels("a4", 72) == (595, 842)
    assert pixels("letter", 300) == (2550, 3300)
    assert pixels("no-10-envelope", 300) == (1238, 2850)  # 1237.5 rounds up


def test_each_a_size_is_half_the_one_before():
    for n in range(1, 11):
        big, small = S[f"a{n - 1}"], S[f"a{n}"]
        assert small["h_mm"] == big["w_mm"] and small["w_mm"] == big["h_mm"] // 2


def test_build_and_sql():
    d = build()
    slugs = [e["slug"] for e in d["entities"]]
    assert len(slugs) == len(set(slugs)) == 44
    assert all(a != b and a in slugs and b in slugs for a, b, _ in d["links"])
    letter = next(e for e in d["entities"] if e["slug"] == "letter")
    assert "closest metric size is A4, which is 5.9 mm narrower and 17.6 mm taller" in letter["body_md"]
    a7 = next(e for e in d["entities"] if e["slug"] == "a7")
    assert "closest" not in a7["body_md"]  # no US size is near it
    assert not any("'time-zones'" in s or "'city-time'" in s for s in to_sql(d))
