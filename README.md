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
list and its page answers 404.

The panel manages the tools at `/admin/tools`, where they are added,
edited, moved to another group and deleted.

## Access

The published list and detail pages are public. The screens under
`/admin/tools` open to accounts with the `admin` or `staff` role, and the
sidebar shows their link to those accounts only. Any other signed-in
account gets 403, and a visitor who is not signed in is sent to the login
page.

A product cannot change these roles. No setting reads them, and a
refinement can override the templates and the sidebar hook but not the
gate on these routes, so opening the screens to another role takes a change
to this feature.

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
