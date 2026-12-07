"""
Высокоуровневый калькулятор, использующий кодирование Чёрча.
Все вычисления проходят через Church-числительные.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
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
    source: str = "desktop"  # desktop | web | cli


class ChurchCalculator:
    """
    Калькулятор на основе кодирования Чёрча.

    Поддерживаемые операции:
        +   сложение (ADD)
        -   вычитание (SUB, результат >= 0)
        *   умножение (MUL)
        /   целочисленное деление (DIV через Z-комбинатор)
        ^   возведение в степень (POW)
        succ  successor
        pred  predecessor
    """

    SUPPORTED_OPS = {"+", "-", "*", "/", "mod", "^", "succ", "pred"}

    # Лимиты производительности Church-кодирования
    MAX_DIV_OPERAND = 200
    MAX_POW_EXPONENT = 12
    MAX_INPUT_RECOMMENDED = 1000


    def __init__(self, history_limit: int = 100):
        self._history: List[CalculationRecord] = []
        self.history_limit = history_limit

    def calculate(
        self,
        a: int,
        op: str,
        b: Optional[int] = None,
        source: str = "desktop",
    ) -> CalculationRecord:
        """
        Выполняет операцию через Church-кодирование.

        Параметры:
            a      — первый операнд (натуральное число)
            op     — операция
            b      — второй операнд (для бинарных операций)
            source — источник запроса (для логирования)
        """
        if a < 0 or (b is not None and b < 0):
            raise ValueError("Поддерживаются только неотрицательные целые числа")

        op = op.strip().lower()
        if op not in self.SUPPORTED_OPS:
            raise ValueError(f"Неподдерживаемая операция: {op}. Доступны: {self.SUPPORTED_OPS}")

        start = time.perf_counter()

        ca = to_church(a)
        result_church = None
        expression = ""
        remainder_val = None

        if op == "+":
            if b is None:
                raise ValueError("Для сложения требуется второй операнд")
            cb = to_church(b)
            result_church = ADD(ca)(cb)
            expression = f"{a} + {b}"
        elif op == "-":
            if b is None:
                raise ValueError("Для вычитания требуется второй операнд")
            cb = to_church(b)
            result_church = SUB(ca)(cb)
            expression = f"{a} - {b}"
        elif op == "*":
            if b is None:
                raise ValueError("Для умножения требуется второй операнд")
            cb = to_church(b)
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
            cb = to_church(b)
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
            cb = to_church(b)
            result_church = MOD(ca)(cb)
            expression = f"{a} mod {b}"
        elif op == "^":
            if b is None:
                raise ValueError("Для возведения в степень требуется второй операнд")
            if a > 1 and b > self.MAX_POW_EXPONENT:
                raise ValueError(
                    f"Слишком большая степень (лимит показателя: {self.MAX_POW_EXPONENT})"
                )
            if a == 0 and b == 0:
                # 0^0 обычно принимается как 1 в комбинаторной логике
                result_church = ONE
            else:
                cb = to_church(b)
                result_church = POW(ca)(cb)
            expression = f"{a} ^ {b}"
        elif op == "succ":
            result_church = SUCC(ca)
            expression = f"succ({a})"
        elif op == "pred":
            result_church = PRED(ca)
            expression = f"pred({a})"

        result_int = to_int(result_church)
        duration = (time.perf_counter() - start) * 1000  # ms
        if op != "/":
            remainder_val = None

        record = CalculationRecord(
            expression=expression,
            operand1=a,
            operator=op,
            operand2=b,
            result=result_int,
            remainder=remainder_val,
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
        """Возвращает подробную информацию о Church-представлении числа."""
        if n < 0:
            raise ValueError("Только неотрицательные числа")
        c = to_church(n)
        return {
            "value": n,
            "church_lambda": church_repr(c),
            "python_int": to_int(c),
            "is_zero": is_zero(c),
        }

    @staticmethod
    def limits_text() -> str:
        """Краткое описание лимитов для UI."""
        return (
            "Лимиты: только n ≥ 0; "
            f"деление/mod — операнды ≤ {ChurchCalculator.MAX_DIV_OPERAND}; "
            f"степень a^b при a>1 — b ≤ {ChurchCalculator.MAX_POW_EXPONENT}; "
            f"рекомендуемый ввод ≤ {ChurchCalculator.MAX_INPUT_RECOMMENDED} "
            "(большие числа замедляют Church-кодирование)."
        )
