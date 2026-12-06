import json

import pytest

from storage.user_storage import UserStorage
from weather.models import City

SPB = City("Санкт-Петербург", "Россия", 59.94, 30.31)


def test_unknown_user_has_no_city(tmp_path):
    storage = UserStorage(str(tmp_path / "users.json"))
    assert storage.get_city(1) is None


def test_city_is_saved_to_file(tmp_path):
    path = str(tmp_path / "users.json")
    UserStorage(path).set_city(1, SPB)
    # новый объект читает тот же файл - как после перезапуска бота
    assert UserStorage(path).get_city(1) == SPB


def test_broken_file_does_not_crash(tmp_path):
    path = tmp_path / "users.json"
    path.write_text("{broken", encoding="utf-8")
    assert UserStorage(str(path)).get_city(1) is None


def test_failed_save_preserves_cities_on_disk_and_in_memory(tmp_path, monkeypatch):
    path = tmp_path / "users.json"
    storage = UserStorage(str(path))
    storage.set_city(1, SPB)
    original = path.read_bytes()
    moscow = City("Москва", "Россия", 55.75, 37.62)

    def write_then_fail(data, file, **kwargs):
        file.write("{")
        raise OSError("write interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(json, "dump", write_then_fail)
        with pytest.raises(OSError, match="write interrupted"):
            storage.set_city(1, moscow)

    assert path.read_bytes() == original
    assert storage.get_city(1) == SPB
    assert list(tmp_path.iterdir()) == [path]
    storage.set_city(1, moscow)
    assert UserStorage(str(path)).get_city(1) == moscow
