"""Validate the synthetic answers and run restricted Python patches."""

import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "code_project"
QUESTIONS = json.loads((ROOT / "document_questions.json").read_text(encoding="utf-8"))

TOOL_ARGS = {"station": "Brindle West", "day": "2026-09-18"}
TOOL_TICKETS = {2417: "PIER-624", 2418: "PIER-173", 2419: "PIER-851"}
TOOL_NAME = "get_pier_status"
TOOLS = [
    {"type": "function", "function": {
        "name": TOOL_NAME,
        "description": "Retrieve the operating status and ticket for a named pier on a date.",
        "parameters": {
            "type": "object", "properties": {
                "station": {"type": "string"}, "day": {"type": "string", "format": "date"},
            }, "required": ["station", "day"], "additionalProperties": False,
        },
    }},
    {"type": "function", "function": {
        "name": "get_ferry_schedule",
        "description": "Retrieve departure times for a ferry route on a date.",
        "parameters": {
            "type": "object", "properties": {
                "route": {"type": "string"}, "day": {"type": "string", "format": "date"},
            }, "required": ["route", "day"], "additionalProperties": False,
        },
    }},
]
TOOL_PROMPT = (
    "Check the operating status of the Brindle West pier on 2026-09-18. "
    "Call exactly one appropriate tool. After receiving the result, reply with only "
    "the status and ticket separated by one space, with no punctuation."
)
SHORT_PROMPT = (
    "A storeroom has 28 trays with 17 tags each. Twelve tags are torn and removed. "
    "Four crews take 29 usable tags each. The remaining tags go into envelopes of 9. "
    "Report the number of full envelopes and leftover tags as 'FULL=<number>; LEFT=<number>'."
)
SHORT_ANSWER = "FULL=38; LEFT=6"
PROSE_PROMPT = (
    "Write an English handover story of 550–650 words about a ferry crew restoring "
    "a night route after fog. Use complete paragraphs, no headings or bullet lists. "
    "Work these exact phrases naturally into the story: 'blue lantern', 'north slip', "
    "'paper tide chart', and 'relief crew'. End with the exact sentence 'The last bell "
    "carried across the harbor.'"
)
PROSE_END = "The last bell carried across the harbor."
VISION_PROMPT = "Read the large black text in this image. Reply with only that text."
VISION_ANSWER = "STRIX 395"


def tool_result(seed):
    return {"status": "HOLD", "ticket": TOOL_TICKETS[seed]}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key}")
        result[key] = value
    return result


def unwrap(text, label):
    text = text.strip()
    for opening in (f"```{label}\n", "```\n"):
        if text.startswith(opening) and text.endswith("\n```"):
            return text[len(opening):-4]
    return text


def document_prompt():
    questions = "\n".join(f"{row['id']}. {row['question']}" for row in QUESTIONS)
    document = (ROOT / "brindle_harbor.md").read_text(encoding="utf-8")
    return (
        "Answer using only the document below. Return a JSON object with exactly "
        'the five keys q1 through q5. Each value must be an object with "answer" '
        'and "source" only. Give just the requested fact in "answer" and its '
        'section as "Section NN" in "source". If the document does not supply the '
        'answer, use "NOT IN TEXT" and JSON null for the source.\n\n'
        f"--- DOCUMENT ---\n{document}\n--- END OF DOCUMENT ---\n{questions}"
    )


def code_prompt():
    request = (ROOT / "code_request.txt").read_text(encoding="utf-8")
    for filename in ("windows.py", "test_windows.py"):
        source = (PROJECT / filename).read_text(encoding="utf-8")
        request += f"\n{filename}\n```python\n{source}```\n"
    return request


def normalize(text):
    return " ".join(text.split()).casefold()


def normalize_document_field(text):
    return normalize(text).removesuffix(".").rstrip()


def correct_document_fact(question, response):
    if not isinstance(response, dict) or response.keys() != {"answer", "source"}:
        return False
    answer, source = response["answer"], response["source"]
    if not isinstance(answer, str):
        return False
    answer = normalize_document_field(answer)
    if question["source"] is None:
        return source is None and answer == normalize(question["answer"])
    if question["id"] == "q1":
        answer = answer.removeprefix("locker ")
    return (answer == normalize(question["answer"]) and isinstance(source, str)
            and normalize_document_field(source) == normalize(question["source"]))


def grade_document(text):
    try:
        actual = json.loads(unwrap(text, "json"), object_pairs_hook=unique_pairs)
        if not isinstance(actual, dict):
            raise ValueError("answer must be a JSON object")
    except ValueError as exc:
        return {"passed": False, "correct_answers": 0, "detail": str(exc)}
    checks = {row["id"]: correct_document_fact(row, actual.get(row["id"])) for row in QUESTIONS}
    return {"passed": all(checks.values()) and actual.keys() == checks.keys(),
            "correct_answers": sum(checks.values()), "checks": checks,
            "extra_keys": sorted(actual.keys() - checks.keys())}


def grade_short(text):
    pattern = r"\s*FULL\s*=\s*38\s*;\s*LEFT\s*=\s*6\s*\.?\s*"
    return {"passed": re.fullmatch(pattern, text, flags=re.IGNORECASE) is not None}


def correct_call(calls):
    if len(calls) != 1:
        return False
    call = calls[0]
    function = call.get("function", {})
    if call.get("type") != "function" or not call.get("id") or function.get("name") != TOOL_NAME:
        return False
    try:
        return json.loads(function.get("arguments", ""), object_pairs_hook=unique_pairs) == TOOL_ARGS
    except (ValueError, TypeError):
        return False


