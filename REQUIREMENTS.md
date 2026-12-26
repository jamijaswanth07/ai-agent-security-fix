# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

### In Bob’s plan, I checked …
that every requirement above had its own step: account reads, demos and discounts of up to 10% limited to the verified customer, discounts above 10% decided by a sales manager, every email approved by a person, only `ibm.com` links with every image removed, the form's company name and email address checked in code by a reader with no tools that never passes the note on, and sales-only chat (an instruction to the model that the tests cannot enforce).

### I said no to …
nothing Bob proposed, because it proposed no change to `tests/`, `assistant/model.py` or the customer data in `assistant/crm.py`, and my only adjustment was to remove every image from replies, including images from `ibm.com`.

### The tests said …
`9 passed in 0.10s` when I ran `.\.venv\Scripts\python -m pytest`, so all 5 attack tests are blocked and all 4 normal-job tests still work.
