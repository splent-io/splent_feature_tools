# splent_feature_tools

The `tools` feature of a [SPLENT](https://splent.io) product line.

A SPLENT feature is a Python package that a product composes with others:
its models, routes, services, templates and hooks are registered when the
product starts. What this feature provides and requires is listed in the
`[tool.splent.contract]` section of `pyproject.toml`, which
`splent feature:contract --write` keeps in sync with the source.

## What it does

A catalogue of tools. `/tools` lists the published tools grouped by status
(active, prototype, other), and `/tools/<slug>` shows one of them with its
description, logo and links. A tool that is not published stays out of the
list, and its page answers 404 to everyone but the panel's accounts, who
see it with a notice that it is a draft.

The panel manages the tools at `/admin/tools`, where they are added,
edited, moved to another group and deleted.

## Access

The published list and detail pages are public. The page of a draft opens
only to accounts with the `admin` or `staff` role, so the panel can check it
before publishing, and it says that the public cannot see it. Everyone else
gets 404.

The screens under `/admin/tools` open to accounts with the `admin` or `staff`
role, and the sidebar shows their link to those accounts only. Any other
signed-in account gets 403, and a visitor who is not signed in is sent to
the login page.

The roles are `PANEL_ROLES` in `routes.py`. No setting changes them, and a
refinement cannot replace these views, because a route it adds may not
repeat one of theirs. Another feature can decide for these screens instead
by registering an access policy for the prefix `tools.admin` with
`register_access_policy` (splent_framework 1.20.0), for example to let a
group of accounts manage only this section. The policy answers True to let
an account in, False to refuse it, or None to leave the decision to the
roles. The sidebar link and the preview of a draft follow the roles alone,
so an account a policy lets in opens the screens by their address.

The `staff` role opens every panel screen that asks for `PANEL_ROLES`, not
only this one, so give it to an account trusted with all of them. An
account meant to manage only this section keeps the `user` role and gets in
through a policy.

## Use it in a product

```bash
splent feature:add splent_feature_tools
```

## Develop

```bash
splent feature:test splent_feature_tools
splent feature:contract splent_feature_tools
```

## Release

```bash
splent feature:release splent_feature_tools --dry-run --bump patch
splent feature:release splent_feature_tools
```

The first command rehearses the release and changes nothing. The second
publishes it to the git forge and to PyPI, and a PyPI version is permanent.
