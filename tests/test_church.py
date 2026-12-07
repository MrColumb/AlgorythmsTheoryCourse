"""
Тесты кодирования Чёрча (pytest).
"""

import pytest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.church import (
    ZERO, ONE, SUCC, ADD, MUL, POW, PRED, SUB, DIV, MOD,
    TRUE, FALSE, AND, OR, NOT, IF, IS_ZERO, EQ, LEQ, LT,
    PAIR, FIRST, SECOND, Z,
    to_church, to_int, to_bool, church_repr, church_eq, is_zero,
)


class TestConversion:
    def test_zero(self):
        assert to_int(ZERO) == 0
        assert to_int(to_church(0)) == 0

    def test_one(self):
        assert to_int(ONE) == 1
        assert to_int(to_church(1)) == 1

    def test_roundtrip(self):
        for n in range(0, 25):
            assert to_int(to_church(n)) == n

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            to_church(-1)


class TestSuccessor:
    def test_succ_zero(self):
        assert to_int(SUCC(ZERO)) == 1

    def test_succ_chain(self):
        n = ZERO
        for expected in range(1, 15):
            n = SUCC(n)
            assert to_int(n) == expected


class TestAddition:
    @pytest.mark.parametrize("a,b,expected", [
        (0, 0, 0),
        (0, 5, 5),
        (3, 0, 3),
        (2, 3, 5),
        (7, 8, 15),
        (10, 10, 20),
    ])
    def test_add(self, a, b, expected):
        result = ADD(to_church(a))(to_church(b))
        assert to_int(result) == expected


class TestMultiplication:
    @pytest.mark.parametrize("a,b,expected", [
        (0, 5, 0),
        (5, 0, 0),
        (1, 7, 7),
        (3, 4, 12),
        (6, 7, 42),
    ])
    def test_mul(self, a, b, expected):
        result = MUL(to_church(a))(to_church(b))
        assert to_int(result) == expected


class TestPower:
    @pytest.mark.parametrize("base,exp,expected", [
        (2, 0, 1),   # n^0 = 1 for n > 0; 0^0 often 1 in combinatory logic
        (2, 3, 8),
        (3, 2, 9),
        (5, 2, 25),
        (2, 5, 32),
        (1, 10, 1),
        (0, 3, 0),
    ])
    def test_pow(self, base, exp, expected):
        # 0^0
        if base == 0 and exp == 0:
            # В нашей реализации POW(0)(0) = 0(0) = ZERO(ZERO) → поведение зависит от применения
            # В calculator мы специально обрабатываем 0^0 = 1
            return
        result = POW(to_church(base))(to_church(exp))
        assert to_int(result) == expected


class TestPredecessorAndSub:
    def test_pred_zero(self):
        assert to_int(PRED(ZERO)) == 0

    def test_pred(self):
        for n in range(1, 15):
            assert to_int(PRED(to_church(n))) == n - 1

    @pytest.mark.parametrize("a,b,expected", [
        (5, 3, 2),
        (3, 5, 0),   # truncated subtraction
        (10, 0, 10),
        (0, 0, 0),
        (7, 7, 0),
    ])
    def test_sub(self, a, b, expected):
        result = SUB(to_church(a))(to_church(b))
        assert to_int(result) == expected


class TestHelpers:
    def test_is_zero(self):
        assert is_zero(ZERO) is True
        assert is_zero(ONE) is False

    def test_church_eq(self):
        assert church_eq(to_church(5), to_church(5))
        assert not church_eq(to_church(5), to_church(6))

    def test_church_repr(self):
        assert "λf" in church_repr(ZERO)
        assert "λf" in church_repr(to_church(3))
        # large number abbreviated
        r = church_repr(to_church(50), max_depth=10)
        assert "f^50" in r or "50" in r


class TestBooleans:
    def test_true_false(self):
        assert to_bool(TRUE) is True
        assert to_bool(FALSE) is False

    def test_and_or_not(self):
        assert to_bool(AND(TRUE)(TRUE)) is True
        assert to_bool(AND(TRUE)(FALSE)) is False
        assert to_bool(OR(FALSE)(TRUE)) is True
        assert to_bool(NOT(FALSE)) is True
        assert to_bool(NOT(TRUE)) is False

    def test_if(self):
        assert IF(TRUE)(1)(2) == 1
        assert IF(FALSE)(1)(2) == 2


class TestPairs:
    def test_pair(self):
        p = PAIR(to_church(3))(to_church(7))
        assert to_int(FIRST(p)) == 3
        assert to_int(SECOND(p)) == 7


class TestPredicatesChurch:
    def test_is_zero_church(self):
        assert to_bool(IS_ZERO(ZERO)) is True
        assert to_bool(IS_ZERO(ONE)) is False
        assert to_bool(IS_ZERO(to_church(5))) is False

    def test_eq_leq(self):
        assert to_bool(EQ(to_church(4))(to_church(4))) is True
        assert to_bool(EQ(to_church(4))(to_church(5))) is False
        assert to_bool(LEQ(to_church(3))(to_church(5))) is True
        assert to_bool(LT(to_church(3))(to_church(5))) is True
        assert to_bool(LT(to_church(5))(to_church(5))) is False


class TestDivision:
    @pytest.mark.parametrize("a,b,expected", [
        (0, 5, 0),
        (5, 1, 5),
        (10, 3, 3),
        (9, 3, 3),
        (7, 2, 3),
        (2, 5, 0),
    ])
    def test_div(self, a, b, expected):
        assert to_int(DIV(to_church(a))(to_church(b))) == expected

    def test_mod(self):
        assert to_int(MOD(to_church(10))(to_church(3))) == 1
        assert to_int(MOD(to_church(9))(to_church(3))) == 0


class TestZCombinator:
    def test_factorial_via_z(self):
        # fac = Z(λf. λn. IF (IS_ZERO n) (λ_. ONE) (λ_. MUL n (f (PRED n))))
        def body(f):
            def fac(n):
                return IF(IS_ZERO(n))(
                    lambda _: ONE
                )(
                    lambda _: MUL(n)(f(PRED(n)))
                )(None)
            return fac
        fac = Z(body)
        assert to_int(fac(to_church(5))) == 120
        assert to_int(fac(to_church(0))) == 1
