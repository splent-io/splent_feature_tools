import os

from splent_framework.seeders.BaseSeeder import BaseSeeder

from splent_io.splent_feature_tools.models import Tool

try:
    from splent_io.splent_feature_media.services import MediaService
except ImportError:
    MediaService = None

TOOLS = [
    {
        "name": "FLAMAPY",
        "summary": "FLAMA is a Python-based AAFM (Automated Analysis of Feature "
        "Models) framework that takes into consideration previous AAFM tool "
        "designs and enables multi-solver and multi-metamodel support for the "
        "integration of AAFM tooling on the Python ecosystem.",
        "website": "https://www.flamapy.org/",
        "github": "https://github.com/flamapy/",
        "logo_file": "flamapy.png",
        "status": "active",
    },
    {
        "name": "FLAMAPY CONF",
        "summary": "Web application providing tools to perform Interactive "
        "Configuration of Feature Models defined in UVL and other formats. It "
        "delegates execution of operations to a web worker that runs Flamapy via "
        "Pyodide (Python in the browser).",
        "website": "https://www.flamapy.org/",
        "github": "https://github.com/flamapy/flamapy.conf",
        "logo_file": "flamapy-conf.png",
        "status": "active",
    },
    {
        "name": "FLAMAPY IDE",
        "summary": "Web application providing tools to perform Automated Analysis "
        "of Feature Models defined in UVL (Universal Variability Language). It "
        "delegates execution to a web worker running Flamapy compiled to "
        "WebAssembly/Pyodide in the browser.",
        "website": "https://www.flamapy.org/",
        "github": "https://github.com/flamapy/flamapy-ide",
        "logo_file": "flamapy-ide.png",
        "status": "active",
    },
    {
        "name": "UVL",
        "summary": "UVL (Universal Variability Language) is a textual and formal "
        "language for modeling variability in software product lines. It allows "
        "features, relationships (mandatory, optional, alternative) and "
        "constraints to be described in a clear, readable and automatically "
        "processable way.",
        "website": "https://universal-variability-language.github.io/",
        "github": "https://github.com/universal-variability-language",
        "logo_file": "uvl.png",
        "status": "active",
    },
    {
        "name": "UVLHUB",
        "summary": "Web platform for managing, publishing and exploring UVL models "
        "based on Open Science principles. A centralized repository where "
        "researchers and developers can upload, version, search and analyze "
        "variability models, supporting reuse, reproducibility and research.",
        "website": "https://www.uvlhub.io/",
        "github": "https://github.com/diverso-lab/uvlhub",
        "logo_file": "uvlhub.png",
        "status": "active",
    },
    {
        "name": "PERFORMANCE TRACKER",
        "summary": "Tool designed to track and compare different aspects of OSS "
        "repositories to assess their quality regarding performance metrics.",
        "website": "",
        "github": "https://github.com/diverso-lab/performance-tracker",
        "logo_file": "performance-tracker.png",
        "status": "active",
    },
    {
        "name": "TRANSFORMO",
        "summary": "Framework to perform migrations between relational databases "
        "using software product lines, obtaining custom SQL scripts compatible "
        "with each other.",
        "website": "",
        "github": "https://github.com/diverso-lab/transformo",
        "logo_file": "transformo.png",
        "status": "prototype",
    },
    {
        "name": "DEPEX",
        "summary": "Tool to automate the extraction of the dependency graph "
        "attributed to a software project along with its vulnerabilities, to "
        "facilitate subsequent automatic analysis in search of security risks.",
        "website": "",
        "github": "https://github.com/GermanMT/depex",
        "logo": "https://github.com/diverso-lab.png",
        "logo_file": "depex.png",
        "status": "prototype",
    },
    {
        "name": "WEBSPL",
        "summary": "Provides an interface for website modeling through different "
        "technologies, implementing a software product line of WordPress sites "
        "using an internal feature model. It delegates to FLAMA for feature model "
        "analysis.",
        "website": "",
        "github": "https://github.com/diverso-lab/webspl",
        "logo_file": "webspl.png",
        "status": "prototype",
    },
    {
        "name": "FM FACT LABEL",
        "summary": "Online web-based application that builds a feature-model "
        "characterization and generates its visualization as a fact label. Offers "
        "a web form to upload the FM and its metadata; currently UVL and "
        "FeatureIDE formats are supported.",
        "website": "",
        "github": "https://github.com/jmhorcas/fm_characterization",
        "logo": "https://github.com/diverso-lab.png",
        "logo_file": "fm-fact-label.png",
        "status": "prototype",
    },
    {
        "name": "SPL VISUALIZATION",
        "summary": "An implementation of a software product line (SPL) for the "
        "visualization design process (VDP) that allows generating customized "
        "visualizations following the best design practices in data "
        "visualization.",
        "website": "",
        "github": "https://github.com/diverso-lab/spl_visualization_design",
        "logo_file": "spl-visualization.png",
        "status": "prototype",
    },
    {
        "name": "FAMA-FW",
        "summary": "FaMa-FW is a framework for automated analysis of feature models "
        "integrating some of the most commonly used logic representations and "
        "solvers proposed in the literature (BDD, SAT and CSP solvers). FaMa is "
        "the first tool integrating different solvers for automated AAFM.",
        "website": "",
        "github": "https://github.com/diverso-lab/FaMA",
        "logo_file": "fama-fw.png",
        "status": "other",
    },
    {
        "name": "BETTY",
        "summary": "BeTTy is an extensible and highly configurable framework "
        "supporting BEnchmarking and TesTing on the analYses of feature models. "
        "Written in Java and distributed as a jar file, facilitating integration "
        "into external projects.",
        "website": "",
        "github": "https://github.com/isa-group/BeTTy",
        "logo_file": "betty.jpg",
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


def _seed_image(filename: str, title: str = "") -> str:
    """Import a bundled logo through the media feature and return its public URL.

    Returns "" when the media feature is not installed so callers can fall
    back to a hotlinked logo.
    """
    if MediaService is None:
        return ""
    path = os.path.join(os.path.dirname(__file__), "seed_media", filename)
    item = MediaService().import_from_file(
        path, title=title, source_key="seed://tools/" + filename
    )
    return item.url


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
                    logo=_seed_image(t["logo_file"], title=t["name"])
                    or t.get("logo")
                    or _gh_owner_avatar(t["github"]),
                    status=t["status"],
                    order=i,
                    published=True,
                )
                for i, t in enumerate(TOOLS, start=1)
            ]
        )
