from urllib.parse import urljoin, urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from . import db
from .models import User

bp = Blueprint("auth", __name__)


def _is_safe_url(target):
    """Защита от open redirect: разрешаем только локальные адреса этого хоста."""
    if not target:
        return False
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))
    return redirect_url.scheme in ("http", "https") and host_url.netloc == redirect_url.netloc


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("books.index"))

    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember_me"))

        user = db.session.query(User).filter_by(login=login_value).first()
        if user is not None and user.check_password(password):
            login_user(user, remember=remember)
            next_page = request.args.get("next")
            if not _is_safe_url(next_page):
                next_page = None
            return redirect(next_page or url_for("books.index"))

        flash("Невозможно аутентифицироваться с указанными логином и паролем", "danger")

    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(request.referrer or url_for("books.index"))
