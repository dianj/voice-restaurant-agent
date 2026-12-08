"""T25.S10: record the model's HTTP answers once, replay them without LM Studio (CI without a GPU)."""
import json
import random
import shutil
import sys
from pathlib import Path

import httpx

from restaurant import agent, config, tools

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "evals"))

from replay import ModelTape  # noqa: E402

BODY = {"model": "m", "messages": [{"role": "user", "content": "hi"}]}


def turn(text: str) -> tuple[str, list]:
    calls: list = []
    msg = agent.run_llm_turn([{"role": "user", "content": text}], calls)
    return msg.content, calls


def test_an_agent_turn_replays_to_the_same_outcome_without_the_model(fake_lm, tmp_path, monkeypatch):
    fake_lm.script(("search_restaurants", {"cuisine": "Italian", "city": "Sofia"}), reply="Marble Hearth is one.")
    tape_file = tmp_path / "tape.json"
    with ModelTape("record", tape_file, upstream=fake_lm.base_url) as tape:
        monkeypatch.setattr(agent, "llm_client", agent.llm_client.with_options(base_url=tape.base_url))
        live = turn("An Italian place in Sofia?")
    requests_while_recording = len(fake_lm.requests)

    with ModelTape("replay", tape_file) as tape:
        monkeypatch.setattr(agent, "llm_client", agent.llm_client.with_options(base_url=tape.base_url,
                                                                               max_retries=0))
        replayed = turn("An Italian place in Sofia?")
    assert tape.misses == [] and len(fake_lm.requests) == requests_while_recording == 2   # tool round + reply
    assert replayed == live and replayed[1][0]["name"] == "search_restaurants"


def test_a_changed_request_is_a_miss(fake_lm, tmp_path):
    fake_lm.script(reply="Hello.")
    tape_file = tmp_path / "tape.json"
    with ModelTape("record", tape_file, upstream=fake_lm.base_url) as tape:
        assert httpx.post(f"{tape.base_url}/chat/completions", json=BODY, timeout=10).status_code == 200
    with ModelTape("replay", tape_file) as tape:
        changed = httpx.post(f"{tape.base_url}/chat/completions", json={**BODY, "temperature": 1}, timeout=10)
    assert changed.status_code == 500 and tape.misses == [{"name": "chat", "model": "m"}]


def test_the_same_request_twice_replays_both_answers_in_order(fake_lm, tmp_path):
    """Two eval cases can open with the same guest message: the model may answer it differently each time, and
    each case's next request is built on its own answer (seen in a recording: the second answer overwrote the first)."""
    fake_lm.script(reply="First answer.")
    fake_lm.script(reply="Second answer.")
    tape_file = tmp_path / "tape.json"

    def ask(tape) -> str:
        answer = httpx.post(f"{tape.base_url}/chat/completions", json=BODY, timeout=10).json()
        return answer["choices"][0]["message"]["content"]

    with ModelTape("record", tape_file, upstream=fake_lm.base_url) as tape:
        recorded = [ask(tape), ask(tape)]
    with ModelTape("replay", tape_file) as tape:
        replayed = [ask(tape), ask(tape)]
        third = httpx.post(f"{tape.base_url}/chat/completions", json=BODY, timeout=10)
    assert recorded == replayed == ["First answer.", "Second answer."]
    assert b"\r\n" not in tape_file.read_bytes()                     # the repository keeps LF line endings
    assert third.status_code == 500 and len(tape.misses) == 1     # asked more often than recorded


def test_seeded_reservation_codes_repeat(tmp_path):
    """A code is part of the tool result the model reads next: a tape needs the same code on every run."""
    rid = "REST-0586"   # open 10:00-22:00
    fresh = tmp_path / "fresh.db"
    shutil.copyfile(config.DB_PATH, fresh)

    def book() -> str:
        return json.loads(tools.book_table(rid, "Maria", "2026-11-21", "19:00", 2))["reservation_code"]

    tools.seed_codes("case-a")
    first = book()
    shutil.copyfile(fresh, config.DB_PATH)
    tools.seed_codes("case-a")
    assert book() == first
    tools.seed_codes(None)                  # back to unpredictable codes for real guests
    assert isinstance(tools._code_rng, random.SystemRandom)
