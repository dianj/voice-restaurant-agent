"""Qwen 3.8 27B UD-Q3_K_XL (LineCare evals, 2026-12-03): the model sometimes writes a draft, a second "</think>" and
then the answer; LM Studio leaves all of it in the content. Only the text after the last "</think>" reaches the user."""
import httpx
import pytest

from restaurant import config
from restaurant.agent import strip_reasoning

LEAKED = ("I'm sorry, but I don't have that information.\n</think>\n\n"
          "I'm sorry, I don't have that information. Is there anything else I can help you with?")
ANSWER = "I'm sorry, I don't have that information. Is there anything else I can help you with?"


@pytest.fixture()
def client(app_url):
    with httpx.Client(base_url=app_url, timeout=30, headers={"X-Staff-Token": config.STAFF_TOKEN}) as c:
        yield c


def test_only_the_text_after_the_last_closing_tag_is_kept():
    assert strip_reasoning(LEAKED) == ANSWER
    assert strip_reasoning("<think>plan</think>Answer.</think>") == "Answer."
    assert strip_reasoning("A normal reply.") == "A normal reply."
    assert strip_reasoning("") == "" and strip_reasoning(None) is None


def test_the_user_never_sees_the_draft_or_the_tag(client, fake_lm):
    fake_lm.script(reply=LEAKED)
    data = client.post("/api/chat", data={"message": "What is the weather tomorrow?"}).json()
    assert data["reply"] == ANSWER
