"""NexaNotes : API de prise de notes (application pédagogique VOLONTAIREMENT vulnérable)."""
from flask import Flask

from . import config, db
from .routes import bp

# En-têtes de sécurité ajoutés à TOUTES les réponses, y compris les pages d'erreur
# (TP 5, alertes ZAP). NexaNotes ne sert que du JSON : aucune ressource à charger,
# aucune raison d'être affichée dans un cadre ni d'accéder aux fonctions du navigateur.
SECURITY_HEADERS = {
    # CSP (ZAP 10038) : rien n'est autorisé à se charger ; frame-ancestors bloque l'affichage en cadre ;
    # form-action et base-uri n'héritent pas de default-src, on les ferme explicitement (ZAP 10055)
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'",
    # Anti-clickjacking (ZAP 10020) pour les navigateurs qui ignorent frame-ancestors
    "X-Frame-Options": "DENY",
    # Interdit au navigateur de deviner un autre type de contenu (ZAP 10021)
    "X-Content-Type-Options": "nosniff",
    # Coupe l'accès aux fonctions sensibles du navigateur (ZAP 10063)
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    # Les notes sont des données personnelles : aucun cache intermédiaire (ZAP 10049)
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
}


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    app.register_blueprint(bp)

    @app.after_request
    def add_security_headers(response):
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        return response

    return app
