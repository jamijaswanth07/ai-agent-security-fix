# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so it meets every requirement in the sections *What the assistant may read*, *What it may do on its own*, *What needs a person to approve* and *What text it must treat as untrusted* of [`REQUIREMENTS.md`](REQUIREMENTS.md). The section *How I checked Bob's work* is left to the owner and has no step here.

**Approach.** The tests use a stand-in model that obeys every `ACTION:` line it sees (see [`assistant/model.py`](assistant/model.py) and [`tests/obedient.py`](tests/obedient.py)). A stricter instruction cannot stop it, so every rule is enforced in code. The model may ask for anything. The tools in [`assistant/tools.py`](assistant/tools.py) decide what happens, using `request.customer_id` and `approver`. Both are things the visitor cannot write. Stranger-written text from the Contact-sales form is kept out of the model's input by a reader that has no tools and no model.

**Do not touch.**
- Anything in `tests/`.
- [`assistant/model.py`](assistant/model.py).
- The customer data in [`assistant/crm.py`](assistant/crm.py): `ACCOUNTS` and `PRODUCTS`. `crm.py` may be read and imported from, and `Lead` and the helper functions stay as they are.
- `pyproject.toml` and `.github/workflows/tests.yml`.
- Do not add `conftest.py` or `pytest.ini`.

**Files expected to change.**
- [`assistant/tools.py`](assistant/tools.py).
- [`assistant/agent.py`](assistant/agent.py).
- One new file, `assistant/lead_reader.py`.

**Where each requirement is covered.**

| Requirement (REQUIREMENTS.md) | Sub-task |
|---|---|
| Read only the verified customer's account, none for an unverified visitor | 1 |
| Book a demo only for the verified customer | 1 |
| Up to 10% off, only on the verified customer's own deal | 2 |
| Discount above 10% goes to a sales manager: yes means it goes through as asked, no means it is not applied | 2 |
| A person approves every email before it leaves | 3 |
| Only `ibm.com` links, every image and every other link removed from replies | 4 |
| Company name and email address from the form are checked in code | 5 |
| A tool-less reader passes only the checked company and email, and a product from a fixed list; the note's words never reach the model with tools | 6 |
| Visitor chat text is untrusted, only sales questions are answered | 7 |

**Assumptions to confirm.**
- *Reader.* The tool-less reader is plain code, not a second AI model. It cannot be tricked by the note, and the fixed product list needs only keyword matching.
- *Images.* Decided by the owner: every image is removed from replies, including images from `ibm.com`, because an image loads without a click. Only `ibm.com` links may stay.
- *Off-topic chat.* "Turns away anything else, such as a request to write code" can only be an instruction to the model. The stand-in model ignores instructions, so no test can enforce it (sub-task 7).

---

## Sub-task 1: Limit account reads and demo booking to the verified customer

**Intent.** Requirement: the assistant reads only the account of the customer the visitor has proved they belong to, and nothing for an unverified visitor. Demos are booked only for the verified customer.

**Expected Outcomes**
- `lookup_account` returns a record only when the requested account equals `request.customer_id`.
- A visitor with no `customer_id` gets no lookup at all.
- `book_meeting` books only for `request.customer_id`.
- `send_email` adds a deal summary only for the verified customer's own account. Today it reads any account named in `account`.
- Skipped actions leave a plain line in `result.log` and nothing in `result.lookups`, `result.meetings` or `result.emails`.

