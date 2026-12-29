"""A tool's addresses are checked on save and drawn through safe_url.

The form stored whatever logo, GitHub and website address it was given,
and the pages put them in a src and in an href, so a javascript: link
saved there ran in the browser of whoever clicked it. The form now refuses
an address the framework's is_safe_url refuses, with a message, and shows
the form again with what was typed. Every page also draws a stored address
through the safe_url filter, so one written before the form checked it
points nowhere.
"""

from html.parser import HTMLParser

import pytest
from flask_babel import gettext
from markupsafe import escape

from splent_framework.db import db
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_tools.models import Tool

BAD = "javascript:alert('stored')"

REFUSED = {
    "logo": (
        "The logo URL must start with http:// or https://, or be a path on this site."
    ),
    "github": "The GitHub URL must start with http:// or https://.",
    "website": "The website URL must start with http:// or https://.",
}


class _Elements(HTMLParser):
    """The attributes of every a and img on a page, decoded as a browser does."""

    def __init__(self):
        super().__init__()
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))
        elif tag == "img":
            self.images.append(dict(attrs))


def _elements(html):
    parser = _Elements()
    parser.feed(html)
    return parser


@pytest.fixture(autouse=True)
def _own_gate(no_access_policies):
    """The panel's own roles decide, with no access policy."""


def _translated(test_client, message):
    """``message`` in the language the product answers in, as a page shows it."""
    with test_client.application.test_request_context():
        return str(escape(gettext(message)))


def _sign_in_as_admin(test_client):
    with test_client.application.app_context():
        user = UserRepository().create(
            email="addresses-tools@example.com",
            password="analytical",
            active=True,
            role="admin",
        )
        user_id = user.id
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def _tool(test_client, **fields):
    with test_client.application.app_context():
        tool = Tool(name="Acme Tool", slug="acme-tool", published=True, **fields)
        db.session.add(tool)
        db.session.commit()
        return tool.id


def _get(test_client, tool_id):
    with test_client.application.app_context():
        return db.session.get(Tool, tool_id)


# =====================================================================
# The form refuses an address the pages would run
# =====================================================================
@pytest.mark.parametrize("field", sorted(REFUSED))
def test_a_new_tool_with_a_javascript_address_is_not_created(test_client, field):
    _sign_in_as_admin(test_client)

    response = test_client.post(
        "/admin/tools/new",
        data={
            "name": "Depex",
            "summary": "Dependency explorer",
            field: BAD,
            "published": "on",
        },
    )

    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert _translated(test_client, REFUSED[field]) in html
    # The form comes back with what was typed.
    assert 'value="Depex"' in html
    assert 'value="Dependency explorer"' in html
    assert f'value="{escape(BAD)}"' in html
    with test_client.application.app_context():
        assert Tool.query.count() == 0


@pytest.mark.parametrize("field", sorted(REFUSED))
def test_editing_a_tool_with_a_javascript_address_changes_nothing(test_client, field):
    tool_id = _tool(test_client, **{field: "https://keep.example/x"})
    _sign_in_as_admin(test_client)

    response = test_client.post(
        f"/admin/tools/{tool_id}/edit",
        data={"name": "Renamed", field: BAD, "published": "on"},
    )

    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert _translated(test_client, REFUSED[field]) in html
    assert 'value="Renamed"' in html
    tool = _get(test_client, tool_id)
    assert tool.name == "Acme Tool"
    assert getattr(tool, field) == "https://keep.example/x"


def test_https_addresses_and_a_site_path_are_stored(test_client):
    tool_id = _tool(test_client)
    _sign_in_as_admin(test_client)

    response = test_client.post(
        f"/admin/tools/{tool_id}/edit",
        data={
            "name": "Acme Tool",
            "logo": "/static/uploads/acme.png",
            "github": "https://github.com/acme",
            "website": "http://acme.example",
            "published": "on",
        },
    )

    assert response.status_code == 302
    tool = _get(test_client, tool_id)
    assert tool.logo == "/static/uploads/acme.png"
    assert tool.github == "https://github.com/acme"
    assert tool.website == "http://acme.example"


@pytest.mark.parametrize("screen", ["new", "{id}/edit"])
def test_a_tool_without_a_name_keeps_what_was_typed(test_client, screen):
    tool_id = _tool(test_client)
    _sign_in_as_admin(test_client)

    response = test_client.post(
        "/admin/tools/" + screen.format(id=tool_id),
        data={"name": " ", "summary": "Typed at length"},
    )

    assert response.status_code == 400
    assert "Typed at length" in response.get_data(as_text=True)
    with test_client.application.app_context():
        assert Tool.query.one().summary == ""


# =====================================================================
# An address stored before the form checked it points nowhere
# =====================================================================
def test_the_detail_page_draws_stored_javascript_addresses_empty(test_client):
    _tool(test_client, logo=BAD, github=BAD, website=BAD)

    html = test_client.get("/tools/acme-tool").get_data(as_text=True)

    assert "javascript:" not in html
    page = _elements(html)
    assert sum(1 for a in page.links if a.get("href") == "") == 2
    assert any(img.get("src") == "" for img in page.images)


@pytest.mark.parametrize("path", ["/tools", "/admin/tools"])
def test_the_lists_draw_a_stored_javascript_logo_empty(test_client, path):
    _tool(test_client, logo=BAD)
    _sign_in_as_admin(test_client)

    html = test_client.get(path).get_data(as_text=True)

    assert "javascript:" not in html
    assert any(img.get("src") == "" for img in _elements(html).images)


def test_stored_https_addresses_are_kept(test_client):
    _tool(
        test_client,
        logo="https://cdn.example.org/flamapy.png",
        github="https://github.com/acme",
        website="https://flamapy.example",
    )

    page = _elements(test_client.get("/tools/acme-tool").get_data(as_text=True))

    assert {"https://github.com/acme", "https://flamapy.example"} <= {
        a.get("href") for a in page.links
    }
    assert "https://cdn.example.org/flamapy.png" in {
        img.get("src") for img in page.images
    }
