"""Sections -> Chunks of up to ~450 words with overlap, never crossing a page.

Why words, not tokens: no tokenizer dependency at runtime. Measured on our corpus
(o200k_base): Vietnamese ~ 1.41 tokens/word, so
    max_words=450 ~ 635 tokens   (plan: 500-800)
    overlap=55    ~  80 tokens   (plan: ~80)

Page boundaries are never crossed: a chunk maps to ONE page, otherwise the citation
"trang 4" could point at text that is really on page 5.
Short neighbouring sections on the same page are merged (merge_small_sections=True):
our docs have many tiny sub-sections (4.1, 4.2 ...); without merging the median chunk was
~90 tokens, too little context for the LLM and a waste of top-5 slots. A merged chunk is
labelled with its first section; every heading stays inside the text.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from rag_core.ingest.loaders import Section

_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")


@dataclass(frozen=True)
class Chunk:
    index: int  # 0..n-1 within the document
    content: str  # exact text shown to the user and cited
    page: int | None
    section: str | None

    def embed_text(self, title: str) -> str:
        """What we embed: document title + section give context to short chunks
        ("14 ngày" alone does not say it is about annual leave)."""
        head = " | ".join(x for x in (title, self.section) if x)
        return f"{head}\n{self.content}" if head else self.content


def chunk_sections(
    sections: Iterable[Section],
    max_words: int = 450,
    overlap_words: int = 55,
    min_words: int = 40,
    merge_small_sections: bool = True,
) -> list[Chunk]:
    if not 0 <= overlap_words < max_words:
        raise ValueError("need 0 <= overlap_words < max_words")
    secs = [s for s in sections if s.text.strip() != (s.section or "").strip()]
    if merge_small_sections:
        secs = _merge_neighbours(secs, max_words)
    chunks: list[Chunk] = []
    for sec in secs:
        for text in _pack(sec.text, max_words, overlap_words, min_words):
            chunks.append(Chunk(len(chunks), text, sec.page, sec.section))
    return chunks


def _merge_neighbours(sections: list[Section], max_words: int) -> list[Section]:
    """Glue consecutive sections of the same page while the total stays <= max_words."""
    merged: list[Section] = []
    for sec in sections:
        prev = merged[-1] if merged else None
        if (
            prev is not None
            and prev.page == sec.page
            and len(prev.text.split()) + len(sec.text.split()) <= max_words
        ):
            merged[-1] = Section(prev.text + "\n" + sec.text, page=prev.page, section=prev.section)
        else:
            merged.append(sec)
    return merged


def _pack(text: str, max_words: int, overlap: int, min_words: int) -> list[str]:
    """Greedy: add paragraphs (or sentences, or word windows for huge ones) until full."""
    units = [u for para in re.split(r"\n\s*\n|\n", text) for u in _units(para, max_words)]
    out: list[list[str]] = []
    cur: list[str] = []
    for unit in units:
        words = unit.split()
        if cur and len(cur) + len(words) > max_words:
            out.append(cur)
            cur = cur[-overlap:] if overlap else []  # overlap: repeat the tail
        cur = cur + words
    if cur:
        # tiny tail that is only overlap + a few words -> glue to previous chunk
        if out and len(cur) - min(overlap, len(out[-1])) < min_words:
            tail = cur[min(overlap, len(out[-1])) :]
            out[-1] = out[-1] + tail
        else:
            out.append(cur)
    return [" ".join(ws) for ws in out if ws]


def _units(para: str, max_words: int) -> list[str]:
    """A paragraph, or its sentences if too long, or fixed word windows as last resort."""
    para = para.strip()
    if not para:
        return []
    if len(para.split()) <= max_words:
        return [para]
    pieces: list[str] = []
    for sent in _SENTENCE_END.split(para):
        ws = sent.split()
        if len(ws) <= max_words:
            pieces.append(sent)
        else:
            pieces.extend(" ".join(ws[i : i + max_words]) for i in range(0, len(ws), max_words))
    return pieces
