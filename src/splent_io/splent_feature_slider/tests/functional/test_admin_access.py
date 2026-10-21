"""Only the panel's accounts manage the slides.

The admin screens only asked for a login, so any registered account could
add, change and delete the slides of the homepage carousel, and the sidebar
offered the link to everyone. The carousel itself stays public. Another
feature can decide for these screens with an access policy, and the sidebar
link follows it.
"""

import re

import pytest
from flask import Flask
from flask_login import login_user

from splent_framework.db import db
from splent_framework.decorators.decorators import register_access_policy
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_auth.repositories import UserRepository
from splent_io.splent_feature_slider import slider_bp
from splent_io.splent_feature_slider.models import Slide

PACKAGE = "splent_io.splent_feature_slider"

# What every feature's package name starts with. A view from such a package
# other than this one belongs to another feature, such as a refinement.
FEATURES = "splent_io.splent_feature_"


# What each admin POST leaves in the database, given the state before and
# after it (see _state) and the ids _content() created.
def _added(before, after, ids):
    added = [after[i] for i in set(after) - set(before)]
    return len(added) == 1 and added[0]["title"] == "Another" and added[0]["active"]


def _renamed(before, after, ids):
    return after[ids["slide_id"]]["title"] == "Renamed"


def _deleted(before, after, ids):
    return set(before) - set(after) == {ids["slide_id"]}


# Every admin view, as (method, path, form, what an allowed account gets,
# what it changes). The paths take the id of the slide _content() creates.
ADMIN_ENDPOINTS = [
    ("GET", "/admin/slider", None, 200, None),
    ("GET", "/admin/slider/new", None, 200, None),
    (
        "POST",
        "/admin/slider/new",
        {"title": "Another", "active": "1"},
        302,
        _added,
    ),
    ("GET", "/admin/slider/{slide_id}/edit", None, 200, None),
    ("POST", "/admin/slider/{slide_id}/edit", {"title": "Renamed"}, 302, _renamed),
    ("POST", "/admin/slider/{slide_id}/delete", {}, 302, _deleted),
]

# Every other rule the blueprint serves, open to everyone, with an address
# that reaches it. The carousel itself is a hook, not a route.
PUBLIC_ROUTES = {
    ("GET", "/slider/<subfolder>/<path:filename>"): "/slider/css/slider.css",
}

ALLOWED_ROLES = ("admin", "staff")


def _endpoint_id(endpoint):
    method, path, *_rest = endpoint
    return f"{method} {path}"


def _account(test_client, email, role):
    with test_client.application.app_context():
        user = UserRepository().create(
            email=email, password="analytical", active=True, role=role
        )
        return user.id


def _sign_in_as(test_client, user_id):
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def _sign_in(test_client, role):
    _sign_in_as(test_client, _account(test_client, f"{role}-slider@example.com", role))


def _sidebar_link(test_client, user_id):
    from splent_io.splent_feature_slider.hooks import slider_admin_link

    with test_client.application.test_request_context():
        login_user(db.session.get(User, user_id))
        return slider_admin_link()


@pytest.fixture(autouse=True)
def _own_gate(no_access_policies):
    """Each test checks this feature's own gate, with no access policy.

    The policies other features registered at startup come back when the
    test ends, and a test that registers one does it inside this fixture.
    """


def _content(test_client):
    """An active slide, and the id the routes take."""
    with test_client.application.app_context():
        slide = Slide(title="Welcome", caption="Hello", order=1, active=True)
        db.session.add(slide)
        db.session.commit()
        return {"slide_id": slide.id}


def _state(test_client):
    """Everything the admin views can change, by slide id."""
    with test_client.application.app_context():
        db.session.expire_all()
        return {
            s.id: {
                "title": s.title,
                "caption": s.caption,
                "order": s.order,
                "active": s.active,
            }
            for s in Slide.query.all()
        }


def _request(test_client, endpoint, ids):
    method, path, form, *_rest = endpoint
    url = path.format(**ids)
    if method == "GET":
        return test_client.get(url)
    return test_client.post(url, data=form or {})


def _served_routes(app):
    """(method, rule) for every rule this feature serves.

    A rule is the feature's when its endpoint is on the feature's blueprint
    or its view lives in the feature's package, so the blueprint's assets
    route, whose view is the framework's, is classified too. A view from
    another feature's package is left out even on this blueprint, because a
    refinement adds routes there through extends.routes and its own suite
    classifies them.
    """
    served = set()
    for rule in app.url_map.iter_rules():
        module = getattr(app.view_functions[rule.endpoint], "__module__", "") or ""
        own_module = module == PACKAGE or module.startswith(PACKAGE + ".")
        on_blueprint = rule.endpoint.startswith(f"{slider_bp.name}.")
        another_feature = module.startswith(FEATURES) and not own_module
        if (on_blueprint or own_module) and not another_feature:
            for method in rule.methods - {"HEAD", "OPTIONS"}:
                served.add((method, rule.rule))
    return served


