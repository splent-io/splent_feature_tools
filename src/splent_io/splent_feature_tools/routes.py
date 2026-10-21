import re
from types import SimpleNamespace

from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_babel import gettext as _

from splent_io.splent_feature_tools import tools_bp
from splent_io.splent_feature_tools.models import Tool
from splent_framework.decorators.decorators import has_role, role_required
from splent_framework.db import db
from splent_framework.rich_text import is_safe_url
from splent_framework.services.service_locator import service_proxy

# Only the panel's accounts manage this content, staff included (as in media).
PANEL_ROLES = ("admin", "staff")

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
    if tool is None or not (
        tool.published
        or has_role(
            *PANEL_ROLES, endpoint="tools.admin_index", view_args={"slug": slug}
        )
    ):
        abort(404)
    if not tool.published:
        flash(_("This tool is a draft and is not visible to the public."), "warning")
    return render_template("tools/detail.html", tool=tool)


# =====================================================================
# ADMIN, the feature's own management screens (the "plugin" pattern)
# =====================================================================
# Status values that always lead the group select, in this order. Any other
# distinct status present in the DB is appended after these.
KNOWN_STATUSES = ["active", "prototype", "other"]


def _slugify(value):
    base = re.sub(r"[^a-z0-9]+", "-", (value or "").lower()).strip("-")
    return base or "tool"


def _unique_slug(name, exclude_id=None):
    base = _slugify(name)
    slug, i = base, 2
    while True:
        q = Tool.query.filter_by(slug=slug)
        if exclude_id:
            q = q.filter(Tool.id != exclude_id)
        if not q.first():
            return slug
        slug, i = f"{base}-{i}", i + 1


def _ordered_groups():
    """All tools (incl. drafts) grouped by status; KNOWN_STATUSES first, extras after."""
    grouped = {}
    for t in Tool.query.order_by(Tool.order.asc(), Tool.name.asc()).all():
        grouped.setdefault(t.status or "other", []).append(t)
    ordered = {g: grouped.pop(g) for g in KNOWN_STATUSES if g in grouped}
    ordered.update(grouped)
    return ordered


def _known_groups():
    existing = [s[0] for s in db.session.query(Tool.status).distinct().all() if s[0]]
    seen, out = set(), []
    for g in KNOWN_STATUSES + existing:
        if g and g not in seen:
            seen.add(g)
            out.append(g)
    return out


def _form_to_data(form):
    return {
        "name": (form.get("name") or "").strip(),
        "summary": (form.get("summary") or "").strip(),
        "description": (form.get("description") or "").strip(),
        "logo": (form.get("logo") or "").strip(),
        "github": (form.get("github") or "").strip(),
        "website": (form.get("website") or "").strip(),
        "status": (form.get("status") or "other").strip() or "other",
        "order": int(form.get("order") or 0),
        "published": bool(form.get("published")),
    }


def _address_errors(data):
    """Why the addresses in ``data`` cannot be stored, as messages for the form.

    The logo goes into a src and the GitHub and website addresses into an
    href of the public pages, so an address the framework's is_safe_url
    refuses, javascript: or data: among them, is never stored. The pages
    draw them through safe_url as well, for what was stored before.
    """
    errors = []
    if not is_safe_url(data["logo"]):
        errors.append(
            _(
                "The logo URL must start with http:// or https://, "
                "or be a path on this site."
            )
        )
    if not is_safe_url(data["github"]):
        errors.append(_("The GitHub URL must start with http:// or https://."))
    if not is_safe_url(data["website"]):
        errors.append(_("The website URL must start with http:// or https://."))
    return errors


def _form_again(tool, data, errors):
    """The tool form once more, with the errors and what was typed.

    Nothing is stored, so fixing the address is all that is left to do.
    """
    for error in errors:
        flash(error, "danger")
    return render_template(
        "tools/admin/form.html",
        tool=tool,
        submitted=SimpleNamespace(**data),
        known_groups=_known_groups(),
    )


@tools_bp.route("/admin/tools", methods=["GET"])
@role_required(*PANEL_ROLES)
def admin_index():
    return render_template(
        "tools/admin/list.html",
        groups=_ordered_groups(),
        known_groups=_known_groups(),
    )


@tools_bp.route("/admin/tools/new", methods=["GET", "POST"])
@role_required(*PANEL_ROLES)
def admin_new():
    if request.method == "POST":
        data = _form_to_data(request.form)
        if not data["name"]:
            flash("Name is required.", "danger")
            return redirect(url_for("tools.admin_new"))
        errors = _address_errors(data)
        if errors:
            return _form_again(None, data, errors)
        data["slug"] = _unique_slug(data["name"])
        db.session.add(Tool(**data))
        db.session.commit()
        flash(f"Added {data['name']}.", "success")
        return redirect(url_for("tools.admin_index"))
    return render_template(
        "tools/admin/form.html", tool=None, known_groups=_known_groups()
    )


@tools_bp.route("/admin/tools/<int:tool_id>/edit", methods=["GET", "POST"])
@role_required(*PANEL_ROLES)
def admin_edit(tool_id):
    tool = Tool.query.get_or_404(tool_id)
    if request.method == "POST":
        data = _form_to_data(request.form)
        if not data["name"]:
            flash("Name is required.", "danger")
            return redirect(url_for("tools.admin_edit", tool_id=tool_id))
        errors = _address_errors(data)
        if errors:
            return _form_again(tool, data, errors)
        if data["name"] != tool.name:
            data["slug"] = _unique_slug(data["name"], exclude_id=tool.id)
        for key, value in data.items():
            setattr(tool, key, value)
        db.session.commit()
        flash(f"Updated {tool.name}.", "success")
        return redirect(url_for("tools.admin_index"))
    return render_template(
        "tools/admin/form.html", tool=tool, known_groups=_known_groups()
    )


@tools_bp.route("/admin/tools/<int:tool_id>/move", methods=["POST"])
@role_required(*PANEL_ROLES)
def admin_move(tool_id):
    tool = Tool.query.get_or_404(tool_id)
    new_group = (request.form.get("group") or "").strip()
    if new_group and new_group != tool.status:
        tool.status = new_group
        db.session.commit()
        flash(f"Moved {tool.name} to {new_group}.", "success")
    return redirect(url_for("tools.admin_index"))


@tools_bp.route("/admin/tools/<int:tool_id>/delete", methods=["POST"])
@role_required(*PANEL_ROLES)
def admin_delete(tool_id):
    tool = Tool.query.get_or_404(tool_id)
    name = tool.name
    db.session.delete(tool)
    db.session.commit()
    flash(f"Removed {name}.", "success")
    return redirect(url_for("tools.admin_index"))
