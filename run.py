from app import create_app, db

app = create_app()


@app.cli.command("init-db")
def init_db():
    """Создаёт таблицы в БД."""
    db.create_all()
    print("Таблицы созданы.")


if __name__ == "__main__":
    app.run(debug=True)
