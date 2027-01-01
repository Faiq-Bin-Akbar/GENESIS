import os, secrets
from flask import Flask, session, request, abort, render_template
from dotenv import load_dotenv
from sqlalchemy.exc import OperationalError
from .models import db

def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "postgresql+psycopg://postgres@localhost/genesis"),
        SESSION_COOKIE_SAMESITE="Lax")
    app.config.update(config or {})
    db.init_app(app)

    def token():
        return session.setdefault("csrf", secrets.token_hex(16))
    app.jinja_env.globals["csrf"] = token

    @app.before_request
    def check_csrf():
        if request.method == "POST" and not app.config.get("TESTING"):
            if request.form.get("csrf") != session.get("csrf"):
                abort(400, "Form expired. Reload and try again.")

    @app.errorhandler(OperationalError)
    def db_down(e):
        return "Database unavailable. Check PostgreSQL and DATABASE_URL in .env.", 503

    from .routes import bp
    app.register_blueprint(bp)
    return app
