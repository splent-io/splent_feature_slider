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

A product cannot change these roles. No setting reads them, and a
refinement can override the templates and the hooks but not the gate on
these routes, so opening the screens to another role takes a change to this
feature.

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
