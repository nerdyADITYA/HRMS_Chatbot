import pytest
from app.document_loader.loaders import load_txt, load_html, load_csv


def test_txt_loader():
    text_data = b"Company Leave Policy\nCasual Leave: 12 days per year."
    raw_chunks, pages = load_txt(text_data)
    assert pages == 1
    assert len(raw_chunks) == 1
    assert "Casual Leave: 12 days" in raw_chunks[0].text


def test_html_loader():
    html_data = b"<html><body><h1>Payroll Rules</h1><p>PF deduction is 12%.</p></body></html>"
    raw_chunks, pages = load_html(html_data)
    assert pages == 1
    assert "Payroll Rules" in raw_chunks[0].text
    assert "PF deduction is 12%" in raw_chunks[0].text


def test_csv_loader():
    csv_data = b"Department,MaxLeaves\nHR,15\nEngineering,18"
    raw_chunks, pages = load_csv(csv_data)
    assert pages == 1
    assert "Engineering" in raw_chunks[0].text
