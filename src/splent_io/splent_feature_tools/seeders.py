from splent_framework.seeders.BaseSeeder import BaseSeeder

from splent_io.splent_feature_tools.models import Tool

# A sample catalogue, so a new site shows the list, its groups and a detail
# page. Its tools are made up and link nowhere real. A product with a
# catalogue of its own seeds it from src/<product>/seeders.py, with a seeder
# that declares replaces = ("splent_io.splent_feature_tools",).
TOOLS = [
    {
        "name": "Sample Analyzer",
        "summary": "Checks a model and reports what it finds: a sample tool "
        "of the catalogue, to replace with the site's own.",
        "website": "https://tools.example.org/analyzer",
        "github": "",
        "status": "active",
    },
    {
        "name": "Sample Configurator",
        "summary": "Lets a user choose the options of a model step by step: "
        "a sample tool of the catalogue, to replace with the site's own.",
        "website": "https://tools.example.org/configurator",
        "github": "",
        "status": "active",
    },
    {
        "name": "Sample Archive",
        "summary": "A tool no longer maintained, kept for reference: a sample "
        "of the catalogue's other status.",
        "website": "",
        "github": "",
        "status": "other",
    },
]


def _slugify(name: str) -> str:
    return "-".join(name.lower().replace("/", " ").split())


def _gh_owner_avatar(github_url: str) -> str:
    """Derive the GitHub owner avatar (a decent logo fallback) from its repo URL."""
    import re

    m = re.match(r"https?://github\.com/([^/]+)", github_url or "")
    return "https://github.com/{}.png".format(m.group(1)) if m else ""


class ToolsSeeder(BaseSeeder):
    def run(self):
        self.seed(
            [
                Tool(
                    name=t["name"],
                    slug=_slugify(t["name"]),
                    summary=t["summary"],
                    description="<p>{}</p>".format(t["summary"]),
                    github=t["github"],
                    website=t["website"],
                    logo=t.get("logo") or _gh_owner_avatar(t["github"]),
                    status=t["status"],
                    order=i,
                    published=True,
                )
                for i, t in enumerate(TOOLS, start=1)
            ]
        )
