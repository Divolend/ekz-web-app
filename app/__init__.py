import os

from dotenv import load_dotenv
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

load_dotenv()

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Для выполнения данного действия необходимо пройти процедуру аутентификации"
login_manager.login_message_category = "warning"


def create_app(config_class="config.Config"):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.instance_path, exist_ok=True)  # для SQLite-файла

    db.init_app(app)
    login_manager.init_app(app)

    from . import models  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    # Blueprints
    from .auth import bp as auth_bp
    from .books import bp as books_bp
    from .reviews import bp as reviews_bp
    from .collections import bp as collections_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(collections_bp)

    # Делает данные автора доступными во всех шаблонах
    @app.context_processor
    def inject_globals():
        return {"app_author": app.config["APP_AUTHOR"]}

    from flask import flash, redirect, request, url_for

    @app.errorhandler(413)
    def too_large(error):
        flash("Файл обложки слишком большой (максимум 16 МБ).", "danger")
        return redirect(request.referrer or url_for("books.index"))

    return app
