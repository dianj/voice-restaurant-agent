"""What a guest says and how a transcript is scored (evals/voice_evals.py, T22.B3). Pure functions, kept apart so the
tests can use them without the eval environment."""
import re

CODE = re.compile(r"\bR[A-Z0-9]{5}\b")
TIME = re.compile(r"\b(\d{1,2})[:. ](\d{2})\b")
# How Whisper writes the Bulgarian voice's "19:30": "19 часа и 30 минути"
HOURS_AND_MINUTES = re.compile(r"\b(\d{1,2}) часа и (\d{2}) минути\b")


def spoken(text: str) -> str:
    """What the guest says: a reservation code letter by letter ('R34LST' -> 'R 3 4 L S T'); times stay as digits,
    which the TTS voice reads as a time in each language."""
    return CODE.sub(lambda m: " ".join(m.group(0)), text)


def _join_code(text: str) -> str:
    """'r 3 4 l s t' / 'r-34-lst' / 'r, 3, 4, l, s, t' -> 'r34lst' (six characters starting with r and with a digit)."""
    def join(m):
        joined = re.sub(r"[ ,\-]", "", m.group(0))
        return joined if len(joined) == 6 and joined[0] == "r" and re.search(r"\d", joined) else m.group(0)
    return re.sub(r"(?<!\w)r(?:[ ,\-]*[a-z0-9]){5}(?!\w)", join, text)


def words(text: str) -> list[str]:
    """Lower case, punctuation out; a spelled code is one word, a time ('19:30', '19.30', '19 30', '19 часа и 30
    минути') is one word."""
    text = HOURS_AND_MINUTES.sub(lambda m: f"{m.group(1)}:{m.group(2)}", text.lower())
    text = TIME.sub(lambda m: f"{int(m.group(1))}{m.group(2)}", text)
    return re.findall(r"\w+", _join_code(text))


def word_errors(reference: str, hypothesis: str) -> tuple[int, int]:
    """(substitutions + deletions + insertions, reference words): word-level Levenshtein."""
    ref, hyp = words(reference), words(hypothesis)
    row = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        previous, row[0] = row[0], i
        for j, h in enumerate(hyp, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (r != h))
    return row[-1], len(ref)


def code_heard(code: str, transcript: str) -> bool:
    return code.lower() in words(transcript)


def time_heard(time: str, transcript: str) -> bool:
    return words(time)[0] in words(transcript)
