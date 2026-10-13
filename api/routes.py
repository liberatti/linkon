from flask import render_template, current_app, request

import config
from api.controller.oauth_controller import routes as oauth_routes
from api.controller.project_controller import routes as project_routes


routes = [
    (oauth_routes, "/api/oauth"),
    (project_routes, "/api/projects"),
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

        if "." in rel_path and not rel_path.endswith("/"):
            try:
                return current_app.send_static_file(rel_path)
            except Exception:
                pass
        return render_template("index.html")

    app.register_blueprint(oauth_routes, url_prefix="/api/oauth")
    app.register_blueprint(project_routes, url_prefix="/api/projects")

    context_prefix = config.APP_CONTEXT.strip("/") if config.APP_CONTEXT else ""
    if context_prefix:
        app.register_blueprint(
            oauth_routes,
            url_prefix=f"/{context_prefix}/api/oauth",
            name="oauth_context",
        )
        app.register_blueprint(
            project_routes,
            url_prefix=f"/{context_prefix}/api/projects",
            name="project_context",
        )
