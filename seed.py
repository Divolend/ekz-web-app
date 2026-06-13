"""Заполнение БД: роли, пользователи, жанры и 15 реальных книг.

Обложки берутся из папки book_covers/ по номеру книги (1.jpg, 2.png, ...).
Запуск:  python seed.py
"""
import hashlib
import mimetypes
import os

from app import create_app, db
from app.models import Book, Cover, Genre, Review, Role, User

basedir = os.path.abspath(os.path.dirname(__file__))
COVERS_SRC = os.path.join(basedir, "book_covers")
COVER_EXTS = [".jpg", ".jpeg", ".png", ".webp"]

# (название, автор, год, издательство, страницы, [жанры], описание-Markdown)
BOOKS = [
    ("Война и мир", "Лев Толстой", 1869, "Эксмо", 1300,
     ["Роман", "Историческая проза"],
     "Роман-эпопея о русском обществе в эпоху **Наполеоновских войн**.\n\n"
     "- Судьбы Болконских и Ростовых\n- Война 1812 года\n- Поиски смысла жизни"),
    ("Анна Каренина", "Лев Толстой", 1877, "АСТ", 864,
     ["Роман", "Драма"],
     "История трагической любви замужней Анны и блестящего офицера Вронского.\n\n"
     "*«Все счастливые семьи похожи друг на друга…»*"),
    ("Преступление и наказание", "Фёдор Достоевский", 1866, "Азбука", 672,
     ["Роман", "Драма"],
     "Социально-психологический роман о студенте Раскольникове и его **теории**."),
    ("Идиот", "Фёдор Достоевский", 1869, "Эксмо", 640,
     ["Роман", "Драма"],
     "Князь Мышкин — «положительно прекрасный человек» в мире страстей и расчёта."),
    ("Мастер и Маргарита", "Михаил Булгаков", 1967, "Художественная литература", 480,
     ["Роман", "Фэнтези"],
     "**Роман** о визите дьявола в Москву.\n\n- Сатира\n- Любовь\n- Философия"),
    ("Евгений Онегин", "Александр Пушкин", 1833, "Детская литература", 240,
     ["Поэзия", "Роман"],
     "«Энциклопедия русской жизни» — роман в стихах о любви Татьяны и Онегина."),
    ("Отцы и дети", "Иван Тургенев", 1862, "Махаон", 320,
     ["Роман"],
     "Конфликт поколений и философия **нигилизма** в лице Евгения Базарова."),
    ("Мёртвые души", "Николай Гоголь", 1842, "АСТ", 352,
     ["Роман", "Сатира"],
     "Похождения Чичикова, скупающего «мёртвые души». Поэма-сатира на Россию."),
    ("Герой нашего времени", "Михаил Лермонтов", 1840, "Азбука", 224,
     ["Роман"],
     "Психологический портрет Печорина — «лишнего человека» своей эпохи."),
    ("1984", "Джордж Оруэлл", 1949, "АСТ", 320,
     ["Фантастика", "Антиутопия"],
     "Мир тотального контроля, где правит **Большой Брат**. Классика антиутопии."),
    ("О дивный новый мир", "Олдос Хаксли", 1932, "АСТ", 288,
     ["Фантастика", "Антиутопия"],
     "Общество потребления и генетического программирования счастья."),
    ("Солярис", "Станислав Лем", 1961, "Мир", 204,
     ["Фантастика", "Драма"],
     "Научно-фантастический роман о контакте с *разумным океаном* планеты Солярис."),
    ("Гарри Поттер и философский камень", "Джоан Роулинг", 1997, "Росмэн", 432,
     ["Фэнтези"],
     "Мальчик, который выжил, узнаёт, что он **волшебник**, и попадает в Хогвартс."),
    ("Властелин колец: Братство Кольца", "Джон Толкин", 1954, "АСТ", 576,
     ["Фэнтези", "Историческая проза"],
     "Начало путешествия хоббита Фродо, чтобы уничтожить **Кольцо Всевластия**."),
    ("Этюд в багровых тонах", "Артур Конан Дойл", 1887, "Азбука", 192,
     ["Детектив"],
     "Первое дело **Шерлока Холмса** и доктора Ватсона. Рождение великого сыщика."),
]

