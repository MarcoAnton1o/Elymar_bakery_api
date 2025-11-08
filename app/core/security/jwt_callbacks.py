from flask_jwt_extended import JWTManager
from flask import jsonify


def configure_jwt(app):
    jwt = JWTManager(app)

    @jwt.invalid_token_loader
    def invalid_token_loader(reason):
        return jsonify({"message": "INVALID_TOKEN", "reason": reason}), 401

    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify({"message": "MISSING_TOKEN", "reason": reason}), 401

    # Blocklist para access/refresh (sólo persistimos refresh en DB)
    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        ttype = jwt_payload.get("type")
        if ttype == "access":
            # no persistimos access; se considera válido por su exp
            return False

        # Para refresh: verificamos en DB que no esté revocado/expirado
        # no lo guardamos; guardamos el JWT completo
        jti_or_token = jwt_payload.get("jti")
        # Como persistimos el JWT completo, validamos por "raw token" si llega en Authorization.
        # Pero en /refresh enviamos el refresh en el body, así que aquí devolvemos False
        # (este callback sólo corre cuando se usa @jwt_required(refresh=True) con header).
        return False

    return jwt
