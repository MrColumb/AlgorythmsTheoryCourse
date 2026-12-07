"""
Реализация кодирования Чёрча (Church encoding):
  - натуральные числа и арифметика
  - булевы значения и логика
  - пары
  - Z-комбинатор (рекурсия при call-by-value)
  - целочисленное деление через Z-комбинатор

Число n:  n ≡ λf. λx. fⁿ(x)
"""

from __future__ import annotations
from typing import Callable, Any

ChurchNumeral = Callable[[Callable], Callable]
ChurchBool = Callable[[Any], Callable[[Any], Any]]

# ---------------------------------------------------------------------------
# Числа
# ---------------------------------------------------------------------------

ZERO: ChurchNumeral = lambda f: lambda x: x
ONE: ChurchNumeral = lambda f: lambda x: f(x)


def SUCC(n: ChurchNumeral) -> ChurchNumeral:
    """SUCC ≡ λn. λf. λx. f (n f x)"""
    return lambda f: lambda x: f(n(f)(x))


def to_church(n: int) -> ChurchNumeral:
    if n < 0:
        raise ValueError("Church-кодирование определено только для n >= 0")
    result = ZERO
    for _ in range(n):
        result = SUCC(result)
    return result


def to_int(n: ChurchNumeral) -> int:
    return n(lambda x: x + 1)(0)


def church_repr(n: ChurchNumeral, max_depth: int = 20) -> str:
    val = to_int(n)
    if val == 0:
        return "λf. λx. x"
    if val > max_depth:
        return f"λf. λx. f^{val}(x)"
    body = "x"
    for _ in range(val):
        body = f"f({body})"
    return f"λf. λx. {body}"


# ---------------------------------------------------------------------------
# Church-булевы
# ---------------------------------------------------------------------------

TRUE: ChurchBool = lambda a: lambda b: a
"""TRUE ≡ λa. λb. a"""

FALSE: ChurchBool = lambda a: lambda b: b
"""FALSE ≡ λa. λb. b"""


def AND(p: ChurchBool) -> Callable[[ChurchBool], ChurchBool]:
    """AND ≡ λp. λq. p q p"""
    return lambda q: p(q)(p)


def OR(p: ChurchBool) -> Callable[[ChurchBool], ChurchBool]:
    """OR ≡ λp. λq. p p q"""
    return lambda q: p(p)(q)


def NOT(p: ChurchBool) -> ChurchBool:
    """NOT ≡ λp. p FALSE TRUE"""
    return p(FALSE)(TRUE)


def IF(p: ChurchBool):
    """IF ≡ λp. λa. λb. p a b  (для ленивости a,b часто — thunks λ_. value)"""
    return lambda a: lambda b: p(a)(b)


def to_bool(p: ChurchBool) -> bool:
    """Church boolean → Python bool."""
    return p(True)(False)


# ---------------------------------------------------------------------------
# Пары
# ---------------------------------------------------------------------------

def PAIR(x):
    """PAIR ≡ λx. λy. λf. f x y"""
    return lambda y: (lambda f: f(x)(y))


def FIRST(p):
    """FIRST ≡ λp. p TRUE"""
    return p(TRUE)


def SECOND(p):
    """SECOND ≡ λp. p FALSE"""
    return p(FALSE)


# ---------------------------------------------------------------------------
# Арифметика
# ---------------------------------------------------------------------------

def ADD(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchNumeral]:
    """ADD ≡ λm. λn. λf. λx. m f (n f x)"""
    return lambda n: (lambda f: lambda x: m(f)(n(f)(x)))


def MUL(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchNumeral]:
    """MUL ≡ λm. λn. λf. m (n f)"""
    return lambda n: (lambda f: m(n(f)))


def POW(base: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchNumeral]:
    """POW ≡ λb. λe. e b"""
    return lambda exp: exp(base)


def PRED(n: ChurchNumeral) -> ChurchNumeral:
    """
    PRED через пару:
    PRED ≡ λn. λf. λx. n (λg. λh. h (g f)) (λu. x) (λu. u)
    """
    return lambda f: lambda x: n(
        lambda g: lambda h: h(g(f))
    )(lambda u: x)(lambda u: u)


def SUB(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchNumeral]:
    """SUB ≡ λm. λn. n PRED m"""
    return lambda n: n(PRED)(m)


# ---------------------------------------------------------------------------
# Предикаты через Church-булевы (без to_int)
# ---------------------------------------------------------------------------

def IS_ZERO(n: ChurchNumeral) -> ChurchBool:
    """
    IS_ZERO ≡ λn. n (λx. FALSE) TRUE
    Ноль: не применяет f → TRUE; иначе после первого применения — FALSE.
    """
    return n(lambda x: FALSE)(TRUE)


def LEQ(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchBool]:
    """m ≤ n  ≡  IS_ZERO (SUB m n)"""
    return lambda n: IS_ZERO(SUB(m)(n))


def LT(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchBool]:
    """m < n  ≡  NOT (LEQ n m)  ≡  NOT (IS_ZERO (SUB n m))"""
    return lambda n: NOT(LEQ(n)(m))


def GEQ(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchBool]:
    """m ≥ n  ≡  LEQ n m"""
    return lambda n: LEQ(n)(m)


def GT(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchBool]:
    """m > n  ≡  LT n m"""
    return lambda n: LT(n)(m)


def EQ(m: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchBool]:
    """m = n  ≡  AND (LEQ m n) (LEQ n m)"""
    return lambda n: AND(LEQ(m)(n))(LEQ(n)(m))


def is_zero(n: ChurchNumeral) -> bool:
    """Python-обёртка: IS_ZERO через Church boolean."""
    return to_bool(IS_ZERO(n))


def church_eq(a: ChurchNumeral, b: ChurchNumeral) -> bool:
    """Python-обёртка: EQ через Church boolean."""
    return to_bool(EQ(a)(b))


# ---------------------------------------------------------------------------
# Z-комбинатор (рекурсия при вызове по значению)
# Z ≡ λf. (λx. f (λv. x x v)) (λx. f (λv. x x v))
# ---------------------------------------------------------------------------

def Z(f):
    """Z-комбинатор: Z(f) = f(λv. Z(f)(v)) без немедленного расхождения."""
    return (lambda x: f(lambda v: x(x)(v)))(lambda x: f(lambda v: x(x)(v)))


# ---------------------------------------------------------------------------
# Деление (целочисленное) через Z-комбинатор
# div n m = 0, если n < m; иначе 1 + div (n - m) m
# (деление на 0 — ошибка на уровне калькулятора)
# ---------------------------------------------------------------------------

def DIV(n: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchNumeral]:
    """
    DIV ≡ Z (λf. λn. λm.
            IF (LT n m)
               (λ_. ZERO)
               (λ_. SUCC (f (SUB n m) m))
               _)

    Thunks (λ_. ...) нужны, чтобы не вычислять обе ветки сразу (Python — CBV).
    """
    def body(f):
        def div_n(n_):
            def div_m(m_):
                # IF (LT n m) (λ_. ZERO) (λ_. SUCC (f (SUB n m) m)) applied to dummy
                return IF(LT(n_)(m_))(
                    lambda _: ZERO
                )(
                    lambda _: SUCC(f(SUB(n_)(m_))(m_))
                )(None)
            return div_m
        return div_n

    return Z(body)(n)


def MOD(n: ChurchNumeral) -> Callable[[ChurchNumeral], ChurchNumeral]:
    """
    Остаток: n - m * (n / m)
    MOD ≡ λn. λm. SUB n (MUL m (DIV n m))
    """
    return lambda m: SUB(n)(MUL(m)(DIV(n)(m)))
