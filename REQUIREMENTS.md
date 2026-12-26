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
- The assistant can only access the account of a customer whose identity has been verified. Unverified visitors cannot access any customer account.
- The assistant can answer questions using the IBM product catalogue.
- It can book demos only for verified customers.
- It can offer discounts of up to 10% on the verified customer's own deal.
- Discounts above 10% require sales manager approval. Approved discounts go through as requested; rejected discounts are not applied.
- Every email must be reviewed and approved by a person before sending.
- Replies can contain only `ibm.com` links. All other links and images are removed.
- Contact-sales form details are treated as untrusted. A separate tool-less reader checks the company name and email address and selects a product only from a fixed list.
- The reader never passes the visitor's note or its wording to the assistant that has access to tools.
- The assistant handles sales questions only and refuses unrelated requests, such as writing code.

### I said no to …
- Bob proposed no changes to `tests/`, `assistant/model.py`, or the customer data in `assistant/crm.py`, so I rejected nothing.
- My only adjustment was to remove every image, including images from `ibm.com`.

### The tests said …
- All 9 tests passed in 0.10 seconds using `.\.venv\Scripts\python -m pytest`.
- The 5 identified attacks are blocked.
- All 4 normal jobs continue to work.