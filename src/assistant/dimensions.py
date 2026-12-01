"""Which dimensions may change, read from the user's own words in code.

User test P1: asked "Which dimensions may the search change?", the user answered "Keep the hole
diameter fixed" twice and was asked a third time, because the model did not take a dimension to
keep as an answer about the ones to vary. The plain forms of that answer are settled here, before
the model sees the reply. Anything else returns None and stays with the model.
"""
from __future__ import annotations

import re

# "everything except the hole", "all but the fillet radius"
_EXCEPT = re.compile(r"\b(?:except(?:\s+for)?|apart\s+from|other\s+than|excluding|but\s+not|(?:all|everything|anything)\s+but)\b")
# "don't change the hole" is a dimension to keep, so it is read before _VARY and taken out of the sentence
_NOT_VARY = re.compile(r"\b(?:don'?t|do\s+not|never|not|cannot|can'?t)\s+(?:change|vary|touch|modify|alter|adjust)\b")
_KEEP = re.compile(r"\b(?:keep|keeps|kept|hold|leave|fix|fixed|freeze|frozen|lock|locked|constant|unchanged|stay|stays|same|as\s+is|as\s+it\s+is)\b")
_VARY = re.compile(r"\b(?:vary|varies|change|changes|adjust|modify|alter|optimi[sz]e|free)\b")
# "keep the thickness above 5 mm" is a limit, not a dimension to hold
_BOUND = re.compile(r"\b(?:above|below|under|over|at\s+least|at\s+most|less\s+than|more\s+than|greater|smaller|larger|between|minimum|maximum|min|max)\b|[<>]")
# "the flange is bolted to a wall and fixed" is about the support or the load, where bracket words are not dimensions
_SETUP = re.compile(r"\b(?:wall|bolt|bolted|support|supported|held|clamp|clamped|mounted|face|load|force|newton|newtons|n)\b")
_OTHERS = re.compile(r"\b(?:other|others|rest|remaining)\b")
_ALL = re.compile(r"\b(?:all|every|everything|any)\b")
_ABOUT_DIMENSIONS = re.compile(r"\b(?:dimension|dimensions|vary|change)\b")
_BARE_ALL = re.compile(r"(?:yes[, ]+)?(?:vary\s+|change\s+)?(?:all|everything|all\s+of\s+them|every\s+one|any|any\s+of\s+them)(?:\s+can\s+(?:change|vary))?")


def _aliases(labels: dict[str, str]) -> list[tuple[str, str]]:
    """(text to look for, contract name), longest first: each label, then every word only one label has."""
    words: dict[str, list[str]] = {}
    for contract, label in labels.items():
        for word in label.lower().split():
            words.setdefault(word, []).append(contract)
    out = [(label.lower(), contract) for contract, label in labels.items()]
    out += [(word, owners[0]) for word, owners in words.items() if len(owners) == 1 and len(word) > 2]
    return sorted(set(out), key=lambda pair: -len(pair[0]))


def named_dimensions(text: str, labels: dict[str, str]) -> list[str]:
    """Contract names of the dimensions a piece of text names, each label matched once and longest first."""
    low, found = text.lower(), []
    for words, contract in _aliases(labels):
        pattern = r"\b" + r"\s+".join(map(re.escape, words.split())) + r"s?\b"
        low, hits = re.subn(pattern, " ", low)  # taken out, so "thickness" is not read inside "gusset thickness"
        if hits and contract not in found:
            found.append(contract)
    return [c for c in labels if c in found]


def vary_from_reply(text: str, labels: dict[str, str], asked: str = "") -> list[str] | None:
    """The contract names that may change, when the reply settles it by itself; None when it does not.

    labels: the family's {contract name: label}. asked: the assistant's last message, which decides
    whether a bare "all" is about dimensions.
    """
    fixed: set[str] = set()
    for sentence in re.split(r"[.;!?\n]+", text.lower()):
        dims = named_dimensions(sentence, labels)
        if not dims or _BOUND.search(sentence) or _SETUP.search(sentence):
            continue
        cut = _EXCEPT.search(sentence)
        if cut:
            fixed.update(named_dimensions(sentence[cut.end():], labels))
            continue
        keep = bool(_KEEP.search(sentence) or _NOT_VARY.search(sentence))
        vary = bool(_VARY.search(_NOT_VARY.sub(" ", sentence)))
        if keep and not vary:
            fixed.update(dims)
        else:  # a list of dimensions to vary, or both in one sentence: the model reads that
            return None
    if fixed:
        return [c for c in labels if c not in fixed] if len(fixed) < len(labels) else None
    low = " ".join(text.lower().split()).strip(" .!")
    if _OTHERS.search(low) or _EXCEPT.search(low) or not _ALL.search(low):
        return None
    if _ABOUT_DIMENSIONS.search(low) and not named_dimensions(low, labels) and not _KEEP.search(low):
        return list(labels)  # "vary every dimension", "all dimensions can change"
    if _BARE_ALL.fullmatch(low) and "dimension" in asked.lower():
        return list(labels)  # "all", answering the question about dimensions
    return None


def recorded_note(vary: list[str], labels: dict[str, str]) -> str:
    """One line for the model, appended to the user's message, saying what the app already stored."""
    fixed = [labels[c] for c in labels if c not in vary]
    note = "[Recorded by the app: the search may vary " + ", ".join(labels[c] for c in vary)
    if fixed:
        note += "; " + ", ".join(fixed) + (" stays" if len(fixed) == 1 else " stay") + " fixed"
    return note + ". Do not ask which dimensions may change again.]"
