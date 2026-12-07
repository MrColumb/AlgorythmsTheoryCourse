"""
Тесты высокоуровневого калькулятора и БД.
"""

import pytest
import sys
from pathlib import Path
import tempfile
import os

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.calculator import ChurchCalculator, CalculationRecord
from db.database import Database, reset_db


@pytest.fixture
def calc():
    return ChurchCalculator()


@pytest.fixture
def tmp_db():
    """Изолированная SQLite только для тестов (не трогает Docker Postgres)."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "test.db")
        reset_db()
        db = Database(f"sqlite:///{db_path}")
        yield db
        reset_db()


class TestCalculator:
    def test_add(self, calc):
        r = calc.calculate(3, "+", 4)
        assert r.result == 7
        assert r.expression == "3 + 4"
        assert "λf" in r.church_repr_result

    def test_mul(self, calc):
        r = calc.calculate(6, "*", 7)
        assert r.result == 42

    def test_pow(self, calc):
        r = calc.calculate(2, "^", 5)
        assert r.result == 32

    def test_div(self, calc):
        assert calc.calculate(10, "/", 3).result == 3
        assert calc.calculate(7, "/", 7).result == 1
        assert calc.calculate(2, "/", 5).result == 0
        with pytest.raises(ValueError):
            calc.calculate(5, "/", 0)

    def test_sub(self, calc):
        r = calc.calculate(10, "-", 3)
        assert r.result == 7
        r2 = calc.calculate(3, "-", 10)
        assert r2.result == 0  # truncated

    def test_succ_pred(self, calc):
        assert calc.calculate(5, "succ").result == 6
        assert calc.calculate(5, "pred").result == 4
        assert calc.calculate(0, "pred").result == 0

    def test_zero_pow_zero(self, calc):
        r = calc.calculate(0, "^", 0)
        assert r.result == 1

    def test_negative_raises(self, calc):
        with pytest.raises(ValueError):
            calc.calculate(-1, "+", 2)

    def test_unsupported_op(self, calc):
        with pytest.raises(ValueError):
            calc.calculate(1, "%", 2)

    def test_history(self, calc):
        calc.calculate(1, "+", 1)
        calc.calculate(2, "*", 3)
        assert len(calc.history) == 2
        calc.clear_history()
        assert len(calc.history) == 0

    def test_get_info(self, calc):
        info = calc.get_info(4)
        assert info["value"] == 4
        assert info["python_int"] == 4
        assert "λf" in info["church_lambda"]


class TestDatabase:
    def test_save_and_get(self, tmp_db, calc):
        record = calc.calculate(2, "+", 3, source="test")
        rid = tmp_db.save_record(record)
        assert rid is not None and rid > 0

        history = tmp_db.get_history(limit=10)
        assert len(history) >= 1
        assert history[0].result == 5
        assert history[0].expression == "2 + 3"

    def test_count_and_clear(self, tmp_db, calc):
        for i in range(5):
            r = calc.calculate(i, "+", 1, source="test")
            tmp_db.save_record(r)
        assert tmp_db.count() == 5
        tmp_db.clear_history()
        assert tmp_db.count() == 0

    def test_filter_by_source(self, tmp_db, calc):
        r1 = calc.calculate(1, "+", 1, source="desktop")
        r2 = calc.calculate(2, "+", 2, source="web")
        tmp_db.save_record(r1)
        tmp_db.save_record(r2)
        web = tmp_db.get_history(source="web")
        assert all(x.source == "web" for x in web)
        assert len(web) == 1
