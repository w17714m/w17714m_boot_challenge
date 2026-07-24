from app.main import app


def test_main_exports_application() -> None:
    assert app.title
    assert app.version == "0.1.0"
