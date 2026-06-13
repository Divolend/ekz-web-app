from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from . import db
from .models import Book, Collection
from .utils import roles_required

bp = Blueprint("collections", __name__)


@bp.route("/collections")
@roles_required("user")
def index():
    collections = (
        db.session.query(Collection)
        .filter_by(user_id=current_user.id)
        .order_by(Collection.name)
        .all()
    )
    return render_template("collections/index.html", collections=collections)


@bp.route("/collections/<int:collection_id>")
@roles_required("user")
def view(collection_id):
    collection = db.get_or_404(Collection, collection_id)
    if collection.user_id != current_user.id:
        flash("У вас недостаточно прав для выполнения данного действия", "danger")
        return redirect(url_for("books.index"))
    return render_template("collections/view.html", collection=collection)


@bp.route("/collections/new", methods=["POST"])
@roles_required("user")
def create():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Введите название подборки", "danger")
        return redirect(url_for("collections.index"))
    try:
        collection = Collection(name=name, user_id=current_user.id)
        db.session.add(collection)
        db.session.commit()
        flash("Подборка успешно добавлена", "success")
    except Exception:
        db.session.rollback()
        flash("При сохранении данных возникла ошибка.", "danger")
    return redirect(url_for("collections.index"))


@bp.route("/collections/<int:collection_id>/delete", methods=["POST"])
@roles_required("user")
def delete(collection_id):
    collection = db.get_or_404(Collection, collection_id)
    if collection.user_id != current_user.id:
        flash("У вас недостаточно прав для выполнения данного действия", "danger")
        return redirect(url_for("books.index"))
    try:
        db.session.delete(collection)
        db.session.commit()
        flash("Подборка успешно удалена", "success")
    except Exception:
        db.session.rollback()
        flash("При удалении подборки возникла ошибка.", "danger")
    return redirect(url_for("collections.index"))


@bp.route("/collections/<int:collection_id>/remove-book", methods=["POST"])
@roles_required("user")
def remove_book(collection_id):
    collection = db.get_or_404(Collection, collection_id)
    if collection.user_id != current_user.id:
        flash("У вас недостаточно прав для выполнения данного действия", "danger")
        return redirect(url_for("books.index"))

    book = db.get_or_404(Book, request.form.get("book_id", type=int))
    try:
        if book in collection.books:
            collection.books.remove(book)
            db.session.commit()
            flash("Книга удалена из подборки", "success")
    except Exception:
        db.session.rollback()
        flash("При удалении книги из подборки возникла ошибка.", "danger")
    return redirect(url_for("collections.view", collection_id=collection.id))


@bp.route("/collections/add-book", methods=["POST"])
@roles_required("user")
def add_book():
    book_id = request.form.get("book_id", type=int)
    collection_id = request.form.get("collection_id", type=int)

    book = db.get_or_404(Book, book_id)
    collection = db.get_or_404(Collection, collection_id)

    if collection.user_id != current_user.id:
        flash("У вас недостаточно прав для выполнения данного действия", "danger")
        return redirect(url_for("books.index"))

    try:
        if book not in collection.books:
            collection.books.append(book)
            db.session.commit()
            flash("Книга успешно добавлена в подборку", "success")
        else:
            flash("Эта книга уже есть в выбранной подборке", "warning")
    except Exception:
        db.session.rollback()
        flash("При сохранении данных возникла ошибка.", "danger")

    return redirect(url_for("books.view", book_id=book.id))
