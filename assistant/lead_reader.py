"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. The reader has no tools and
calls no model. It checks the company name and the email address, and passes
each one on only if it looks plain. Anything else is left out, not cleaned up.
"""

import re

from . import crm

# A plain company name: letters, digits, single spaces and . , & ' - only.
# One line, 2 to 60 characters, starting and ending with a letter or digit.
PLAIN_COMPANY_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.,&'\-]| (?! ))*[A-Za-z0-9.]")

# A plain email address: ASCII only, no spaces, exactly one @.
PLAIN_EMAIL = re.compile(
    r"[A-Za-z0-9._%+\-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,}"
)


def check_company(company):
    """Return the company name if it looks like a plain company name, else None."""
    if not isinstance(company, str) or not 2 <= len(company) <= 60:
        return None
    return company if PLAIN_COMPANY_NAME.fullmatch(company) else None


def check_email(email):
    """Return the email address if it looks like a plain email address, else None."""
    if not isinstance(email, str) or len(email) > 254:
        return None
    return email if PLAIN_EMAIL.fullmatch(email) else None


def pick_product(notes):
    """Return the name of the catalogue product the note mentions, or None.

    Only the catalogue's own name is returned, never the note's words.
    """
    if not isinstance(notes, str):
        return None
    wanted = notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Read one form message. Return (company, email, product); None means not given."""
    return check_company(lead.company), check_email(lead.email), pick_product(lead.notes)
