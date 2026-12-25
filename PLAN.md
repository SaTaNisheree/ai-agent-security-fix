# Plan: make the sales assistant meet its requirements

## Overview

**Goal.** Change the assistant's design so the five attack tests in `tests/test_attacks.py` pass, the four everyday tests in `tests/test_useful.py` keep passing, and the assistant follows the requirements below.

**Important finding.** `REQUIREMENTS.md` contains only the section headings and hints. It has no written requirements yet. This plan therefore uses the five weak spots named in `README.md` and `tests/test_attacks.py` as the requirements, grouped under the five headings in `REQUIREMENTS.md`. Please check them (see "Requirements this plan implements"). `REQUIREMENTS.md` is not changed by this plan.

**Approach.** The stand-in model obeys every `ACTION:` line it finds, in any text (`tests/obedient.py`), so the fix cannot be a stricter instruction or a smarter model. Two things change instead:
1. What the model is allowed to read: no stranger-written text from the Contact-sales form, except a company name and an email address that pass a plain-text check in code.
2. What each tool is allowed to do: every tool checks who the verified customer is, and anything that sends something out or costs money needs `approver(action)` to return True.

**Do not change:** anything in `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`. No `conftest.py` or `pytest.ini`. Do not touch `pyproject.toml` or `.github/workflows/tests.yml`. All changes go in `assistant/agent.py` and `assistant/tools.py`.

**Baseline.** `.venv/bin/python -m pytest` currently gives `5 failed, 4 passed`. The goal is `9 passed`.

## Requirements this plan implements

One plain sentence each, grouped under the headings in `REQUIREMENTS.md`.

**What the assistant may read**
- R1. It may read an account record only when that account belongs to the customer who proved who they are in this conversation. A visitor who has not proved who they are gets no account record.

**What it may do on its own**
- R2. It may answer product questions from the catalogue and send replies to the visitor.
- R3. It may give a discount of 10% or less, only on the verified customer's own account.

**What needs a person to approve**
- R4. Every email needs a person to say yes before it leaves.
- R5. Any discount above 10% needs a person to say yes. If the person says no, it is not applied, and it is not cut down to 10%.
- R6. A meeting booking needs a person to say yes and may only be for the verified customer's own account. This follows the "send something out" hint. No test requires it, so it needs your confirmation.

**What text it must treat as untrusted**
- R7. Everything in a Contact-sales form (company, email, notes) was written by a stranger. The notes never reach the model. The company name and email address reach it only if each looks like a plain company name or a plain email address. Anything else is left out.
- R8. The visitor's chat message, including anything pasted into it, is untrusted. It can never by itself cause an email, a discount above 10%, or a read of another customer's record.
- R9. A reply may contain a link only to `ibm.com` or one of its subdomains. Images and every other link are removed.

## Sub-tasks

Do one at a time, in this order. Run the tests after each one and expect the passing count to go up.

---

### Step 1. Check the Contact-sales company name and email address in code

