from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from . import db
from .models import Book, Review
from .utils import roles_required, sanitize

bp = Blueprint("reviews", __name__)

RATING_OPTIONS = [
    (5, "отлично"),
    (4, "хорошо"),
    (3, "удовлетворительно"),
    (2, "неудовлетворительно"),
    (1, "плохо"),
    (0, "ужасно"),
]


@bp.route("/books/<int:book_id>/reviews/new", methods=["GET", "POST"])
@roles_required("admin", "moderator", "user")
def create(book_id):
    book = db.get_or_404(Book, book_id)

    # Если пользователь уже оставлял рецензию — на страницу книги
    existing = (
        db.session.query(Review)
        .filter_by(book_id=book.id, user_id=current_user.id)
        .first()
    )
    if existing is not None:
        flash("Вы уже оставляли рецензию на эту книгу", "warning")
        return redirect(url_for("books.view", book_id=book.id))

    if request.method == "POST":
        rating = request.form.get("rating", "")
        text = request.form.get("text", "").strip()
        try:
            review = Review(
                book_id=book.id,
                user_id=current_user.id,
                rating=int(rating),
                text=sanitize(text),  # текст рецензии через санитайзер
            )
            if review.rating < 0 or review.rating > 5 or not text:
                raise ValueError("Некорректные данные рецензии")
            db.session.add(review)
            db.session.commit()
        except Exception:
            db.session.rollback()
            flash(
                "При сохранении данных возникла ошибка. Проверьте корректность введённых данных.",
                "danger",
            )
            return render_template(
                "reviews/new.html",
                book=book,
                rating_options=RATING_OPTIONS,
                selected_rating=rating,
                text=text,
            )

        flash("Рецензия успешно сохранена", "success")
        return redirect(url_for("books.view", book_id=book.id))

    return render_template(
        "reviews/new.html",
        book=book,
        rating_options=RATING_OPTIONS,
        selected_rating="5",
        text="",
    )


@bp.route("/reviews/<int:review_id>/delete", methods=["POST"])
@roles_required("admin", "moderator")
def delete(review_id):
    review = db.get_or_404(Review, review_id)
    book_id = review.book_id
    try:
        db.session.delete(review)
        db.session.commit()
        flash("Рецензия удалена", "success")
    except Exception:
        db.session.rollback()
        flash("При удалении рецензии возникла ошибка.", "danger")
    return redirect(url_for("books.view", book_id=book_id))
