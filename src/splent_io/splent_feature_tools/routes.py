from flask import render_template
from flask_babel import gettext as _

from splent_io.splent_feature_tools import tools_bp
from splent_io.splent_feature_tools.models import Tool
from splent_framework.admin import Panel
from splent_framework.content import public_or_preview
from splent_framework.decorators.decorators import role_required
from splent_framework.rich_text import is_safe_url
from splent_framework.roles import PANEL_ROLES
from splent_framework.services.service_locator import service_proxy


tools_service = service_proxy("ToolsService")


# =====================================================================
# PUBLIC
# =====================================================================
@tools_bp.route("/tools", methods=["GET"])
def index():
    groups = tools_service.grouped_by_status()
    return render_template("tools/list.html", groups=groups)


@tools_bp.route("/tools/<slug>", methods=["GET"])
def detail(slug):
    tool = tools_service.get_by_slug(slug)
    # A draft stays off the public site, as on the list. The accounts that
    # open the panel's tool screens still open it here to check it before
    # publishing, told that it is one. Asking with the admin endpoint makes
    # the preview follow an access policy another feature registers for
    # those screens, and the slug in view_args lets that policy decide for
    # each tool. The notice is flashed for the shell to show, so it stays
    # when a refinement overrides the detail template.
    public_or_preview(
        tool,
        tool is not None and tool.published,
        endpoint="tools.admin_index",
        view_args={"slug": slug},
        notice=_("This tool is a draft and is not visible to the public."),
        roles=PANEL_ROLES,
    )
    return render_template("tools/detail.html", tool=tool)


# =====================================================================
# ADMIN, the feature's own management screens (the "plugin" pattern)
# =====================================================================
def _address_errors(data):
    """Why the addresses in ``data`` cannot be stored, as messages for the form.

    The logo goes into a src and the GitHub and website addresses into an
    href of the public pages, so an address the framework's is_safe_url
    refuses, javascript: or data: among them, is never stored. The pages
    draw them through safe_url as well, for what was stored before.
    """
    errors = []
    if not is_safe_url(data.get("logo")):
        errors.append(
            _(
                "The logo URL must start with http:// or https://, "
                "or be a path on this site."
            )
        )
    if not is_safe_url(data.get("github")):
        errors.append(_("The GitHub URL must start with http:// or https://."))
    if not is_safe_url(data.get("website")):
        errors.append(_("The website URL must start with http:// or https://."))
    return errors


panel = Panel(
    tools_bp,
    Tool,
    title="name",
    group="status",
    groups=["active", "prototype", "other"],
    ungrouped="other",
    check=_address_errors,
)
admin = tools_bp.group("/admin/tools", role_required(*PANEL_ROLES))


@admin.get("")
def admin_index():
    return panel.index()


@admin.route("/new", methods=["GET", "POST"])
def admin_new():
    return panel.new()


@admin.route("/<int:tool_id>/edit", methods=["GET", "POST"])
def admin_edit(tool_id):
    return panel.edit(tool_id)


@admin.post("/<int:tool_id>/move")
def admin_move(tool_id):
    return panel.move(tool_id)


@admin.post("/<int:tool_id>/delete")
def admin_delete(tool_id):
    return panel.delete(tool_id)
