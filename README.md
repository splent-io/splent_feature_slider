# splent_feature_slider

The `slider` feature of a [SPLENT](https://splent.io) product line.

A SPLENT feature is a Python package that a product composes with others:
its models, routes, services, templates and hooks are registered when the
product starts. What this feature provides and requires is listed in the
`[tool.splent.contract]` section of `pyproject.toml`, which
`splent feature:contract --write` keeps in sync with the source.

## What it does

A carousel of slides above the page content, rendered through the
`layout.hero` hook. Each slide points at an image of the media library and
can carry a title, a caption and a link. Only active slides with an image
are shown.

The panel manages the slides at `/admin/slider`, where they are added,
edited and deleted. Where the carousel appears, autoplay, the interval, the
shade behind the caption and the caption colour are settings, edited in the
settings panel at `/admin/settings/slider`.

## Access

The carousel is public. The screens under `/admin/slider` open to accounts
with the `admin` or `staff` role, and the sidebar shows their link to those
accounts only. Any other signed-in account gets 403, and a visitor who is
not signed in is sent to the login page. The carousel settings follow the
settings panel, which opens to admins only.

The roles are `PANEL_ROLES` in `routes.py`. No setting changes them, and a
refinement cannot replace these views, because a route it adds may not
repeat one of theirs. Another feature can decide for these screens instead
by registering an access policy for the prefix `slider.admin` with
`register_access_policy` (splent_framework 1.20.0), for example to let a
group of accounts manage only this section. The policy answers True to let
an account in, False to refuse it, or None to leave the decision to the
roles. The sidebar link follows the roles alone, so an account a policy lets
in opens the screens by their address.

The `staff` role opens every panel screen that asks for `PANEL_ROLES`, not
only this one, so give it to an account trusted with all of them. An
account meant to manage only this section keeps the `user` role and gets in
through a policy.

## Use it in a product

```bash
splent feature:add splent_feature_slider
```

## Develop

```bash
splent feature:test splent_feature_slider
splent feature:contract splent_feature_slider
```

## Release

```bash
splent feature:release splent_feature_slider --dry-run --bump patch
splent feature:release splent_feature_slider
```

The first command rehearses the release and changes nothing. The second
publishes it to the git forge and to PyPI, and a PyPI version is permanent.