def test_every_route_is_classified(test_client):
    """A new route of any kind fails here until someone classifies it.

    An admin route joins ADMIN_ENDPOINTS, so its gate is tested. Any other
    route joins PUBLIC_ROUTES, so serving it to everyone is a decision.
    """
    gated = {
        (method, re.sub(r"\{(\w+)\}", r"<int:\1>", path))
        for method, path, *_rest in ADMIN_ENDPOINTS
    }
    assert all(rule.startswith("/admin") for _method, rule in gated)
    assert not any(rule.startswith("/admin") for _method, rule in PUBLIC_ROUTES)
    assert _served_routes(test_client.application) == gated | set(PUBLIC_ROUTES)


def _bare_app():
    """An app with nothing but this blueprint.

    The tests that build one ask for the product's test_app first, so the
    feature's routes are on the blueprint before a second app registers it.
    Registered first, the blueprint would refuse the routes the product
    adds when it starts.
    """
    app = Flask(__name__)
    app.register_blueprint(slider_bp)
    return app


def _add_view(app, rule, endpoint, module):
    """Serve ``rule`` under ``endpoint`` with a view that ``module`` defines."""

    def view():
        return ""

    view.__module__ = module
    app.add_url_rule(rule, endpoint, view)


@pytest.mark.usefixtures("test_app")
def test_a_route_a_refinement_adds_is_left_to_its_own_suite():
    """A view of another feature's package on this blueprint is left out.

    Its endpoint is the blueprint's, and its package name starts the same
    way as this one, as a refinement's often does, so neither makes it this
    feature's. The feature's own routes stay in.
    """
    app = _bare_app()
    _add_view(
        app, "/slider-refined", f"{slider_bp.name}.refined", PACKAGE + "_refined.routes"
    )
    served = _served_routes(app)
    assert ("GET", "/slider-refined") not in served
    assert ("GET", "/admin/slider") in served


@pytest.mark.usefixtures("test_app")
def test_a_rule_counts_for_its_blueprint_or_for_its_package():
    """The other views on this blueprint and this package's views count.

    The blueprint's assets route serves this feature's files although its
    view is the framework's, and so would any view on the blueprint that no
    other feature brings. A view of this package registered under another
    blueprint's endpoint is still this feature's.
    """
    app = _bare_app()
    _add_view(
        app, "/slider-shared", f"{slider_bp.name}.shared", "splent_framework.views"
    )
    _add_view(app, "/slider-elsewhere", "elsewhere.view", PACKAGE + ".routes")
    served = _served_routes(app)
    assert ("GET", f"/{slider_bp.name}/<subfolder>/<path:filename>") in served
    assert ("GET", "/slider-shared") in served
    assert ("GET", "/slider-elsewhere") in served


@pytest.mark.parametrize("route", sorted(PUBLIC_ROUTES), ids=" ".join)
def test_the_public_routes_open_without_an_account(test_client, route):
    _content(test_client)
    method, _rule = route
    response = test_client.open(PUBLIC_ROUTES[route], method=method)
    assert response.status_code == 200


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_endpoint_id)
def test_anonymous_is_sent_to_log_in(test_client, endpoint):
    ids = _content(test_client)
    before = _state(test_client)
    response = _request(test_client, endpoint, ids)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    assert _state(test_client) == before


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_endpoint_id)
def test_a_plain_account_is_refused(test_client, endpoint):
    ids = _content(test_client)
    _sign_in(test_client, "user")
    before = _state(test_client)
    response = _request(test_client, endpoint, ids)
    assert response.status_code == 403
    assert _state(test_client) == before


@pytest.mark.parametrize("role", ALLOWED_ROLES)
@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_endpoint_id)
def test_the_panel_roles_get_in(test_client, endpoint, role):
    _method, _path, _form, status, change = endpoint
    ids = _content(test_client)
    _sign_in(test_client, role)
    before = _state(test_client)
    response = _request(test_client, endpoint, ids)
    assert response.status_code == status
    after = _state(test_client)
    if change is None:
        assert after == before
    else:
        assert "/login" not in response.headers.get("Location", "")
        assert change(before, after, ids)


def _sidebar_link_for(test_client, role):
    user_id = _account(test_client, f"sidebar-{role}-slider@example.com", role)
    return _sidebar_link(test_client, user_id)


def test_the_sidebar_link_is_hidden_from_a_plain_account(test_client):
    assert _sidebar_link_for(test_client, "user") == ""


@pytest.mark.parametrize("role", ALLOWED_ROLES)
def test_the_sidebar_link_is_shown_to_the_panel_roles(test_client, role):
    assert "/admin/slider" in _sidebar_link_for(test_client, role)


def test_an_access_policy_decides_for_the_screens_and_the_link(
    test_client, no_access_policies
):
    editor_id = _account(test_client, "editor-slider@example.com", "user")
    staff_id = _account(test_client, "staff-kept-out-slider@example.com", "staff")

    def homepage_editors(user, endpoint, view_args):
        if user.id == editor_id:
            return True
        if user.id == staff_id:
            return False
        return None

    register_access_policy("slider.admin", homepage_editors)

    # A plain account the policy lets in opens the screen and sees the link.
    assert "/admin/slider" in _sidebar_link(test_client, editor_id)
    _sign_in_as(test_client, editor_id)
    assert test_client.get("/admin/slider").status_code == 200

    # A staff account the policy refuses gets 403 and no link.
    assert _sidebar_link(test_client, staff_id) == ""
    _sign_in_as(test_client, staff_id)
    assert test_client.get("/admin/slider").status_code == 403
