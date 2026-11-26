from flask import render_template, current_app, request

import config
from api.controller.auth_controller import routes as auth_routes
from api.controller.config_controller import routes as config_routes
from api.controller.peer_controller import routes as peer_routes
from api.controller.space_controller import routes as space_routes
from api.controller.user_controller import routes as user_routes
from middleware.base_controller import response_error_404


routes = [
    (auth_routes, "/api/auth"),
    (config_routes, "/api/config"),
    (peer_routes, "/api/peer"),
    (space_routes, "/api/space"),
    (user_routes, "/api/user"),
]


def register(app, bp):
    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            return "", 204

    @bp.route("/")
    def index():
        return render_template("index.html")

    @bp.route("/<path:path>")
    def catch_all(path: str):
        context_prefix = config.APP_CONTEXT.strip("/")
        rel_path = path
        if context_prefix and (
            rel_path == context_prefix or rel_path.startswith(f"{context_prefix}/")
        ):
            rel_path = rel_path[len(context_prefix) :].lstrip("/")

        if rel_path == "api" or rel_path.startswith("api/"):
            return response_error_404()

        if "." in rel_path and not rel_path.endswith("/"):
            try:
                return current_app.send_static_file(rel_path)
            except Exception:
                pass
        return render_template("index.html")

    context_prefix = config.APP_CONTEXT.strip("/") if config.APP_CONTEXT else ""
    for blueprint, prefix in routes:
        app.register_blueprint(blueprint, url_prefix=prefix)
        if context_prefix:
            app.register_blueprint(
                blueprint,
                url_prefix=f"/{context_prefix}{prefix}",
                name=f"{blueprint.name}_context",
            )
