# How it was built

The code was written with AI coding agents. This page describes the process that kept the result checkable: a
working app built feature by feature with tests, a person reviewing every change before it was committed,
independent reviews that probe the running app, and evaluations that decide whether a change is kept.

## 1. A narrow contract for the model

The first design decision was what the model may do. It never writes to the database: it calls one of the tools in
`restaurant/tool_schemas.py`, and every rule a booking must meet (opening hours, last seating, 2-hour sittings, party
size, dates, one transaction per booking) is Python in `restaurant/tools.py`. The model can only find a free table
that the code offers, and only book it in the way the code allows ([ARCHITECTURE.md](ARCHITECTURE.md)).

## 2. What the model is not trusted with

| Decision | Made by |
|---|---|
| Whether a table is free | the booking rules in code, on the restaurant's own time zone |
| Whether the guest said yes to the booking | code first (only the offer the agent last read back can be booked), then a calibrated yes/no gate read from the model's log-probabilities, with the assistant's own question as context ([DECISIONS.md](DECISIONS.md)) |
| Whether a cancellation or a callback request may run | the same two keys: the booking was looked up and read back (or the name and contact were), then a calibrated yes |
| Whether the caller owns a booking | the name check in code (Latin or Cyrillic spelling; one misheard letter in a surname on voice only; never another first name or a gender ending) |
| Who sees names, phone numbers and allergy notes | a staff token; a reservation code alone never shows the notes |
| What the guest hears when something breaks | a plain sentence; the exception stays in the server log |

## 3. A person reviews every change

Each round of work ended uncommitted. A person ran the app, tried the scenarios by hand (voice in several languages,
London and Sofia times, a cancel that was not meant, another person's name, the staff view) and read the diff; only
then was it split into small commits, each of which passes the whole suite on its own. Nothing was pushed without
that person's explicit approval.

## 4. Independent reviews that probe the app

A separate review read the code and **probed the running app**: "today at 18:00" in London refused at 19:00 Sofia
time (one clock for five cities); a "Yes." to "Shall I email you the menu?" that booked an older offer; a cancel that
ran on "I might have to cancel… not sure yet"; Ivan Petrov accepted as Ivana Petrova; 200 requests without a cookie
that pushed a guest's session out; guest notes (allergies) shown to anyone with a code; short Spanish, French and
Italian replies read in the English voice. Every finding became a work item with the file and function, a fix and a
test. The rule for each item:

1. write the test that shows the problem, and see it fail;
2. fix it;
3. run the whole suite and the linter; update the README where behaviour or a number changed.

## 5. Evaluations decide

- **Real-model evals** (`evals/run_evals.py`) run about forty conversations in six languages against each local
  model, on fresh data with a frozen clock and all gates on, and grade the reservations in the database, the tool
  calls and the reply, not the wording. The report gives a 95 % interval (Wilson) for the pass rate and, with
  `--repeat`, the share of cases that pass in every run (pass^k). Every failure is read and classified before
  anything changes; several of them were real bugs (README, "Writing the evals found real problems").
- **Voice evals** (`evals/voice_evals.py`) speak the guest's message of ten of those cases (codes, times and names)
  with a synthetic voice, run it through the app's own speech recognition, and grade the same checks; the report
  gives the word error rate and how many codes and times were heard right.
- **Record and replay:** one model's answers are recorded once (`--record`) and replayed in CI without a GPU
  (`--replay`). With the answers held fixed, the agent loop, the booking rules, the gates and the graders must give
  the recorded outcomes; a request that changed fails the job until it is recorded again on purpose.
- **A held-out set** of conversations was written after development by a separate review and is kept outside the
  repository; the agent that changes the code runs it but never opens its cases. It is reported apart from the
  development numbers, and nothing is tuned on it.
- **Calibration** for each gate is measured on labelled replies per model; changing a gate's question changes its
  prompt hash and requires a new calibration.

## 6. What this does not prove

The evals are small (tens of conversations per model), so one run's pass rate has a wide interval. The fake LLM in
the tests is only as faithful as the scripts written for it. Voice is measured on synthesised speech, not on real
microphones, accents or noise.
