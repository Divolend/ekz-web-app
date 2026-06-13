import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    # --- Авторство (требование «Авторство»): впишите свои данные ---
    APP_AUTHOR = os.environ.get("APP_AUTHOR", "Группа 241-3211, Пак Диана Олеговна")

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

    # --- Подключение к БД ---
    # По умолчанию — SQLite (приложение работает сразу после клонирования).
    # Для MySQL задайте переменную окружения DATABASE_URL или DB_USER/DB_HOST/...
    if os.environ.get("DATABASE_URL"):
        SQLALCHEMY_DATABASE_URI = os.environ["DATABASE_URL"]
    elif os.environ.get("DB_USER"):
        _driver = os.environ.get("DB_DRIVER", "mysql+pymysql")
        _user = os.environ["DB_USER"]
        _password = os.environ.get("DB_PASSWORD", "")
        _host = os.environ.get("DB_HOST", "127.0.0.1")
        _port = os.environ.get("DB_PORT", "3306")
        _name = os.environ.get("DB_NAME", "electronic_library")
        SQLALCHEMY_DATABASE_URI = (
            f"{_driver}://{_user}:{_password}@{_host}:{_port}/{_name}?charset=utf8mb4"
        )
    else:
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(basedir, "app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Загрузка обложек ---
    UPLOAD_FOLDER = os.path.join(basedir, "app", "static", "images", "covers")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_IMAGE_MIME = {"image/jpeg", "image/png", "image/gif", "image/webp"}

    # --- Пагинация ---
    BOOKS_PER_PAGE = 10
