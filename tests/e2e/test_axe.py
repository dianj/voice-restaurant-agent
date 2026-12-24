"""axe-core WCAG 2.1 A/AA checks on the conversation pane and the staff view, with content in them (a guard against
regressions)."""
import json

import pytest
from axe import assert_no_axe_violations
from playwright.sync_api import Page, expect

from restaurant import config, tools

pytestmark = pytest.mark.e2e


def open_app(page: Page, app_url: str, staff: bool = True):
    if staff:
        page.add_init_script(f"sessionStorage.setItem('staffToken', {json.dumps(config.STAFF_TOKEN)})")
    page.goto(app_url)
    expect(page.locator(".msg.bot")).to_have_count(1)  # greeting


def send(page: Page, text: str):
    before = page.locator(".msg.bot:not(.typing)").count()
    page.locator("#input").fill(text)
    page.locator("#input").press("Enter")
    expect(page.locator(".msg.bot:not(.typing)")).to_have_count(before + 1)
    return page.locator(".msg.bot:not(.typing)").last


def restaurant_10_to_22():
    with tools.db() as conn:
        return conn.execute("SELECT restaurant_id FROM restaurants WHERE opening_hours = '10:00-22:00' "
                            "ORDER BY restaurant_id LIMIT 1").fetchone()[0]


def test_the_start_view_and_the_staff_sign_in_have_no_axe_violations(page: Page, app_url):
    open_app(page, app_url, staff=False)
    expect(page.locator("#staffLogin")).to_be_visible()
    assert_no_axe_violations(page)  # greeting, examples, input, mic, voice and language settings, staff token form
    page.locator("#staffToken").fill("a wrong guess")
    page.locator("#staffLogin button").click()
    expect(page.locator("#staffHint")).to_have_text("That token is not valid.")
    assert_no_axe_violations(page)  # the error hint


def test_a_conversation_and_the_staff_view_with_data_have_no_axe_violations(page: Page, app_url, fake_lm):
    rid = restaurant_10_to_22()
    code = json.loads(tools.book_table(rid, "Ivan", "2026-11-21", "12:00", 4, notes="nut allergy"))["reservation_code"]
    tools.update_reservation(code, "Ivan", add_name="Maria", time="13:00")
    cancelled = json.loads(tools.book_table(rid, "Elena", "2026-11-21", "14:00", 2))["reservation_code"]
    tools.cancel_reservation(cancelled, "Elena")
    tools.request_callback("event", "Ivan Petrov", "0888 123 456", "Children's party for 25", guests=25, city="Sofia")

    details = {"restaurant_id": rid, "date": "2026-11-21", "time": "19:30", "guests": 2}
    fake_lm.script(("check_availability", details), reply="Available at 19:30. Shall I book it?")
    open_app(page, app_url)
    send(page, "A table for 2 tomorrow at 19:30, Maria")
    fake_lm.script(("book_table", {**details, "customer_name": "Maria"}), reply="Booked.")
    reply = send(page, "Yes, book it")
    reply.locator(".tool").first.click()
    expect(reply.locator(".tool-args")).to_be_visible()
    expect(page.locator("#reservations tr.fresh")).to_contain_text("Maria")
    expect(page.locator("#reservations .badge.changed")).to_have_text("changed")
    expect(page.locator("#reservations .badge", has_text="cancelled")).to_have_count(1)
    expect(page.locator("#requests")).to_contain_text("0888 123 456")
    assert_no_axe_violations(page)  # tool chips with arguments, new / changed / cancelled rows, callback requests

    from restaurant import agent
    fake_lm.fail_count = agent.llm_client.max_retries + 1
    page.locator("#input").fill("Book a table")
    page.locator("#input").press("Enter")
    expect(page.locator(".msg.bot.error")).to_contain_text("try again")
    assert_no_axe_violations(page)  # the error message
