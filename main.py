import os
from flask import Flask, request, send_from_directory
from flask_cors import CORS
from flask_limiter import Limiter
from flask_swagger_ui import get_swaggerui_blueprint

from app.common.iso_provider import ISOJSONProvider
from app.core.security.jwt_callbacks import configure_jwt
from app.core.config import settings
from app.core.errors.handlers import register_error_handlers

from app.api.v1.catalog.categories import bp as categories_bp
from app.api.v1.catalog.tags import bp as tags_bp
from app.api.v1.catalog.products import bp as products_bp
from app.api.v1.auth.users import bp as users_bp
from app.api.v1.auth.addresses import bp as addresses_bp
from app.api.v1.inventory.product_stock import bp as product_stock_bp
from app.api.v1.orders.orders import bp as orders_bp
from app.api.v1.orders.deliveries import bp as deliveries_bp

from app.api.v1.auth.auth import bp as auth_bp
from app.core.security.rate_limiting import user_or_ip

from app.sockets.socket import create_socketio


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["JWT_SECRET_KEY"] = settings.JWT_SECRET

    # CORS básico
    CORS(app, resources={r"/*": {"origins": "*"}})

    # Rate limiting básico por IP
    limiter = Limiter(
        user_or_ip,
        app=app,
        default_limits=["100/minute"],
        storage_uri=settings.REDIS_URL,
        storage_options={"socket_connect_timeout": 30},
        strategy="fixed-window",
    )

    # ---- Swagger UI ----------
    SWAGGER_URL = "/docs"
    API_URL = "/openapi.yaml"
    swaggerui_bp = get_swaggerui_blueprint(
        SWAGGER_URL, API_URL,
        config={"app_name": "Bakery API"}
    )
    app.register_blueprint(swaggerui_bp, url_prefix=SWAGGER_URL)

    # ------ JWT -------
    configure_jwt(app)

    # Formatear los datetime
    app.json = ISOJSONProvider(app)

    register_error_handlers(app)

    # Auth blueprints
    limiter.limit("5/minute", override_defaults=True)(auth_bp)
    app.register_blueprint(auth_bp)

    # Catalog blueprints
    app.register_blueprint(categories_bp)
    app.register_blueprint(tags_bp)
    app.register_blueprint(products_bp)

    # Auth blueprints
    app.register_blueprint(users_bp)
    app.register_blueprint(addresses_bp)

    # Inventory blueprints
    app.register_blueprint(product_stock_bp)

    # Orders blueprints
    app.register_blueprint(orders_bp)
    app.register_blueprint(deliveries_bp)

    @app.route("/health", methods=["GET"])
    @limiter.exempt
    def health_check():
        return {"status": "ok"}, 200

    @app.get("/openapi.yaml")
    def openapi_spec():
        return send_from_directory(os.path.join(app.root_path, "docs"), "openapi.yaml",
                                   mimetype="text/yaml")

    @limiter.request_filter
    def _skip_engineio():
        return request.path.startswith("/socket.io")

    return app


app = create_app()
socket = create_socketio(app)

if __name__ == "__main__":
    socket.run(app, host="0.0.0.0", port=settings.PORT, debug=True)
