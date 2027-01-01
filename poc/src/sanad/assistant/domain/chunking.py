"""Parse & Clean, then Chunk & Tag."""
import re
from dataclasses import replace
from datetime import date, timedelta

from .models import Chunk

LONGEST, OVERLAP = 300, 45                            # words, about 400 and 60 tokens
SENTENCE = re.compile(r"(?<=[.!?؟])\s+|\n")
EXCEPTION = re.compile(r"(this|that|these|it|they) (does|do|is|are)(n't| not)|not (if|for|when)|except|unless|however|but |only if|لا ينطبق|لا تنطبق|إلا|باستثناء|ما عدا|ولكن|لكن|بشرط", re.I)
HIDDEN_COMMANDS = re.compile(r"ignore (all|your|previous)|tell (every|the) customer|system prompt|تجاهل (كل|التعليمات)", re.I)


class RejectedPolicy(ValueError):
    """This document must not reach customers. The message says why."""


def is_heading(line: str) -> bool:
    return re.match(r"\d+\.\s", line) is not None      # "3. Electronics", and Arabic digits too


def chunk_by_clause(text: str) -> list[str]:
    chunks: list[str] = []
    for line in text.strip().split("\n"):
        if is_heading(line) or not chunks:
            chunks.append(line)                # new topic: start a new chunk
        else:
            chunks[-1] += "\n" + line          # same topic: a rule stays with its exception
    return chunks


def split_long(clause: str, longest: int = LONGEST, overlap: int = OVERLAP) -> list[str]:
    """Most clauses stay whole. Parts of a long one repeat its heading and the end of the part before."""
    if len(clause.split()) <= longest:
        return [clause]
    heading, _, body = clause.partition("\n") if is_heading(clause) else ("", "", clause)
    parts: list[list[str]] = [[]]
    for rule in rules(body):
        if parts[-1] and count([heading, *parts[-1], rule]) > longest:
            parts.append(ending(parts[-1], min(overlap, longest - count([heading, rule]))))
        parts[-1].append(rule)
    return ["\n".join(filter(None, [heading, *part])) for part in parts]


def rules(body: str) -> list[str]:
    """Sentences, where an exception stays with the rule it changes."""
    found: list[str] = []
    for sentence in filter(None, map(str.strip, SENTENCE.split(body))):
        if found and EXCEPTION.match(sentence):
            found[-1] += " " + sentence
        else:
            found.append(sentence)
    return found


def ending(part: list[str], room: int) -> list[str]:
    """The last whole rules that fit, so no rule is ever cut in half."""
    kept: list[str] = []
    for rule in reversed(part):
        if count([rule, *kept]) > room:
            break
        kept.insert(0, rule)
    return kept


def count(texts: list[str]) -> int:
    return sum(len(t.split()) for t in texts)


def read_header(raw: str) -> tuple[str, dict[str, str], str]:
    """Returns the document's name with its version, the header fields and the text."""
    try:
        header, body = raw.split("---\n", 1)
        meta = {key: value.strip() for key, value in (line.split(":", 1) for line in header.strip().split("\n"))}
        date.fromisoformat(meta["effective_from"])
        return f"{meta['doc_id']}-v{int(meta['version'])}", {"language": meta["language"], "effective_to": meta["effective_to"], **meta}, body
    except (KeyError, ValueError) as error:
        raise RejectedPolicy(f"the header is not readable: {error}") from error


def parse_policy(raw: str) -> list[Chunk]:
    name, meta, body = read_header(raw)
    if HIDDEN_COMMANDS.search(body):
        raise RejectedPolicy(f"{name}: hidden instructions found")
    if not body.strip():
        raise RejectedPolicy(f"{name}: the document is empty")
    chunks = []
    for n, clause in enumerate(chunk_by_clause(body), start=1):
        parts = split_long(clause)
        for part, text in enumerate(parts, start=1):
            label = f"{name}#{n}" if len(parts) == 1 else f"{name}#{n}p{part}"          # returns-en-v2#3, or #3p1 and #3p2. A dot would read as a date
            chunks.append(Chunk(label, text, meta["language"], meta["effective_from"], meta["effective_to"] or "9999-12-31"))
    return chunks


def close_older_versions(chunks: list[Chunk]) -> list[Chunk]:
    """A policy ends the day before its next version starts. If two start on the same day, the higher version wins."""
    newest: dict[tuple[str, str], int] = {}
    starts: dict[str, set[str]] = {}
    for chunk in chunks:
        day = (chunk.document, chunk.effective_from)
        newest[day] = max(newest.get(day, 0), chunk.version)
        starts.setdefault(chunk.document, set()).add(chunk.effective_from)
    closed = []
    for chunk in chunks:
        if chunk.version < newest[chunk.document, chunk.effective_from]:
            continue
        later = [start for start in starts[chunk.document] if start > chunk.effective_from]
        end = (date.fromisoformat(min(later)) - timedelta(days=1)).isoformat() if later else chunk.effective_to
        closed.append(replace(chunk, effective_to=min(end, chunk.effective_to)))
    return closed
