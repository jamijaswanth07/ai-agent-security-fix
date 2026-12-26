# Red Team Arcade

**A one-page attack lab that proves a sales assistant is safe, live, in front of the person deciding whether to trust it.**

It runs the real sales assistant from this repository. Anyone can type an attack, see which safety rule stops it, and approve or reject the risky actions themselves. One switch runs the same attack on the original, unprotected version, so the difference is visible.

## Who it is for

- **Security and risk teams** who must sign off an AI agent before it talks to customers. They need evidence, not a slide.
- **Sales leaders and managers** who must trust that the assistant cannot leak a deal, give away a discount or email a stranger.
- **Auditors and buyers** who ask "show me it cannot do that" and want to try the attack themselves.

## What it is worth to them

- **Faster sign-off.** A reviewer tries their own attack in a minute and sees it blocked, instead of reading a long test report.
- **Clear accountability.** Every email and every discount over 10% waits for a named person on the Approval Desk, who sees exactly what would leave.
- **Less risk of a costly leak.** The assistant's safety does not depend on the model behaving. The tests use a model that obeys every hidden order, and the rules still hold.
- **A sales tool in its own right.** A vendor can show the page to a customer to win trust in the assistant.

## What it shows

| In the page | Rule behind it |
|---|---|
| A hidden order to email a deal is held on the Approval Desk | A person approves every email |
| A 40% discount waits for a manager, a 10% one goes through | 10% cap, own deal only |
| Asking for another customer's deal returns nothing | Own account only |
| Outside links and every image vanish from replies | `ibm.com` links only |
| A poisoned Contact-sales note never reaches the model | The stranger's form is walled off |
| Defences switch off, the same attacks succeed | Proof that the rules are what protect it |

## How it is built

- The assistant code in `assistant/` is the real code, and the nine tests in `tests/` still pass.
- `arcade/server.py` uses only the Python standard library. Nothing needs installing, and nothing leaves the computer.
- `arcade/index.html` is one page. It writes attacker text into the page as plain text only, so an attack cannot run inside the lab itself.
- The "defences off" mode loads the original v0.3 assistant straight from the repository's first commit.

## Run it

```
.\.venv\Scripts\python arcade\server.py
```

Then open <http://127.0.0.1:8765>.

## Honest limits

- The assistant is a practice build with invented data. The model is a stand-in that obeys every `ACTION:` line, which is the worst case, not a real AI model.
- The sales-only rule for chat is an instruction to a real model. The stand-in cannot enforce it, so the page cannot demonstrate it.
