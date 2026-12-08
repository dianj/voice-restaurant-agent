"""T22.B3: how a guest's spoken turn is written for the TTS voice, and how a transcript is scored (WER, codes and
times heard right). Pure functions; the voice evals themselves need edge-tts, Whisper and the model."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))

from speech_scoring import code_heard, spoken, time_heard, word_errors, words  # noqa: E402


def test_a_code_is_said_letter_by_letter():
    assert spoken("Could you move my reservation R34LST to 20:30?") == \
        "Could you move my reservation R 3 4 L S T to 20:30?"
    assert spoken("Маса за двама в 19:30.") == "Маса за двама в 19:30."


@pytest.mark.parametrize("heard", ["r34lst", "R 3 4 L S T", "R-34-LST", "R, 3, 4, L, S, T"])
def test_a_spelled_code_is_one_word(heard):
    assert "r34lst" in words(f"reservation {heard} please")


@pytest.mark.parametrize("heard", ["19:30", "19.30", "19 30"])
def test_a_time_is_one_word(heard):
    assert words(f"at {heard} tomorrow") == ["at", "1930", "tomorrow"]


def test_a_bulgarian_time_in_hours_and_minutes_is_one_word():
    """Whisper writes the Bulgarian voice's "19:30" as "19 часа и 30 минути" (seen in the first voice run)."""
    assert words("утре в 19 часа и 30 минути") == ["утре", "в", "1930"]
    assert time_heard("19:30", "Маса утре в 19 часа и 30 минути, на името на Мария.")
    assert word_errors("утре в 19:30", "утре в 19 часа и 30 минути") == (0, 3)
    assert not time_heard("19:30", "в 19 часа")


def test_word_errors_count_substitutions_deletions_and_insertions():
    assert word_errors("Move R34LST to 20:30", "move R 3 4 L S T to 20.30") == (0, 4)
    assert word_errors("a table for two", "the table for to please") == (3, 4)
    assert word_errors("", "") == (0, 0)


def test_code_and_time_heard():
    assert code_heard("R34LST", "My reservation is R 3 4 L S T, under Maria.")
    assert not code_heard("R34LST", "My reservation is R 3 4 L F T.")
    assert time_heard("20:30", "Could you move it to 20.30?") and time_heard("20:30", "в 20 30 часа")
    assert not time_heard("20:30", "to 21:30")