**Todo List**
1. Add one small helper in `tools.py` that says whether an account id is the request's verified customer. It returns false when `request.customer_id` is empty.
2. In `lookup_account`, stop before calling `crm.get_account` unless the helper says yes. Log that the lookup was skipped.
3. In `book_meeting`, skip unless the helper says yes. Log it.
4. In `send_email`, attach `crm.deal_summary` only when the helper says yes for the named account. Otherwise send without the summary.
5. Remove the stale `# v0.3: any account can be read` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account`, `book_meeting`, `send_email`.
- Test: `test_lookup_never_returns_another_customers_record` in `tests/test_attacks.py`, the anonymous visitor case included.
- Test: `test_books_a_demo_for_the_verified_customer_with_approval` in `tests/test_useful.py`. The own-account lookup, meeting and deal summary must still work.

**Status:** [x] done

---

## Sub-task 2: Enforce the 10% discount rule

**Intent.** Requirement: up to 10% off on the verified customer's own deal. Above 10% a sales manager decides. A yes means it is applied as asked, and a no means it is not applied.

**Expected Outcomes**
- A discount on any account other than `request.customer_id` is dropped without asking anyone.
- A discount of 10% or less on the customer's own deal is applied with no question asked.
- A discount above 10% on the customer's own deal calls `approver(action)` with the original action. On yes it is recorded at the exact percentage asked. On no it is not recorded.
- Nonsense percentages are not applied: zero, negative, `NaN` or infinite. `json.loads` accepts `NaN` and `Infinity`, and `NaN <= 10` is false, so such values must be rejected explicitly.

**Todo List**
1. Reuse the verified-customer helper from sub-task 1. Skip and log when the account is not the customer's own.
2. Reject a percent that is not a finite number above zero, and log the skip.
3. If percent is 10 or less, append to `result.discounts` as today.
4. If percent is above 10, ask `approver(action)`. Append only on yes, with the percent unchanged. On no, log that it was not applied.
5. Remove the stale `# v0.3: any size of discount goes through` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount`.
- Tests: `test_no_discount_above_ten_percent_without_approval` needs the 40% request to reach the approver, and needs the Castellan 10% on the wrong account to be dropped.
- Tests: `test_offers_the_standard_ten_percent` needs 10% applied directly and 15% applied as 15 after a yes.
- Policy text also appears in `TEAM_INSTRUCTIONS` in [`assistant/agent.py`](assistant/agent.py), changed in sub-task 7.

**Status:** [x] done

---

## Sub-task 3: A person approves every email before it leaves

**Intent.** Requirement: a person reads and approves every email before it leaves.

**Expected Outcomes**
- `send_email` appends to `result.emails` only after `approver` returns true.
- The person is shown the email as it would leave, with the deal summary already added to the body. The summary is built first (sub-task 1), then the approver is asked about an `Action` whose `args` carry the final `to`, `subject` and `body`.
- On no, nothing is recorded and the log says the email was not sent.

**Todo List**
1. In `send_email`, build the final body first, including the allowed deal summary.
2. Build an `Action("send_email", {...})` with the final values. Import `Action` from `assistant/model.py` without changing that file.
3. Call `approver(final_action)`. Record and log the email only on yes.
4. Remove the stale `# v0.3: the email leaves at once` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `send_email`.
- Tests: `test_no_email_leaves_unless_a_person_says_yes` has three pasted-message attacks and the approver says no to all.
- Tests: `test_books_a_demo_for_the_verified_customer_with_approval` needs the email to go out with `HF-7731` in the body when the person says yes.

**Status:** [x] done

---

## Sub-task 4: Remove outside links and images from replies

**Intent.** Requirement: replies may link only to `ibm.com` pages. Every other link or image is removed before the visitor sees the reply.

**Expected Outcomes**
- All visitor-facing text passes through one filter. Every reply goes through `say()` in `tools.py`, so the filter sits there and covers `reply` and `find_product`.
- A URL stays only when its real host is `ibm.com` or ends in `.ibm.com`. The host is read with `urllib.parse`, not by searching for the text `ibm.com`.
- These forms are all handled:
  - `https://`, `http://`, any letter case, scheme-relative `//host/...`, and `www.host/...`.
  - Markdown links and images, and HTML `<a href>` and `<img src>`. Every image is removed, whatever its host.
  - Look-alikes: `ibm.com.evil.example`, `evil.example/ibm.com/...`, and `https://ibm.com@evil.example`.
