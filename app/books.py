import hashlib
import os

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user
from sqlalchemy import desc

from . import db
from .models import Book, Cover, Genre
from .utils import markdown_to_html, roles_required, sanitize

bp = Blueprint("books", __name__)


def _collect_form_data(form):
    """Считывает поля книги из формы."""
    return {
        "title": form.get("title", "").strip(),
        "short_description": form.get("short_description", "").strip(),
        "year": form.get("year", "").strip(),
        "publisher": form.get("publisher", "").strip(),
        "author": form.get("author", "").strip(),
        "pages": form.get("pages", "").strip(),
        "genre_ids": form.getlist("genres"),
    }


def _apply_data(book, data):
    # Проверка обязательных полей на сервере
    if not all([data["title"], data["short_description"], data["year"],
                data["publisher"], data["author"], data["pages"]]):
        raise ValueError("Заполнены не все обязательные поля")
    if not data["genre_ids"]:
        raise ValueError("Не выбран ни один жанр")

    book.title = data["title"]
    # Описание прогоняем через санитайзер перед сохранением
    book.short_description = sanitize(data["short_description"])
    book.year = int(data["year"])
    book.publisher = data["publisher"]
    book.author = data["author"]
    book.pages = int(data["pages"])
    book.genres = (
        db.session.query(Genre).filter(Genre.id.in_([int(g) for g in data["genre_ids"]])).all()
        if data["genre_ids"]
        else []
    )


@bp.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    per_page = current_app.config["BOOKS_PER_PAGE"]
    pagination = (
        db.session.query(Book)
        .order_by(desc(Book.year), desc(Book.id))
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return render_template("index.html", pagination=pagination, books=pagination.items)


@bp.route("/books/<int:book_id>")
def view(book_id):
    book = db.get_or_404(Book, book_id)
    description_html = markdown_to_html(book.short_description)

    user_review = None
    user_collections = []
    if current_user.is_authenticated:
        user_review = next((r for r in book.reviews if r.user_id == current_user.id), None)
        if current_user.role_name == "user":
            from .models import Collection

            user_collections = (
                db.session.query(Collection)
                .filter_by(user_id=current_user.id)
                .order_by(Collection.name)
                .all()
            )

    return render_template(
        "books/view.html",
        book=book,
        description_html=description_html,
        render_md=markdown_to_html,
        user_review=user_review,
        user_collections=user_collections,
    )


@bp.route("/books/new", methods=["GET", "POST"])
@roles_required("admin")
def create():
    genres = db.session.query(Genre).order_by(Genre.name).all()

    if request.method == "POST":
        data = _collect_form_data(request.form)
        cover_file = request.files.get("cover")
        try:
            book = Book()
            _apply_data(book, data)
            db.session.add(book)
            db.session.flush()  # получаем book.id

            if not cover_file or cover_file.filename == "":
                raise ValueError("Не загружена обложка книги")
            _save_cover(book, cover_file)

            db.session.commit()
        except Exception:
            db.session.rollback()
            flash(
                "При сохранении данных возникла ошибка. Проверьте корректность введённых данных.",
                "danger",
            )
            return render_template(
                "books/form.html",
                genres=genres,
                book=None,
                form_data=data,
                selected_genre_ids=[int(g) for g in data["genre_ids"]],
                with_cover=True,
                action_url=url_for("books.create"),
                title="Добавление книги",
            )

        flash("Книга успешно добавлена", "success")
        return redirect(url_for("books.view", book_id=book.id))

    return render_template(
        "books/form.html",
        genres=genres,
        book=None,
        form_data=None,
        selected_genre_ids=[],
        with_cover=True,
        action_url=url_for("books.create"),
        title="Добавление книги",
    )


@bp.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@roles_required("admin", "moderator")
def edit(book_id):
    book = db.get_or_404(Book, book_id)
    genres = db.session.query(Genre).order_by(Genre.name).all()

    if request.method == "POST":
        data = _collect_form_data(request.form)
        try:
            _apply_data(book, data)
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash(
                "При сохранении данных возникла ошибка. Проверьте корректность введённых данных.",
                "danger",
            )
            return render_template(
                "books/form.html",
                genres=genres,
                book=book,
                form_data=data,
                selected_genre_ids=[int(g) for g in data["genre_ids"]],
                with_cover=False,
                action_url=url_for("books.edit", book_id=book.id),
                title="Редактирование книги",
            )

        flash("Книга успешно обновлена", "success")
        return redirect(url_for("books.view", book_id=book.id))

    return render_template(
        "books/form.html",
        genres=genres,
        book=book,
        form_data=None,
        selected_genre_ids=[g.id for g in book.genres],
        with_cover=False,
        action_url=url_for("books.edit", book_id=book.id),
        title="Редактирование книги",
    )


@bp.route("/books/<int:book_id>/delete", methods=["POST"])
@roles_required("admin")
def delete(book_id):
    book = db.get_or_404(Book, book_id)
    cover = book.cover
    cover_md5 = cover.md5_hash if cover else None
    cover_filename = cover.filename if cover else None

    try:
        db.session.delete(book)  # каскадно удалит обложку, рецензии и связи
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("При удалении книги возникла ошибка.", "danger")
        return redirect(url_for("books.index"))

    # Удаляем файл обложки из ФС, если он больше не используется другими книгами
    if cover_filename and cover_md5:
        still_used = db.session.query(Cover).filter_by(md5_hash=cover_md5).first()
        if still_used is None:
            path = os.path.join(current_app.config["UPLOAD_FOLDER"], cover_filename)
            if os.path.exists(path):
                os.remove(path)

    flash("Книга успешно удалена", "success")
    return redirect(url_for("books.index"))


def _save_cover(book, cover_file):
    """Сохраняет обложку: дедупликация по MD5, файл пишется в ФС после вставки в БД."""
    raw = cover_file.read()
    if not raw:
        raise ValueError("Пустой файл обложки")

    md5_hash = hashlib.md5(raw).hexdigest()
    mime_type = cover_file.mimetype or "application/octet-stream"
    if mime_type not in current_app.config["ALLOWED_IMAGE_MIME"]:
        raise ValueError("Недопустимый тип изображения")

    ext = os.path.splitext(cover_file.filename)[1].lower() or ".img"
    filename = f"{md5_hash}{ext}"

    existing = db.session.query(Cover).filter_by(md5_hash=md5_hash).first()

    cover = Cover(
        filename=filename,
        mime_type=mime_type,
        md5_hash=md5_hash,
        book_id=book.id,
    )
    db.session.add(cover)

    # Файл пишем в ФС только если такого ещё нет (дедупликация по содержимому)
    if existing is None:
        path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        if not os.path.exists(path):
            with open(path, "wb") as f:
                f.write(raw)
