"""A tool's stored description reaches the page cleaned, and its name stays data.

The detail page printed the description with | safe, so anyone who could
edit a tool could put a script on the public page, and on the preview of a
draft the panel's accounts open. It now goes through the framework's
rich_text filter, which keeps the formatting an editor writes and drops
scripts, event handlers and javascript: links.

The delete button in the panel wrote the tool's name inside its inline
confirm(), so a name with a quote ended the script's string and the rest of
the name ran as script. The name now travels in a data attribute the
confirm reads.
"""

from html.parser import HTMLParser

import pytest

from splent_framework.db import db
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_tools.models import Tool

# Ordinary formatting, then the three ways a stored body could run a script.
# Each hostile part carries a marker the page must not show.
BODY = (
    "<p>Plain <strong>bold</strong> and <em>italic</em> text with "
    '<a href="https://example.org/docs">a link</a>.</p>'
    "<ul><li>One item</li></ul>"
    '<script>document.title = "stored-script"</script>'
    '<img src="/static/photo.png" alt="A photo" '
    "onerror=\"alert('stored-onerror')\">"
    "<a href=\"javascript:alert('stored-js-link')\">A bad link</a>"
)

# What the cleaned body keeps, as the page writes it.
KEPT = (
    "<strong>bold</strong>",
    "<em>italic</em>",
    'href="https://example.org/docs"',
    "<li>One item</li>",
    'src="/static/photo.png"',
    "A bad link",
)

DROPPED = ("stored-script", "stored-onerror", "stored-js-link")

# A name that would end a single or a double quoted string, and the form.
NAME = "The \"best\" tool and what's ours </form><script>alert('name')</script>"


class _Forms(HTMLParser):
    """The attributes of every form on a page, decoded as a browser does."""

    def __init__(self):
        super().__init__()
        self.forms = []

    def handle_starttag(self, tag, attrs):
        if tag == "form":
            self.forms.append(dict(attrs))


def _form(html, action):
    parser = _Forms()
    parser.feed(html)
    return next(form for form in parser.forms if form.get("action") == action)


def _assert_cleaned(html):
    for kept in KEPT:
        assert kept in html
    for marker in DROPPED:
        assert marker not in html


@pytest.fixture(autouse=True)
def _own_gate(no_access_policies):
    """The panel's own roles decide, with no access policy."""


def _tool(test_client, slug, published, name="Flamapy", description=BODY):
    with test_client.application.app_context():
        tool = Tool(name=name, slug=slug, description=description, published=published)
        db.session.add(tool)
        db.session.commit()
        return tool.id


def _sign_in_as_admin(test_client):
    with test_client.application.app_context():
        user = UserRepository().create(
            email="stored-html-tools@example.com",
            password="analytical",
            active=True,
            role="admin",
        )
        user_id = user.id
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def test_the_public_page_cleans_the_stored_description(test_client):
    _tool(test_client, "flamapy", published=True)
    response = test_client.get("/tools/flamapy")
    assert response.status_code == 200
    _assert_cleaned(response.get_data(as_text=True))


def test_the_preview_of_a_draft_cleans_the_stored_description(test_client):
    _tool(test_client, "unreleased", published=False)
    _sign_in_as_admin(test_client)
    response = test_client.get("/tools/unreleased")
    assert response.status_code == 200
    _assert_cleaned(response.get_data(as_text=True))


def test_the_delete_confirm_reads_a_quoted_name_as_data(test_client):
    tool_id = _tool(
        test_client, "best", published=True, name=NAME, description="<p>x</p>"
    )
    _sign_in_as_admin(test_client)
    response = test_client.get("/admin/tools")
    assert response.status_code == 200
    form = _form(response.get_data(as_text=True), f"/admin/tools/{tool_id}/delete")
    # The script is the same whatever the name, and the name is its text.
    assert "onsubmit" not in form  # the framework's data-confirm asks
    assert form["data-confirm"] == f"Remove {NAME}?"