ALL_GENRES = [
    "Роман", "Историческая проза", "Драма", "Фэнтези", "Поэзия",
    "Сатира", "Фантастика", "Антиутопия", "Детектив", "Научная литература",
]


def find_cover(number):
    """Ищет файл обложки book_covers/<number>.<ext>."""
    for ext in COVER_EXTS:
        path = os.path.join(COVERS_SRC, f"{number}{ext}")
        if os.path.exists(path):
            return path
    return None


def run(force=False):
    app = create_app()
    with app.app_context():
        if force:
            db.drop_all()
        db.create_all()

        # Идемпотентность: не перезаполнять, если данные уже есть
        if db.session.query(Book).count() > 0:
            print("БД уже заполнена — пропускаю. Для пересоздания: python seed.py --force")
            return

        # --- Роли ---
        admin_role = Role(name="admin", description="Суперпользователь, полный доступ к системе")
        moderator_role = Role(name="moderator", description="Редактирует книги и модерирует рецензии")
        user_role = Role(name="user", description="Оставляет рецензии и формирует подборки")
        db.session.add_all([admin_role, moderator_role, user_role])
        db.session.flush()

        # --- Пользователи ---
        admin = User(login="admin", last_name="Иванов", first_name="Иван",
                     middle_name="Иванович", role=admin_role)
        admin.set_password("admin")
        moderator = User(login="moderator", last_name="Петров", first_name="Пётр",
                         middle_name="Петрович", role=moderator_role)
        moderator.set_password("moderator")
        user = User(login="user", last_name="Сидоров", first_name="Сидор",
                    middle_name=None, role=user_role)
        user.set_password("user")
        db.session.add_all([admin, moderator, user])

        # --- Жанры ---
        genres = {name: Genre(name=name) for name in ALL_GENRES}
        db.session.add_all(genres.values())
        db.session.flush()

        # --- Книги + обложки ---
        folder = app.config["UPLOAD_FOLDER"]
        os.makedirs(folder, exist_ok=True)
        created = []
        missing = []
        for i, (title, author, year, publisher, pages, gnames, desc) in enumerate(BOOKS, start=1):
            book = Book(
                title=title, short_description=desc, year=year,
                publisher=publisher, author=author, pages=pages,
                genres=[genres[g] for g in gnames],
            )
            db.session.add(book)
            db.session.flush()

            src = find_cover(i)
            if src is None:
                missing.append(i)
                created.append(book)
                continue

            with open(src, "rb") as f:
                raw = f.read()
            md5_hash = hashlib.md5(raw).hexdigest()
            ext = os.path.splitext(src)[1].lower()
            filename = f"{md5_hash}{ext}"
            mime = mimetypes.guess_type(src)[0] or "image/jpeg"

            dst = os.path.join(folder, filename)
            if not os.path.exists(dst):
                with open(dst, "wb") as f:
                    f.write(raw)

            db.session.add(Cover(filename=filename, mime_type=mime,
                                 md5_hash=md5_hash, book_id=book.id))
            created.append(book)

        # --- Пара рецензий для примера ---
        db.session.add_all([
            Review(book=created[4], user=user, rating=5,
                   text="Гениальная книга, перечитываю каждый год!"),
            Review(book=created[9], user=user, rating=4,
                   text="Мрачно, но очень сильно. **Рекомендую.**"),
        ])

        db.session.commit()
        print(f"Готово. Добавлено книг: {len(created)}.")
        if missing:
            print(f"ВНИМАНИЕ: нет обложек для книг с номерами: {missing}")
            print(f"Положите картинки в {COVERS_SRC} и запустите снова.")
        print("Учётные записи: admin/admin, moderator/moderator, user/user")


if __name__ == "__main__":
    import sys
    run(force="--force" in sys.argv)
