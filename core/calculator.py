"""
Высокоуровневый калькулятор, использующий кодирование Чёрча.
Все вычисления проходят через Church-числительные.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
import math
import time

from .church import (
    to_church, to_int, church_repr, is_zero,
    ADD, MUL, POW, SUB, DIV, MOD, SUCC, PRED, ZERO, ONE,
)


@dataclass
class CalculationRecord:
    """Запись об одном вычислении."""
    id: Optional[int] = None
    expression: str = ""
    operand1: int = 0
    operator: str = ""
    operand2: Optional[int] = None
    result: int = 0
    remainder: Optional[int] = None
    church_repr_result: str = ""
    duration_ms: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    source: str = "desktop"


class ChurchCalculator:
    """Калькулятор на основе кодирования Чёрча."""

    SUPPORTED_OPS = {"+", "-", "*", "/", "mod", "^", "succ", "pred"}

    # Лимиты производительности Church-кодирования
    MAX_DIV_OPERAND = 200
    MAX_POW_RESULT = 100_000 - 1    # a^b < 10^5
    MAX_POW_EXPONENT = 30           # жёсткий потолок показателя
    MAX_INPUT_RECOMMENDED = 1000

    def __init__(self, history_limit: int = 100):
        self._history: List[CalculationRecord] = []
        self.history_limit = history_limit

    @classmethod
    def check_pow_limits(cls, a: int, b: int) -> None:
        """Умная проверка a^b: учитывает и основание, и показатель."""
        if b < 0:
            raise ValueError("Показатель степени должен быть неотрицательным")
        if a == 0 and b == 0:
            return
        if a <= 1:
            # 0^n, 1^n — дёшево
            return
        if b > cls.MAX_POW_EXPONENT:
            raise ValueError(
                f"Слишком большой показатель степени (лимит: {cls.MAX_POW_EXPONENT}). "
                f"Для Church-кодирования  a^{b}  слишком дорого."
            )
        # Оценка результата без полного вычисления при огромных числах
        # a**b <= MAX_POW_RESULT  ⇔  b * log(a) <= log(MAX_POW_RESULT)
        try:
            if b * math.log(a) > math.log(cls.MAX_POW_RESULT) + 1e-9:
                # для сообщения посчитаем эталон, если влезает в float
                est = a ** b
                raise ValueError(
                    f"Слишком большая степень для Church-кодирования: {a}^{b} = {est}. "
                    f"Допустимы результаты a^b < 10^5 "
                    f"(например, 2^16={2**16}, 3^10={3**10}, 10^4={10**4})."
                )
        except OverflowError:
            raise ValueError(
                f"Слишком большая степень для Church-кодирования: {a}^{b}. "
                f"Допустимы результаты a^b < 10^5."
            ) from None


    def calculate(
        self,
        a: int,
        op: str,
        b: Optional[int] = None,
        source: str = "desktop",
    ) -> CalculationRecord:
        if a < 0 or (b is not None and b < 0):
            raise ValueError("Поддерживаются только неотрицательные целые числа")

        op = op.strip().lower()
        if op not in self.SUPPORTED_OPS:
            raise ValueError(
                f"Неподдерживаемая операция: {op}. Доступны: {sorted(self.SUPPORTED_OPS)}"
            )

        start = time.perf_counter()
        result_church = None
        expression = ""
        remainder_val = None

        try:
            if op in ("+", "-", "*"):
                if b is None:
                    raise ValueError("Требуется второй операнд")
                ca, cb = to_church(a), to_church(b)
                if op == "+":
                    result_church = ADD(ca)(cb)
                    expression = f"{a} + {b}"
                elif op == "-":
                    result_church = SUB(ca)(cb)
                    expression = f"{a} - {b}"
                else:
                    result_church = MUL(ca)(cb)
                    expression = f"{a} * {b}"

            elif op == "/":
                if b is None:
                    raise ValueError("Для деления требуется второй операнд")
                if b == 0:
                    raise ValueError("Деление на ноль")
                if a > self.MAX_DIV_OPERAND or b > self.MAX_DIV_OPERAND:
                    raise ValueError(
                        f"Слишком большие операнды для Church-деления "
                        f"(лимит: {self.MAX_DIV_OPERAND})"
                    )
                ca, cb = to_church(a), to_church(b)
                result_church = DIV(ca)(cb)
                remainder_val = to_int(MOD(ca)(cb))
                expression = f"{a} / {b}"

            elif op == "mod":
                if b is None:
                    raise ValueError("Для MOD требуется второй операнд")
                if b == 0:
                    raise ValueError("MOD на ноль")
                if a > self.MAX_DIV_OPERAND or b > self.MAX_DIV_OPERAND:
                    raise ValueError(
                        f"Слишком большие операнды для Church-MOD "
                        f"(лимит: {self.MAX_DIV_OPERAND})"
                    )
                ca, cb = to_church(a), to_church(b)
                result_church = MOD(ca)(cb)
                expression = f"{a} mod {b}"

            elif op == "^":
                if b is None:
                    raise ValueError("Для возведения в степень требуется второй операнд")
                self.check_pow_limits(a, b)
                expression = f"{a} ^ {b}"
                if a == 0 and b == 0:
                    result_church = ONE
                else:
                    ca, cb = to_church(a), to_church(b)
                    result_church = POW(ca)(cb)

            elif op == "succ":
                ca = to_church(a)
                result_church = SUCC(ca)
                expression = f"succ({a})"

            elif op == "pred":
                ca = to_church(a)
                result_church = PRED(ca)
                expression = f"pred({a})"

            result_int = to_int(result_church)
        except RecursionError:
            raise ValueError(
                "Превышена максимальная глубина рекурсии при Church-вычислении. "
                f"Операнды слишком велики для кодирования Чёрча "
                f"(a={a}"
                + (f", b={b}" if b is not None else "")
                + f", операция «{op}»). "
                "Обычно это происходит при числах порядка ~1000 и выше. "
                f"Для деления/mod лимит {self.MAX_DIV_OPERAND}; "
                f"для степени — результат a^b < 10^5."
            ) from None
        except MemoryError:
            raise ValueError(
                "Недостаточно памяти для Church-вычисления с такими операндами. "
                "Уменьшите числа."
            ) from None

        duration = (time.perf_counter() - start) * 1000

        record = CalculationRecord(
            expression=expression,
            operand1=a,
            operator=op,
            operand2=b,
            result=result_int,
            remainder=remainder_val if op == "/" else None,
            church_repr_result=church_repr(result_church),
            duration_ms=round(duration, 3),
            source=source,
        )
        self._add_to_history(record)
        return record

    def _add_to_history(self, record: CalculationRecord) -> None:
        self._history.append(record)
        if len(self._history) > self.history_limit:
            self._history = self._history[-self.history_limit:]

    @property
    def history(self) -> List[CalculationRecord]:
        return list(self._history)

    def clear_history(self) -> None:
        self._history.clear()

    def get_info(self, n: int) -> Dict[str, Any]:
        """Информация о Church-представлении числа.

        Для небольших n строится полный терм; для больших — компактная запись
        λf. λx. f^n(x), чтобы UI не падал на глубине рекурсии to_int.
        """
        if n < 0:
            raise ValueError("Только неотрицательные числа")
        if n == 0:
            return {
                "value": 0,
                "church_lambda": "λf. λx. x",
                "python_int": 0,
                "is_zero": True,
            }
        # Полный терм / to_int на ~1000+ упираются в sys.getrecursionlimit()
        if n > 40:
            return {
                "value": n,
                "church_lambda": f"λf. λx. f^{n}(x)",
                "python_int": n,
                "is_zero": False,
            }
        try:
            c = to_church(n)
            return {
                "value": n,
                "church_lambda": church_repr(c),
                "python_int": to_int(c),
                "is_zero": is_zero(c),
            }
        except RecursionError:
            return {
                "value": n,
                "church_lambda": f"λf. λx. f^{n}(x)",
                "python_int": n,
                "is_zero": n == 0,
            }

    @staticmethod
    def limits_text() -> str:
        return (
            "Лимиты: n ≥ 0; ввод до 6 цифр; "
            f"деление/mod — операнды ≤ {ChurchCalculator.MAX_DIV_OPERAND}; "
            f"степень: результат a^b < 10^5 "
            f"(например 2^16={2**16}, 10^4={10**4}; 10^5 — нельзя). "
            "Числа ~1000+ могут вызвать переполнение стека рекурсии."
        )
