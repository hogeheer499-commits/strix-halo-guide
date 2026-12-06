"""Rebuild the synthetic llama-server context requests from the archived test."""

from pathlib import Path


ROOT = Path(__file__).resolve().parent
SEEDS = (2417, 2418, 2419)
SAMPLING = {
    "temperature": 0.7,
    "top_p": 0.80,
    "top_k": 20,
    "min_p": 0.0,
    "presence_penalty": 1.5,
    "repeat_penalty": 1.0,
}
PREFIX = (
    "Archive entry: the authorization code for the north ramp is NORTH-417. "
    "This archive concerns a fictitious night ferry.\n"
)
END_EVIDENCE = "\nDispatch log: the east ramp drill code is EAST-902.\n"
SPEED_SUFFIX = "\n\nContinue the English story below. Write several detailed paragraphs.\nThe night ferry"
LOOKUP_SUFFIX = (
    "\n\nWhat authorization code did the archive give for the north ramp? "
    "Reply with only the exact code.\nCode:"
)
FOLLOWUP_SUFFIX = (
    "\n\nWhat code does the dispatch log give for the east ramp? "
    "Reply with only the exact code.\nCode:"
)
DOCUMENTS = {
    "A": ("Alder Quarry", "QUARRY-318", "ALDER-527", "The survey crew inspected the gravel road and weighed loads."),
    "B": ("Juniper Orchard", "ORCHARD-642", "JUNIPER-961", "The harvest crew counted apple crates and checked the cool store."),
}


def fill(depth, lead, filler, end, tail):
    remaining = depth - len(lead) - len(end) - len(tail)
    if remaining < 0 or (remaining and not filler):
        raise ValueError("The fixed prompt does not fit the requested depth")
    copies = (remaining + len(filler) - 1) // len(filler) if remaining else 0
    return lead + (filler * copies)[:remaining] + end + tail


def completion_payload(tokens, seed, *, speed=False, followup=False):
    return {
        "prompt": tokens,
        "n_predict": 128 if speed else 32,
        **SAMPLING,
        "seed": seed,
        "ignore_eos": speed,
        "cache_prompt": followup,
        "stream": True,
    }


def document_requests(depth, index, seed, tokenize):
    for mode, key, followup in (
        ("document-a-fresh", "A", False),
        ("document-a-follow-up", "A", True),
        ("document-b-fresh", "B", False),
    ):
        title, north, east, notes = DOCUMENTS[key]
        prefix = f"{title} field report {index} (fictional).\nSection 02: The north gate code is {north}.\n"
        suffix = f"\nSection 09: The east gate code is {east}.\n"
        location, answer, section = ("east", east, "09") if followup else ("north", north, "02")
        question = (
            f"\nWhat is the {location} gate code? Give the code and its source section only, "
            "in the format CODE | Section NN.\nAnswer:"
        )
        tokens = fill(depth, tokenize(prefix, True), tokenize(notes + "\n"), tokenize(suffix), tokenize(question))
        yield mode, f"{answer} | Section {section}", completion_payload(tokens, seed, followup=followup)


def context_requests(depth, tokenize):
    """Yield (mode, expected lookup reply or None, /completion payload) in run order."""
    records = (ROOT / "brindle_harbor.md").read_text(encoding="utf-8").split("\n## Section ")[1:]
    for index, seed in enumerate(SEEDS, 1):
        arranged = records[index - 1:] + records[:index - 1]
        text = "\n".join(f"Section {record.strip()}" for record in arranged)
        filler = tokenize("\n\n" + text)
        end = tokenize(END_EVIDENCE)
        for mode, suffix, expected in (
            ("speed", SPEED_SUFFIX, None),
            ("lookup", LOOKUP_SUFFIX, "NORTH-417"),
            ("follow-up", FOLLOWUP_SUFFIX, "EAST-902"),
        ):
            speed = mode == "speed"
            marker = "Ferry story" if speed else "Archive case"
            lead = tokenize(f"{marker} {index}. {PREFIX}", True)
            tokens = fill(depth, lead, filler, end, tokenize(suffix))
            yield mode, expected, completion_payload(tokens, seed, speed=speed, followup=mode == "follow-up")
        if depth == 4096 and index <= 2:
            yield from document_requests(depth, index, seed, tokenize)
