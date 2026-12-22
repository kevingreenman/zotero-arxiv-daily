"""Tests for zotero_arxiv_daily.construct_email: render_email, get_stars, get_block_html."""

import json

import numpy as np

from zotero_arxiv_daily.construct_email import render_papers_json, render_email, get_stars, get_block_html, get_empty_html, format_authors
from tests.canned_responses import make_sample_paper


def test_render_email_with_papers():
    papers = [make_sample_paper(score=7.5, tldr="A great paper.", affiliations=["MIT"])]
    html = render_email(papers)
    assert "Sample Paper Title" in html
    assert "A great paper." in html
    assert "MIT" in html


def test_render_email_empty_list():
    html = render_email([])
    assert "No Papers Today" in html


def test_render_email_author_truncation():
    authors = [f"Author {i}" for i in range(30)]
    paper = make_sample_paper(authors=authors, score=7.0, tldr="ok")
    html = render_email([paper])
    # Default limit of 15: first 13 authors, "...", last 2 authors
    for i in range(13):
        assert f"Author {i}," in html
    assert "..." in html
    assert "Author 28" in html
    assert "Author 29" in html
    # Middle authors should be truncated
    assert "Author 13," not in html
    assert "Author 20" not in html


def test_render_email_no_truncation_at_limit():
    authors = [f"Author {i}" for i in range(15)]
    paper = make_sample_paper(authors=authors, score=7.0, tldr="ok")
    html = render_email([paper])
    assert ", ".join(authors) in html


def test_format_authors_custom_limit():
    authors = [f"A{i}" for i in range(10)]
    assert format_authors(authors, max_authors=5) == "A0, A1, A2, ..., A8, A9"
    assert format_authors(authors, max_authors=10) == ", ".join(authors)
    assert format_authors(authors, max_authors=None) == ", ".join(authors)


def test_render_email_affiliation_truncation():
    affiliations = [f"Uni {i}" for i in range(8)]
    paper = make_sample_paper(affiliations=affiliations, score=7.0, tldr="ok")
    html = render_email([paper])
    assert "Uni 0" in html
    assert "Uni 4" in html
    assert "..." in html
    assert "Uni 7" not in html


def test_render_email_no_affiliations():
    paper = make_sample_paper(affiliations=None, score=7.0, tldr="ok")
    html = render_email([paper])
    assert "Unknown Affiliation" in html


def test_get_stars_low_score():
    assert get_stars(5.0) == ""
    assert get_stars(6.0) == ""


def test_get_stars_high_score():
    stars = get_stars(8.0)
    assert stars.count("full-star") == 5


def test_get_stars_mid_score():
    stars = get_stars(7.0)
    assert "star" in stars
    assert stars.count("full-star") + stars.count("half-star") > 0


def test_get_block_html_contains_all_fields():
    html = get_block_html("Title", "Auth", "3.5", "Summary", "http://pdf.url", "MIT")
    assert "Title" in html
    assert "Auth" in html
    assert "3.5" in html
    assert "Summary" in html
    assert "http://pdf.url" in html
    assert "MIT" in html


def test_get_empty_html():
    html = get_empty_html()
    assert "No Papers Today" in html


def test_add_to_zotero_button_rendered():
    paper = make_sample_paper(score=7.0, tldr="ok", doi="10.48550/arXiv.2026.00001")
    html = render_email([paper], add_to_zotero_page_url="https://example.github.io/add-to-zotero.html")
    assert "Add to Zotero" in html
    assert "https://example.github.io/add-to-zotero.html?doi=10.48550%2FarXiv.2026.00001" in html


def test_add_to_zotero_button_absent_without_page_url():
    paper = make_sample_paper(score=7.0, tldr="ok", doi="10.48550/arXiv.2026.00001")
    html = render_email([paper])
    assert "Add to Zotero" not in html


def test_add_to_zotero_button_absent_without_doi():
    paper = make_sample_paper(score=7.0, tldr="ok", doi=None)
    html = render_email([paper], add_to_zotero_page_url="https://example.github.io/add-to-zotero.html")
    assert "Add to Zotero" not in html


def test_render_papers_json():
    papers = [
        make_sample_paper(title="First", score=np.float64(7.5), tldr="A great paper.", affiliations=["MIT"], doi="10.1000/xyz"),
        make_sample_paper(title="Second", score=None, tldr=None, affiliations=None),
    ]
    payload = json.loads(render_papers_json(papers))

    assert payload["schema_version"] == 1
    assert payload["generated_at"].endswith("Z")
    assert [p["title"] for p in payload["papers"]] == ["First", "Second"]

    first, second = payload["papers"]
    assert set(first) == {"source", "title", "authors", "abstract", "url", "pdf_url", "doi", "tldr", "affiliations", "score"}
    assert first["score"] == 7.5
    assert first["tldr"] == "A great paper."
    assert first["affiliations"] == ["MIT"]
    assert first["doi"] == "10.1000/xyz"
    assert first["authors"] == papers[0].authors
    assert second["score"] is None
    assert second["tldr"] is None
    assert second["affiliations"] is None


def test_render_papers_json_omits_tldr_when_llm_failed():
    paper = make_sample_paper(score=1.0)
    paper.tldr = paper.abstract
    paper.tldr_error = "model not found"
    payload = json.loads(render_papers_json([paper]))
    assert payload["papers"][0]["tldr"] is None


def test_render_papers_json_empty_list():
    assert json.loads(render_papers_json([]))["papers"] == []
