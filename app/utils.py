from functools import wraps

import bleach
import markdown as md
from flask import flash, redirect, url_for
from flask_login import current_user

INSUFFICIENT_RIGHTS = "У вас недостаточно прав для выполнения данного действия"


def roles_required(*roles):
    """Доступ только пользователям с одной из перечисленных ролей.

    Неаутентифицированных перенаправляет на страницу входа (через login_required),
    аутентифицированных без нужной роли — на главную с flash-сообщением.
    """

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                flash(
                    "Для выполнения данного действия необходимо пройти процедуру аутентификации",
                    "warning",
                )
                return redirect(url_for("auth.login"))
            if current_user.role_name not in roles:
                flash(INSUFFICIENT_RIGHTS, "danger")
                return redirect(url_for("books.index"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def sanitize(text):
    """Экранирует/удаляет потенциально опасные теги из пользовательского ввода.

    Markdown-разметка остаётся нетронутой, вырезается только HTML (в т.ч. <script>).
    """
    return bleach.clean(text or "", tags=[], attributes={}, strip=True)


def markdown_to_html(text):
    """Преобразует Markdown в безопасный HTML для вывода на странице."""
    rendered = md.markdown(text or "", extensions=["extra", "nl2br", "sane_lists"])
    allowed_tags = list(bleach.sanitizer.ALLOWED_TAGS) + [
        "p", "pre", "h1", "h2", "h3", "h4", "h5", "h6",
        "img", "hr", "br", "table", "thead", "tbody", "tr", "th", "td",
        "span", "del", "sup", "sub",
    ]
    allowed_attrs = {
        "a": ["href", "title"],
        "img": ["src", "alt", "title"],
    }
    return bleach.clean(rendered, tags=allowed_tags, attributes=allowed_attrs, strip=True)