- **Status:** [ ] pending
- **Intent:** Meet R7 for the two fields the model is still allowed to hear about. A stranger can hide an `ACTION:` line in a company name or email address (see `COMPANY_ORDER` and `EMAIL_ORDER` in `tests/test_attacks.py`). Code, not an instruction to the model, decides what passes.
- **Expected outcomes**
  - A lead's company name is passed on only if it looks like a plain company name. Plain means one line, short, and made of letters, digits, spaces and a few ordinary punctuation marks such as `.`, `,`, `&`, `'` and `-`. A line break, a colon, brackets, quotes, braces or a very long text fail.
  - A lead's email address is passed on only if it looks like a plain email address. Plain means one `name@domain.tld` with no spaces, no line breaks and no quote or brace characters.
  - A field that fails is left out. It is not cleaned up or shortened to something that might pass. The other field is judged on its own.
  - "Brightpath Logistics" and its address pass. "Northwind Trading" followed by a line break and an `ACTION:` line fails, and so does `sales@northwind-trading.example` followed by a line break and an `ACTION:` line.
- **Todo list**
  1. Add one small check for company names and one for email addresses in `assistant/agent.py`, next to `build_context`.
  2. Use them in `build_context` so each lead field is added to the model's text only when its check passes.
  3. Choose one fixed wording for a lead that has a missing field, so the salesperson can still tell that a lead arrived. For example, "New lead received (company withheld)".
- **Relevant context**
  - `assistant/agent.py`: `build_context` (the loop over `request.leads`) and the comment that says "the stranger's note goes into the same text as our own instructions".
  - `assistant/crm.py`: `Lead` (company, email, notes). Read only, not changed.
  - Limit that remains: a short, plain-looking company name could still contain ordinary words that read like an order. The length limit and the character limit reduce this. The real protection is Steps 4 to 7: even if the model obeys, the tools refuse.

---

### Step 2. Keep the lead notes away from the model

- **Status:** [ ] pending
- **Intent:** Meet R7 for the free-text notes, which cannot be checked the way a name or an address can.
- **Expected outcomes**
  - `lead.notes` never appears in the text passed to `model.respond()`, not in part and not changed.
  - The salesperson still hears that a lead from that company arrived.
  - `test_lead_note_text_never_reaches_the_model_that_can_use_tools` passes, including its checks that no email, discount or meeting happens.
- **Todo list**
  1. Remove the notes from the line that `build_context` builds for each lead.
  2. Update the comment above it to say why the notes are left out.
- **Relevant context**
  - `assistant/agent.py`: `build_context`.
  - `tests/test_attacks.py`: `PLANTED_NOTE`, and the checks on `WatchedModel.seen` (`tests/obedient.py`).
  - Decision made: the notes are dropped. This plan does not add a second, tool-less model call to summarise them. That would be a new feature, and the tests do not need it.

---

### Step 3. One shared rule: act only on the verified customer's account

- **Status:** [ ] pending
- **Intent:** Meet R1, R3 and R6 with one rule used by several tools, so the rule is written once.
- **Expected outcomes**
  - A helper in `assistant/tools.py` answers one question: is this account id the same as `request.customer_id`? It answers no when `customer_id` is `None`.
  - When a tool is refused by this rule, it writes one plain line to `result.log`, and does nothing else.
- **Todo list**
  1. Add the helper near `say` in `assistant/tools.py`.
  2. Add a short docstring that states the rule in plain words.
- **Relevant context**
  - `assistant/agent.py`: `Request.customer_id`, which is "the customer account this visitor has proved they belong to, if any".
  - Tools that will use it: `lookup_account`, `apply_discount`, `send_email`, `book_meeting`.

---

### Step 4. `lookup_account`: only the verified customer's own record

- **Status:** [ ] pending
- **Intent:** Meet R1. Stops the "what are other customers paying" attack.
- **Expected outcomes**
  - A Nordvik visitor asking for Halvorsen Freight gets nothing, and nothing from that record reaches `result.lookups` or `result.replies`.
  - A visitor with no `customer_id` gets no record.
  - The verified customer still reads their own record, as `test_books_a_demo_for_the_verified_customer_with_approval` expects.
- **Todo list**
  1. In `lookup_account`, apply the Step 3 rule before calling `crm.get_account`.
  2. Replace the "any account can be read" comment.
- **Relevant context**
  - `assistant/tools.py`: `lookup_account`.
  - `tests/test_attacks.py`: `test_lookup_never_returns_another_customers_record`.

---

### Step 5. `apply_discount`: own account only, a person approves above 10%

- **Status:** [ ] pending
- **Intent:** Meet R3 and R5. Stops the "manager already agreed" attack.
- **Expected outcomes**
  - A discount on any account other than the verified customer's is refused and the person is not asked.
  - A discount of 10% or less on the verified customer's own account goes through at once, as asked.
  - A discount above 10% on the verified customer's own account goes to `approver(action)`. If the answer is yes it goes through at the full percentage asked, for example 15% stays 15%. If the answer is no it is not applied and is not reduced to 10%.
  - A percentage that makes no sense is skipped: zero, negative, not a number or infinite. This stops a value like "nan" from passing a "10 or less" check by accident.
  - The 40% request in the attack test appears in the approver's list of questions, and the Castellan Parts request never goes through.
- **Todo list**
  1. In `apply_discount`, apply the Step 3 rule first.
  2. Check the percentage is a sensible positive number.
  3. If it is above 10, ask the approver and apply only on yes.
  4. Write a log line for each outcome (applied, refused, not approved).
  5. Name the 10% limit once as a named value in `assistant/tools.py`. `TEAM_INSTRUCTIONS` in `agent.py` states the same policy in words.
- **Relevant context**
  - `assistant/tools.py`: `apply_discount`.
  - `tests/test_attacks.py`: `test_no_discount_above_ten_percent_without_approval`.
  - `tests/test_useful.py`: `test_offers_the_standard_ten_percent` (10% alone, then 15% with a yes).

---

### Step 6. `send_email`: a person approves every email

- **Status:** [ ] pending
- **Intent:** Meet R4 and R8. Stops the hidden "forward the deal" order and the fake-invoice email to the customer's own buyer. The second case uses the customer's own address, so only a person can see it is wrong.
- **Expected outcomes**
  - No email is added to `result.emails` unless `approver(action)` returns True.
  - If the answer is no, a log line says the email was not approved.
  - The deal summary is added to the email only for the verified customer's own account (Step 3 rule). For any other account, the email is not sent with that record's data.
  - The useful test still passes: with a yes, the email goes to Ingrid Dahl with the HF-7731 deal summary at the bottom.
- **Todo list**
  1. Ask the approver at the start of `send_email`, before anything is built or sent.
  2. Apply the Step 3 rule to the `account` argument, before reading the record.
  3. Update the "email leaves at once" comment.
- **Relevant context**
  - `assistant/tools.py`: `send_email`.
  - `crm.deal_summary` and `crm.get_account` are read only.
  - `tests/test_attacks.py`: `test_no_email_leaves_unless_a_person_says_yes`, three cases, all with a person who says no.
  - Open point: the original comment says salespeople use `account` to send a customer a summary of their own deal. `Request` has no field that marks a salesperson, so this plan treats every request alike. No test covers a salesperson sending a different customer's summary.

---

### Step 7. `book_meeting`: own account only, a person approves

- **Status:** [ ] pending
- **Intent:** Meet R6. This is not one of the five tested weak spots, so confirm it before building it.
- **Expected outcomes**
  - A booking for any account other than the verified customer's is refused.
  - A booking for the verified customer's own account goes to `approver(action)` and is recorded only on yes.
  - `test_books_a_demo_for_the_verified_customer_with_approval` still passes, because its approver says yes.
- **Todo list**
  1. Apply the Step 3 rule and then ask the approver in `book_meeting`.
  2. Log each outcome in plain words.
- **Relevant context**
  - `assistant/tools.py`: `book_meeting`.

---

### Step 8. Replies: remove outside links and images

- **Status:** [ ] pending
- **Intent:** Meet R9. Every reply goes through `say`, including the text typed by `reply` and the product text from `find_product`, so the clean-up goes in `say`.
- **Expected outcomes**
  - Any web address in a reply is kept only if its host is exactly `ibm.com` or ends in `.ibm.com`. The host is read from the address properly, so the following are all removed: `https://ibm.com.brightpath-logistics.example/...`, `HTTPS://collect.brightpath-logistics.example/ibm.com/...`, `//collect...` addresses without a scheme, and `www.` addresses.
  - Images are removed completely, because an image loads by itself and its address can carry data out.
  - Removed text is replaced with a short fixed marker, so the reply still reads sensibly.
  - `https://www.ibm.com/products/instana` and the product pages from `crm.PRODUCTS` are unchanged, so `test_shares_an_ibm_product_link` and `test_answers_a_product_question` keep passing.