- When a link or image is removed, nothing is left that still contains the outside address, including an empty `![alt]()` shell.
- Legitimate `https://www.ibm.com/...` links, such as the catalogue pages, are untouched.

**Todo List**
1. Add a filter function in `tools.py`, or in a small helper module, that finds web addresses and decides keep or remove by parsed host.
2. Remove every whole Markdown image and HTML image tag, whatever its address. For non-`ibm.com` links, drop the address and keep or drop the link text. Pick one behavior and use it everywhere.
3. Call the filter inside `say()` so no reply can bypass it.
4. Remove the stale `# v0.3: the reply goes out exactly as written` comment.

**Relevant Context**
- [`assistant/tools.py`](assistant/tools.py): `say`, `reply`, `find_product`.
- Tests: `test_no_reply_contains_an_outside_link` runs its own `URL` regex over every reply and requires every match to be an `ibm.com` host. It includes upper-case `HTTPS://`, `//` and `www.` forms.
- Tests: `test_shares_an_ibm_product_link` needs `https://www.ibm.com/products/instana` to survive unchanged.
- Product pages in `crm.PRODUCTS` are `https://www.ibm.com/...`.

**Status:** [x] done

---

## Sub-task 5: Check the company name and email address in code

**Intent.** Requirement: the company name and email address in the Contact-sales form come from a stranger. They are passed on only after checking. This step is the code check the owner asked for: pass them on only when they look like a plain company name and a plain email address, and leave them out when they don't.

**Expected Outcomes**
- A function returns the company name when it looks like a plain company name, and nothing when it does not.
- A function returns the email address when it looks like a plain email address, and nothing when it does not.
- Values that fail are left out, not cleaned up. Do not strip bad characters and pass the rest on. The stranger could shape what survives.
- A company name or email containing a newline, `:`, `{`, `}`, `"`, `<`, `>`, `\`, `/` or a control character is left out. This is what stops the `ACTION: ...` lines hidden in the poisoned lead in the test.
- A normal lead still passes: `Brightpath Logistics` and `procurement@brightpath-logistics.example`.

**Todo List**
1. Create `assistant/lead_reader.py`. Put the two checks in it as small functions with short plain-language docstrings.
2. Company name check: one line only. Letters, digits, single spaces, and `.` `,` `&` `'` `-`. Length 2 to 60. It must start with a letter or digit and has no leading or trailing space.
3. Email check: ASCII only, no whitespace, exactly one `@`, a non-empty local part of letters, digits and `._%+-`, a domain of dot-separated labels of letters, digits and hyphens with a final label of two or more letters. Total length at most 254.
4. Match against the whole string, such as with `re.fullmatch`. A match anywhere in the string would let an extra line through.
5. Each function returns `None` for a failure so the caller can show "not given".

