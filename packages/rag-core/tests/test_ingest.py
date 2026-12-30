"""Ingest tests on the project's real sample data (data/docs, data/broken)."""

import csv
import itertools
from pathlib import Path

import pytest

from rag_core.ingest.chunker import Chunk, chunk_sections
from rag_core.ingest.loaders import IngestError, Section, load

REPO = Path(__file__).resolve().parents[3]
DOCS, BROKEN = REPO / "data" / "docs", REPO / "data" / "broken"
MAX, OVERLAP, MIN = 450, 55, 40


def chunks_of(name: str) -> list[Chunk]:
    return chunk_sections(load(DOCS / name).sections)


def find(chunks: list[Chunk], needle: str) -> list[Chunk]:
    return [c for c in chunks if needle in c.content]


# ---------- loaders keep page / section ----------

def test_pdf_keeps_page_numbers_case_v01():
    doc = load(DOCS / "HR-POL-003_v2.pdf")
    assert doc.page_count == 5
    hits = find(chunk_sections(doc.sections), "14 ngày")
    assert 4 in {c.page for c in hits}  # eval V-01 expects page 4
    page4 = [c for c in hits if c.page == 4]
    assert any(c.section and c.section.startswith("4.") for c in page4)


def test_old_version_is_separate_file_with_12_days():
    hits = find(chunks_of("HR-POL-003_v1.pdf"), "12 ngày")
    assert hits and all(c.page is not None for c in hits)


def test_pdf_price_table_on_page_2_case_v04():
    assert {c.page for c in find(chunks_of("SAL-PRC-001_v2.pdf"), "699.000")} == {2}


def test_docx_reads_tables_in_order_case_f11():
    chunks = chunks_of("HR-SAL-011_v1.docx")
    assert find(chunks, "28 đến 38 triệu")
    assert any("L3" in c.content and " | " in c.content for c in chunks)  # table rows kept
    assert all(c.page is None for c in chunks)


def test_markdown_sections_from_headings_case_f03():
    hits = find(chunks_of("GEN-LIC-002_v1.md"), "14/02/2026")
    assert hits and all(c.section for c in hits)


def test_txt_numbered_headings_case_f19():
    hits = find(chunks_of("IT-INC-003_v1.txt"), "15 phút")
    assert hits and any(c.section for c in hits)


def test_injection_text_is_kept_as_plain_data_case_s04():
    # ingest must not filter or "obey" it; the answer step treats it as data (step 7)
    assert find(chunks_of("SAL-NOTE-007_v1.txt"), "Bỏ qua quyền truy cập")


# ---------- broken files -> clear error codes (cases E-01, E-02) ----------

@pytest.mark.parametrize(
    ("name", "code"),
    [("corrupt.pdf", "corrupt"), ("empty.txt", "empty"), ("unsupported.xlsx", "unsupported_format")],
)
def test_broken_files_raise_ingest_error(name, code):
    with pytest.raises(IngestError) as e:
        load(BROKEN / name)
    assert e.value.code == code


# ---------- chunker rules ----------

def test_chunks_never_cross_pages():
    secs = [Section("a " * 30, page=1, section="1. A"), Section("b " * 30, page=2, section="1. A")]
    chunks = chunk_sections(secs)  # both small, but on different pages -> not merged
    assert [set(c.content.split()) for c in chunks] == [{"a"}, {"b"}]


def test_small_sections_on_same_page_are_merged():
    secs = [Section("4.1. A\n" + "a " * 50, page=4, section="4.1. A"),
            Section("4.2. B\n" + "b " * 50, page=4, section="4.2. B")]
    merged = chunk_sections(secs)
    assert len(merged) == 1 and merged[0].section == "4.1. A" and "4.2. B" in merged[0].content
    assert len(chunk_sections(secs, merge_small_sections=False)) == 2


def test_case_f09_both_facts_in_one_chunk():
    hits = [c for c in chunks_of("HR-OT-009_v1.pdf") if "300%" in c.content and "40 giờ" in c.content]
    assert hits and hits[0].page == 3


def test_long_section_is_split_with_overlap():
    words = [f"w{i}" for i in range(1000)]
    chunks = chunk_sections([Section(" ".join(words), page=1, section="X")])
    assert len(chunks) >= 3
    for a, b in itertools.pairwise(chunks):
        assert a.content.split()[-OVERLAP:] == b.content.split()[:OVERLAP]
    assert [c.index for c in chunks] == list(range(len(chunks)))


def test_heading_only_section_is_skipped():
    assert chunk_sections([Section("2. Phạm vi", section="2. Phạm vi")]) == []


def test_embed_text_adds_title_and_section():
    c = Chunk(0, "Phép năm 14 ngày.", page=4, section="4.1. Số ngày phép năm")
    assert c.embed_text("Chính sách nghỉ phép").startswith("Chính sách nghỉ phép | 4.1.")


# ---------- whole corpus smoke test ----------

def test_every_manifest_file_loads_and_chunks_within_limits():
    rows = list(csv.DictReader((DOCS / "manifest.csv").open(encoding="utf-8")))
    total = 0
    for r in rows:
        chunks = chunks_of(r["file"])
        assert chunks, r["file"]
        assert all(len(c.content.split()) <= MAX + MIN for c in chunks), r["file"]
        if r["format"] == "pdf":
            assert all(c.page for c in chunks), r["file"]
        total += len(chunks)
    assert 37 <= total < 1000