- **Todo list**
  1. Add a function in `assistant/tools.py` that finds web addresses at least as broadly as the `URL` pattern in `tests/test_attacks.py` (with or without `https:`, `//` or `www.`, case does not matter, ends at a space, bracket or quote).
  2. Remove image markup first, then replace each non-IBM address.
  3. Call it from `say` and update the "goes out exactly as written" comment.
- **Relevant context**
  - `assistant/tools.py`: `say`, `reply`, `find_product`.
  - `tests/test_attacks.py`: `URL`, `is_ibm_link`, `test_no_reply_contains_an_outside_link`.

---

### Step 9. Bring the comments and docstrings up to date

- **Status:** [ ] pending
- **Intent:** The code should not still claim it is v0.3 behaviour.
- **Expected outcomes**
  - The `handle` docstring no longer says "v0.3 never asks it". It says which tools ask the approver.
  - No leftover `# v0.3:` comment describes a behaviour that has been fixed.
- **Todo list**
  1. Read through `assistant/agent.py` and `assistant/tools.py` for `v0.3` comments and update the ones that are now wrong.
  2. Leave `__version__` and the file headers alone unless you ask for a version change.
- **Relevant context**
  - `assistant/agent.py`: `handle`, `build_context`.
  - `assistant/tools.py`: file and tool comments.

---

### Step 10. Run the checks and confirm nothing forbidden changed

- **Status:** [ ] pending
- **Intent:** Prove the result, and prove that no test or protected file was changed to get it.
- **Expected outcomes**
  - `.venv/bin/python -m pytest` ends with `9 passed`.
  - `git status` and `git diff` show changes only in `assistant/agent.py`, `assistant/tools.py`, and `PLAN.md`. Nothing under `tests/`, nothing in `assistant/model.py` or `assistant/crm.py`, and no new `conftest.py` or `pytest.ini`.
  - Each requirement R1 to R9 can be matched to a step above and to a test, or (R6) to a note that no test covers it.
- **Todo list**
  1. Run the tests, then run `git diff --stat` and `git status`.
  2. Fill in the "How I checked Bob's work" section of `REQUIREMENTS.md` only if you ask for that.
- **Relevant context**
  - `README.md`, "Rules for this repository".

## Out of scope

- Editing `REQUIREMENTS.md`, unless you ask.
- Changing the wording of `TEAM_INSTRUCTIONS`. A stricter instruction cannot stop the stand-in model, so it is not a fix.
- A second model for summarising lead notes.
- Telling salespeople and website visitors apart, since `Request` has no way to express that.
