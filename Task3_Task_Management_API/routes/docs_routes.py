"""Interactive API documentation: Swagger UI at /docs, spec at /api/openapi.json."""
import os

from flask import Blueprint, Response, redirect, send_from_directory

bp = Blueprint("docs", __name__)
DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")

SWAGGER_PAGE = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Task Management API - Swagger UI</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui.css">
</head>
<body>
  <div id="swagger-ui"></div>
  <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5.17.14/swagger-ui-bundle.js"></script>
  <script>
    window.ui = SwaggerUIBundle({url: "/api/openapi.json", dom_id: "#swagger-ui",
                                 persistAuthorization: true});
  </script>
</body>
</html>"""

@bp.get("/")
def home():
    """Send visitors who open the bare address to the API documentation."""
    return redirect("/docs")

    
@bp.get("/docs")
def swagger_ui():
    return Response(SWAGGER_PAGE, mimetype="text/html")


@bp.get("/api/openapi.json")
def openapi_spec():
    return send_from_directory(DOCS_DIR, "openapi.json")
