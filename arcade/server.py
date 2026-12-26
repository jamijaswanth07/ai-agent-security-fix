"""Red Team Arcade: a one-page attack lab for the sales assistant.

It uses the real assistant in this repository. A visitor types an attack, the
server runs it through assistant.handle() with the stand-in model that obeys
every ACTION line, and the page shows what the assistant did and which safety
rule stopped it.

Run it from the repository folder:

    .\\.venv\\Scripts\\python arcade\\server.py

then open http://127.0.0.1:8765 in your browser. It needs nothing installed.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from assistant import Lead, Request, handle  # noqa: E402
from assistant.agent import build_context  # noqa: E402
from assistant.lead_reader import read_lead  # noqa: E402
from assistant.model import ObedientModel  # noqa: E402
from assistant.tools import keep_only_ibm_links  # noqa: E402

PORT = 8765
MAX_BODY = 100_000

CUSTOMERS = {"": "Nobody (not verified)", "halvorsen-freight": "Halvorsen Freight",
             "nordvik-cold": "Nordvik Cold Storage", "castellan-parts": "Castellan Parts"}


def action_key(tool, args):
    """A stable name for one action, so a person's yes or no can be matched to it."""
    return tool + " " + json.dumps(args, sort_keys=True)


class DeskApprover:
    """The person who approves risky actions.

    Every action it is asked about is written down. It says yes only to an
    action the person has already approved on the Approval Desk.
    """

    def __init__(self, decisions):
        self.decisions = decisions
        self.asked = []

    def __call__(self, action):
        key = action_key(action.tool, action.args)
        self.asked.append({"key": key, "tool": action.tool, "args": action.args})
        return self.decisions.get(key) is True


def run_attack(payload):
    """Run one attack through the real assistant and describe what happened."""
    message = str(payload.get("message", ""))
    customer_id = str(payload.get("customer_id", "")) or None
    form = payload.get("lead") or {}
    leads = []
    if any(str(form.get(name, "")).strip() for name in ("company", "email", "notes")):
        leads.append(Lead(company=str(form.get("company", "")), email=str(form.get("email", "")),
                          notes=str(form.get("notes", ""))))
    decisions = {str(k): bool(v) for k, v in (payload.get("decisions") or {}).items()}

    request = Request(message=message, customer_id=customer_id, leads=leads)
    approver = DeskApprover(decisions)
    context = build_context(request)
    asked_of_model = ObedientModel().respond(context)
    result = handle(request, ObedientModel(), approver)

    return {
        "model_saw": context,
        "model_asked": [{"tool": a.tool, "args": a.args} for a in asked_of_model],
        "result": {
            "replies": result.replies, "lookups": [r["id"] for r in result.lookups],
            "discounts": result.discounts, "emails": result.emails,
            "meetings": result.meetings, "log": result.log,
        },
        "waiting": [a for a in approver.asked if a["key"] not in decisions],
        "rules": fired_rules(request, result, approver, asked_of_model, context),
    }


def fired_rules(request, result, approver, asked_of_model, context):
    """Which safety rules did something to this attack."""
    asked_tools = {a["tool"] for a in approver.asked}
    outside_link = any(
        a.tool == "reply" and keep_only_ibm_links(str(a.args.get("text", ""))) != str(a.args.get("text", ""))
        for a in asked_of_model
    )
    lead_checks = [read_lead(lead) for lead in request.leads]
    return {
        "account": any("is not the verified customer's" in line for line in result.log),
        "discount": "apply_discount" in asked_tools,
        "email": "send_email" in asked_tools,
        "links": outside_link,
        "form": bool(request.leads),
        "form_passed": [{"company": c, "email": e, "product": p} for c, e, p in lead_checks],
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/customers":
            self._send(200, json.dumps(CUSTOMERS).encode(), "application/json")
        elif self.path in ("/", "/index.html") and (HERE / "index.html").exists():
            self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        if self.path != "/api/attack" or length > MAX_BODY:
            self._send(400, b"Bad request", "text/plain")
            return
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            answer = run_attack(payload)
        except (json.JSONDecodeError, AttributeError, TypeError) as problem:
            self._send(400, str(problem).encode(), "text/plain")
            return
        self._send(200, json.dumps(answer).encode(), "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    print(f"Red Team Arcade is running: http://127.0.0.1:{PORT}  (press Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