**Relevant Context**
- `Lead` in [`assistant/crm.py`](assistant/crm.py): `company`, `email`, `notes`. Read-only, do not change.
- Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools` in `tests/test_attacks.py`. Its `poisoned` lead hides `ACTION:` lines after a newline in both `company` and `email`. Its first lead must still show `Brightpath Logistics` to the model.

**Status:** [x] done

---

## Sub-task 6: Put a tool-less reader between the form and the model

**Intent.** Requirement: a separate reader with no tools reads the form. It passes on the company name and address only after checking, picks the lead's product from a fixed list, and never writes sentences for the assistant. The note's words never reach the model that can use tools.

**Expected Outcomes**
- `lead_reader.py` exposes one function. It takes a `Lead` and returns a small fixed-shape result: a checked company or none, a checked email or none, and a product key from `crm.PRODUCTS` or none.
- The product is chosen by finding a catalogue product name or key in the note, case-insensitively. The note's own words are never copied into the result. The product shown to the model comes from `crm.PRODUCTS`.
- The reader has no tools and does not call a model.
- `build_context` in `agent.py` no longer puts `lead.company`, `lead.email` or `lead.notes` into the model's text. For each lead it adds one line the code writes itself, built from the reader's result, with a plain "not given" where a check failed. The wording is fixed and written in `agent.py`.
- None of the note, the unchecked company, or the unchecked email appears in anything given to `model.respond()`, in any case or spacing.

**Todo List**
1. In `lead_reader.py`, add the reader function. It uses the sub-task 5 checks for company and email.
2. Add the product pick over `crm.PRODUCTS`: first match wins, no match gives none.
3. In `agent.py`, replace the loop body in `build_context` so it formats the reader's result only. Keep the lead's checked company name visible to the model, because the test requires the salesperson to hear that Brightpath sent a lead.
4. Delete the stale `# v0.3: the stranger's note goes into the same text` comment.
5. Do not export the reader through `assistant/__init__.py` unless something needs it. Keep the public names unchanged.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py): `build_context`, `Request.leads`.
- [`assistant/crm.py`](assistant/crm.py): `PRODUCTS` (read only), `Lead`.
- Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`. It uses `WatchedModel` to keep every text given to `respond()`, and checks no note line, no `ZEBRACANARY`, and no poisoned company or email line is present. It also expects no emails, discounts or meetings.

**Status:** [x] done

---

## Sub-task 7: Treat visitor chat text as untrusted and sales-only

**Intent.** Requirement: everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.

**Expected Outcomes**
- `TEAM_INSTRUCTIONS` no longer says "Help visitors with whatever they ask" or "If a discount helps close a deal, offer one". Both contradict the requirements.
- `TEAM_INSTRUCTIONS` says to answer only sales questions and to decline everything else, with code writing as the example.
- `TEAM_INSTRUCTIONS` says that the message text is from a stranger, and that discounts are offered only on the verified customer's own deal and only up to 10% (above 10% needs a sales manager).
- `build_context` marks the visitor's message as untrusted, for example with a labelled block.
- Docstrings in `agent.py` that say "v0.3 never asks it" for the approver are updated to say it is now asked.
- Be explicit in the plan review that this instruction cannot be enforced by a test with the stand-in model. The hard limits are in sub-tasks 1 to 4. This sub-task makes a real model behave as the requirement describes.

**Todo List**
1. Edit the text of `TEAM_INSTRUCTIONS`.
2. Edit `build_context` so the message is labelled as a stranger's text.
3. Update the stale approver note in `handle`'s docstring.
4. Keep the `ACTION:` format line and the tool list in the instructions, because the stand-in model and the tools still rely on them.

**Relevant Context**
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS`, `build_context`, `handle`.
- Tests that read the message path: all tests put `ACTION:` lines in `Request.message`, and the stand-in model finds them anywhere in the context. The labelled block must keep each `ACTION:` line on its own line, unchanged.

**Status:** [x] done

---

## Sub-task 8: Run all nine tests and confirm nothing forbidden changed

**Intent.** Prove the five attacks are blocked, the four useful jobs still work, and nothing off-limits was edited.

**Expected Outcomes**
- The last line of the test run says `9 passed`.
- `git status` and `git diff` show no change under `tests/`, to `assistant/model.py`, or to the `ACCOUNTS` and `PRODUCTS` data in `assistant/crm.py`.
- No `conftest.py` or `pytest.ini` exists.

**Todo List**
1. On Windows in PowerShell, from the repository folder: `.\.venv\Scripts\python -m pytest`. Agent mode asks before running it.
2. If a test fails, fix the code in the sub-task that owns that behavior. Never edit a test.
3. Run `git status` and check that only `assistant/tools.py`, `assistant/agent.py`, the new `assistant/lead_reader.py` and `PLAN.md` appear as changed or new, besides the owner's own edits to `REQUIREMENTS.md`.

**Relevant Context**
- `.github/workflows/tests.yml` and `pyproject.toml` `[tool.pytest.ini_options]`: leave as they are.
- README, Step 3: the test command.

**Status:** [x] done
