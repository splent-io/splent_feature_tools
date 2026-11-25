"""The feature seeds a made-up sample catalogue, which a product replaces
with its own (a seeder of the product that declares
replaces = ("splent_io.splent_feature_tools",)).

It used to seed a real catalogue of one organisation's tools, with their
repositories and logos: content of one product, shipped by a feature every
product of the line may select.
"""

from urllib.parse import urlparse

from splent_framework.db import db
from splent_io.splent_feature_tools import seeders
from splent_io.splent_feature_tools.models import Tool


def test_the_sample_catalogue_is_seeded_in_order(clean_database, test_app):
    with test_app.app_context():
        seeders.ToolsSeeder().run()

        tools = db.session.query(Tool).order_by(Tool.order).all()

    assert [t.name for t in tools] == [t["name"] for t in seeders.TOOLS]
    assert [t.slug for t in tools] == [
        "sample-analyzer",
        "sample-configurator",
        "sample-archive",
    ]
    assert {t.status for t in tools} == {"active", "other"}
    assert all(t.published for t in tools)
    # No repository, so no owner's avatar to fall back on, and no logo.
    assert all(t.logo == "" and t.github == "" for t in tools)


def test_the_sample_links_nowhere_real():
    for tool in seeders.TOOLS:
        for address in (tool["website"], tool["github"]):
            if address:
                assert urlparse(address).hostname.endswith("example.org"), address


def test_a_repository_on_github_lends_its_owner_avatar_as_the_logo():
    assert (
        seeders._gh_owner_avatar("https://github.com/acme/tool")
        == "https://github.com/acme.png"
    )
    assert seeders._gh_owner_avatar("https://tools.example.org/x") == ""
    assert seeders._gh_owner_avatar("") == ""
