"""
Ядро калькулятора на кодировании Чёрча.
"""

from .church import (
    ZERO, ONE, SUCC, ADD, MUL, POW, PRED, SUB, DIV, MOD,
    TRUE, FALSE, AND, OR, NOT, IF, IS_ZERO, EQ, LEQ, LT,
    PAIR, FIRST, SECOND, Z,
    to_church, to_int, to_bool, church_repr, is_zero, church_eq,
)
from .calculator import ChurchCalculator

__all__ = [
    "ZERO", "ONE", "SUCC", "ADD", "MUL", "POW", "PRED", "SUB", "DIV", "MOD",
    "TRUE", "FALSE", "AND", "OR", "NOT", "IF", "IS_ZERO", "EQ", "LEQ", "LT",
    "PAIR", "FIRST", "SECOND", "Z",
    "to_church", "to_int", "to_bool", "church_repr", "is_zero", "church_eq",
    "ChurchCalculator",
]
