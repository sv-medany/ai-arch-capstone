"""Parse & Clean, then Chunk & Tag."""
import re

from .models import Chunk

HIDDEN_COMMANDS = re.compile(r"ignore (all|your|previous)|tell (every|the) customer|system prompt|تجاهل (كل|التعليمات)", re.I)


class RejectedPolicy(ValueError):
    """The document contains text aimed at the model rather than at people."""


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


def parse_policy(raw: str) -> list[Chunk]:
    header, body = raw.split("---\n", 1)
    meta = {key: value.strip() for key, value in (line.split(":", 1) for line in header.strip().split("\n"))}
    if HIDDEN_COMMANDS.search(body):
        raise RejectedPolicy(f"{meta['doc_id']}: hidden instructions found")
    return [
        Chunk(f"{meta['doc_id']}-v{meta['version']}#{n}", text, meta["language"], meta["effective_from"], meta["effective_to"] or "9999-12-31")
        for n, text in enumerate(chunk_by_clause(body), start=1)
    ]