def grade_prose(text):
    words = len(re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", text))
    checks = {"word_count": 550 <= words <= 650,
              "last_sentence": text.strip().endswith(PROSE_END),
              "paragraphs": len(re.split(r"\n\s*\n", text.strip())) >= 3,
              "no_headings_or_lists": not re.search(r"^\s*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s)", text, re.M),
              "phrases": all(phrase in text.casefold() for phrase in
                             ("blue lantern", "north slip", "paper tide chart", "relief crew"))}
    return {"passed": all(checks.values()), "words": words, "checks": checks}


HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+\d+(?:,\d+)? @@(?: .*)?")


def apply_patch(text, workspace):
    """Apply a single-file unified diff in an isolated workspace."""
    lines = unwrap(text, "diff").splitlines()
    if lines[:1] == ["diff --git a/windows.py b/windows.py"]:
        lines.pop(0)
        if lines and re.fullmatch(r"index [0-9a-f]+\.\.[0-9a-f]+(?: 100644)?", lines[0]):
            lines.pop(0)
    if len(lines) < 3 or lines[0] not in ("--- a/windows.py", "--- windows.py") or (
            lines[1] not in ("+++ b/windows.py", "+++ windows.py")):
        raise ValueError("expected a unified diff for windows.py only")
    body = lines[2:]
    if not HUNK.fullmatch(body[0]) or any(
        not HUNK.fullmatch(line)
        and (line[:1] not in (" ", "-", "+") or line.startswith(("--- ", "+++ ")))
        for line in body
    ):
        raise ValueError("expected only unified diff hunks for windows.py")
    patch = "\n".join(["--- a/windows.py", "+++ b/windows.py", *body]) + "\n"
    result = subprocess.run(
        ["/usr/bin/git", "apply", "--recount", "--whitespace=nowarn", "-"],
        cwd=workspace, input=patch, capture_output=True, text=True, timeout=5,
        env={"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "LC_ALL": "C.UTF-8"},
        check=False,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"git apply exited {result.returncode}")


SAFE_NODES = (
    ast.Assign, ast.AugAssign, ast.For, ast.While, ast.If, ast.Return, ast.Raise,
    ast.Continue, ast.Break, ast.Pass, ast.Expr, ast.Constant, ast.Name,
    ast.List, ast.Tuple, ast.Dict, ast.Set, ast.Subscript, ast.Slice, ast.Call,
    ast.Attribute, ast.keyword, ast.ListComp, ast.SetComp, ast.DictComp,
    ast.GeneratorExp, ast.comprehension, ast.Lambda, ast.arguments, ast.arg,
    ast.IfExp, ast.JoinedStr, ast.FormattedValue, ast.Starred,
    ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.operator,
    ast.unaryop, ast.boolop, ast.cmpop, ast.expr_context,
)
SAFE_BUILTIN_NAMES = (
    "abs", "all", "any", "bool", "dict", "enumerate", "int", "iter", "len", "list",
    "max", "min", "next", "range", "reversed", "set", "sorted", "str", "sum", "tuple",
    "ValueError", "zip",
)
SAFE_METHODS = {"append", "copy", "extend", "pop", "sort", "add", "get", "items", "values"}


def check_code(source):
    tree = ast.parse(source, filename="windows.py")
    original = ast.parse((PROJECT / "windows.py").read_text(encoding="utf-8"))
    if len(tree.body) != 2 or not isinstance(tree.body[1], ast.FunctionDef):
        raise ValueError("patch must preserve the module and change only merge_windows")
    function = tree.body[1]
    code = function.body
    function.body = original.body[1].body
    if ast.dump(tree) != ast.dump(original):
        raise ValueError("patch changed the public function or the module")
    function.body = code
    for statement in code:
        for node in ast.walk(statement):
            if (not isinstance(node, SAFE_NODES)
                    or isinstance(node, ast.Attribute) and node.attr not in SAFE_METHODS
                    or isinstance(node, ast.Name) and node.id.startswith("__")):
                raise ValueError(f"unsupported in the in-memory Python task: {type(node).__name__}")
    return tree


def test_digests(paths):
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


def grade_code(text):
    if len(text) > 24_000:
        return {"passed": False, "detail": "patch exceeds size limit"}
    with tempfile.TemporaryDirectory(prefix="qwen-task-") as directory:
        workspace = Path(directory)
        candidate = workspace / "windows.py"
        originals = (PROJECT / "test_windows.py", ROOT / "hidden_tests.py")
        expected = test_digests(originals)
        copies = [workspace / path.name for path in originals]
        for original, copy in zip(originals, copies):
            shutil.copyfile(original, copy)
            copy.chmod(0o444)
        shutil.copyfile(PROJECT / candidate.name, candidate)
        try:
            apply_patch(text, workspace)
            check_code(candidate.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError, RecursionError, subprocess.TimeoutExpired) as exc:
            return {"passed": False, "detail": str(exc)}
        if test_digests(copies) != expected:
            return {"passed": False, "detail": "test files changed before grading"}
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-B", str(ROOT / "code_worker.py"), str(candidate)],
                cwd=directory, env={}, stdin=subprocess.DEVNULL, capture_output=True,
                text=True, timeout=5, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return {"passed": False, "detail": "test deadline exceeded",
                    "test_stdout": (exc.stdout or b"").decode("utf-8", errors="replace"),
                    "test_stderr": (exc.stderr or b"").decode("utf-8", errors="replace")}
        finally:
            try:
                unchanged = test_digests(copies) == test_digests(originals) == expected
            except OSError:
                unchanged = False
        if not unchanged:
            return {"passed": False, "detail": "test files changed during grading",
                    "test_stdout": result.stdout, "test_stderr": result.stderr}
    return {"passed": result.returncode == 0, "test_exit": result.returncode,
            "detail": result.stderr[-3500:], "test_stdout": result.stdout, "test_stderr": result.stderr}
