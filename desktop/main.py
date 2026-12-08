#!/usr/bin/env python3
"""
Десктопный калькулятор с кодированием Чёрча.
Интерфейс: PyQt6, современный дизайн, светлая/тёмная тема.
"""

from __future__ import annotations
import sys
import csv
import os
from pathlib import Path

# Добавляем корень проекта в PYTHONPATH
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QGridLayout, QPushButton, QLabel, QLineEdit, QTextEdit,
    QFrame, QComboBox, QMessageBox, QSizePolicy, QSpacerItem,
    QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView,
    QFileDialog,
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QPalette, QColor, QAction

from core.calculator import ChurchCalculator, CalculationRecord
from db.database import get_db


# ---------------------------------------------------------------------------
# Стили (QSS)
# ---------------------------------------------------------------------------

LIGHT_THEME = """
QMainWindow, QWidget {
    background-color: #ffffff;
    color: #1a1a1a;
    font-family: 'Segoe UI', 'Roboto', sans-serif;
}
QFrame#card {
    background-color: #ffffff;
    border-radius: 10px;
    border: 1px solid #e5e7eb;
}
QLabel#title {
    font-size: 22px;
    font-weight: 700;
    color: #1a1a1a;
}
QLabel#subtitle {
    font-size: 13px;
    color: #6b7280;
}
QLineEdit, QTextEdit {
    background-color: #f9fafb;
    border: 2px solid #e5e7eb;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 16px;
    color: #1a1a1a;
    selection-background-color: #f97316;
}
QLineEdit:focus, QTextEdit:focus {
    border-color: #f97316;
}
QPushButton {
    background-color: #e5e7eb;
    border: none;
    border-radius: 8px;
    padding: 12px;
    font-size: 16px;
    font-weight: 600;
    color: #1a1a1a;
}
QPushButton:hover {
    background-color: #d1d5db;
}
QPushButton:pressed {
    background-color: #9ca3af;
}
QPushButton#opBtn {
    background-color: #f97316;
    color: white;
}
QPushButton#opBtn:hover {
    background-color: #ea580c;
}
QPushButton#eqBtn {
    background-color: #f97316;
    color: white;
}
QPushButton#eqBtn:hover {
    background-color: #ea580c;
}
QPushButton#clearBtn {
    background-color: #f97316;
    color: white;
}
QPushButton#clearBtn:hover {
    background-color: #ea580c;
}
QPushButton#themeBtn {
    background-color: #f97316;
    color: white;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
}
QPushButton#themeBtn:hover {
    background-color: #ea580c;
}
QComboBox {
    background-color: #f9fafb;
    border: 2px solid #e5e7eb;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 14px;
}
QTableWidget {
    background-color: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    gridline-color: #e5e7eb;
}
QHeaderView::section {
    background-color: #f3f4f6;
    padding: 8px;
    border: none;
    font-weight: 600;
}
QTabWidget::pane {
    border: none;
    background: transparent;
}
QTabBar::tab {
    background: #e5e7eb;
    border-radius: 6px;
    padding: 8px 20px;
    margin-right: 4px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background: #f97316;
    color: white;
}
"""

DARK_THEME = """
QMainWindow, QWidget {
    background-color: #2d2d2d;
    color: #e5e5e5;
    font-family: 'Segoe UI', 'Roboto', sans-serif;
}
QFrame#card {
    background-color: #3a3a3a;
    border-radius: 10px;
    border: 1px solid #4a4a4a;
}
QLabel#title {
    font-size: 22px;
    font-weight: 700;
    color: #f5f5f5;
}
QLabel#subtitle {
    font-size: 13px;
    color: #a3a3a3;
}
QLineEdit, QTextEdit {
    background-color: #262626;
    border: 2px solid #4a4a4a;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 16px;
    color: #e5e5e5;
    selection-background-color: #f97316;
}
QLineEdit:focus, QTextEdit:focus {
    border-color: #f97316;
}
QPushButton {
    background-color: #525252;
    border: none;
    border-radius: 8px;
    padding: 12px;
    font-size: 16px;
    font-weight: 600;
    color: #f5f5f5;
}
QPushButton:hover {
    background-color: #636363;
}
QPushButton:pressed {
    background-color: #737373;
}
QPushButton#opBtn {
    background-color: #f97316;
    color: white;
}
QPushButton#opBtn:hover {
    background-color: #ea580c;
}
QPushButton#eqBtn {
    background-color: #f97316;
    color: white;
}
QPushButton#eqBtn:hover {
    background-color: #ea580c;
}
QPushButton#clearBtn {
    background-color: #f97316;
    color: white;
}
QPushButton#clearBtn:hover {
    background-color: #ea580c;
}
QPushButton#themeBtn {
    background-color: #f97316;
    color: white;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
}
QPushButton#themeBtn:hover {
    background-color: #ea580c;
}
QComboBox {
    background-color: #262626;
    border: 2px solid #4a4a4a;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 14px;
    color: #e5e5e5;
}
QTableWidget {
    background-color: #3a3a3a;
    border: 1px solid #4a4a4a;
    border-radius: 8px;
    gridline-color: #4a4a4a;
    color: #e5e5e5;
}
QHeaderView::section {
    background-color: #2d2d2d;
    padding: 8px;
    border: none;
    font-weight: 600;
    color: #a3a3a3;
}
QTabWidget::pane {
    border: none;
    background: transparent;
}
QTabBar::tab {
    background: #525252;
    border-radius: 6px;
    padding: 8px 20px;
    margin-right: 4px;
    font-weight: 600;
    color: #e5e5e5;
}
QTabBar::tab:selected {
    background: #f97316;
    color: white;
}
"""


class CalculatorWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.calc = ChurchCalculator()
        self.db = get_db()
        self.is_dark = False
        self.current_op = None
        self.first_operand = None
        self.just_evaluated = False  # после = / succ / pred — новый ввод заменяет результат

        self.setWindowTitle("Church Encoding Calculator")
        self.setMinimumSize(720, 640)
        self.resize(820, 700)

        self._build_menu()
        self._build_ui()
        self.apply_theme(False)
        self._load_history()

    def _build_menu(self):
        """Верхняя панель меню: Файл → Экспорт / Выход."""
        menubar = self.menuBar()
        file_menu = menubar.addMenu("Файл")

        export_action = QAction("Экспорт истории в CSV…", self)
        export_action.setShortcut("Ctrl+E")
        export_action.setStatusTip("Сохранить историю вычислений в CSV")
        export_action.triggered.connect(self._export_csv)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QAction("Выход", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.setStatusTip("Закрыть приложение")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(20, 16, 20, 16)
        root_layout.setSpacing(12)

        # --- Header ---
        header = QHBoxLayout()
        title_block = QVBoxLayout()
        self.title_label = QLabel("Калькулятор Чёрча")
        self.title_label.setObjectName("title")
        self.subtitle_label = QLabel("Арифметика через λ-исчисление · Church Encoding")
        self.subtitle_label.setObjectName("subtitle")
        title_block.addWidget(self.title_label)
        title_block.addWidget(self.subtitle_label)
        header.addLayout(title_block)
        header.addStretch()

        self.theme_btn = QPushButton("🌙 Тёмная")
        self.theme_btn.setObjectName("themeBtn")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.clicked.connect(self.toggle_theme)
        header.addWidget(self.theme_btn)
        root_layout.addLayout(header)

        # --- Tabs ---
        self.tabs = QTabWidget()
        root_layout.addWidget(self.tabs)

        # Tab 1: Calculator
        calc_tab = QWidget()
        calc_layout = QVBoxLayout(calc_tab)
        calc_layout.setSpacing(14)

        # Display card
        display_card = QFrame()
        display_card.setObjectName("card")
        display_layout = QVBoxLayout(display_card)
        display_layout.setContentsMargins(20, 16, 20, 16)

        self.expression_label = QLabel("")
        self.expression_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.expression_label.setStyleSheet("font-size: 14px; color: #6b7280;")
        display_layout.addWidget(self.expression_label)

        self.display = QLineEdit("0")
        self.display.setReadOnly(True)
        self.display.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.display.setFont(QFont("Consolas", 28, QFont.Weight.Bold))
        self.display.setMinimumHeight(56)
        display_layout.addWidget(self.display)

        self.church_label = QLabel("Church: λf. λx. x")
        self.church_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.church_label.setWordWrap(True)
        self.church_label.setStyleSheet("font-size: 12px; font-family: Consolas; color: #8b5cf6;")
        display_layout.addWidget(self.church_label)

        calc_layout.addWidget(display_card)

        # Buttons
        btn_card = QFrame()
        btn_card.setObjectName("card")
        grid = QGridLayout(btn_card)
        grid.setContentsMargins(16, 16, 16, 16)
        grid.setSpacing(10)

        # Раскладка:
        # C  ⌫  pred  succ
        # 1  2  3     +
        # 4  5  6     -
        # 7  8  9     *
        # .  0  .     /
        # Info  =  mod  ^
        buttons = [
            ("C", 0, 0, "clearBtn"), ("⌫", 0, 1, "clearBtn"), ("pred", 0, 2, "opBtn"), ("succ", 0, 3, "opBtn"),
            ("1", 1, 0, None), ("2", 1, 1, None), ("3", 1, 2, None), ("+", 1, 3, "opBtn"),
            ("4", 2, 0, None), ("5", 2, 1, None), ("6", 2, 2, None), ("-", 2, 3, "opBtn"),
            ("7", 3, 0, None), ("8", 3, 1, None), ("9", 3, 2, None), ("*", 3, 3, "opBtn"),
            (None, 4, 0, None), ("0", 4, 1, None), (None, 4, 2, None), ("/", 4, 3, "opBtn"),
            ("Info", 5, 0, "opBtn"), ("=", 5, 1, "eqBtn"), ("mod", 5, 2, "opBtn"), ("^", 5, 3, "opBtn"),
        ]

        for text, row, col, obj_name in buttons:
            if text is None:
                spacer = QWidget()
                spacer.setMinimumHeight(48)
                grid.addWidget(spacer, row, col)
                continue
            btn = QPushButton(text)
            btn.setMinimumHeight(48)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if obj_name:
                btn.setObjectName(obj_name)
            btn.clicked.connect(lambda checked, t=text: self.on_button(t))
            grid.addWidget(btn, row, col)

        calc_layout.addWidget(btn_card)

        # Info / last result
        self.info_label = QLabel(ChurchCalculator.limits_text())
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("font-size: 12px; padding: 4px;")
        calc_layout.addWidget(self.info_label)

        self.tabs.addTab(calc_tab, "Калькулятор")

        # Tab 2: History
        hist_tab = QWidget()
        hist_layout = QVBoxLayout(hist_tab)

        hist_header = QHBoxLayout()
        hist_header.addWidget(QLabel("История вычислений (из БД)"))
        hist_header.addStretch()
        refresh_btn = QPushButton("Обновить")
        refresh_btn.clicked.connect(self._load_history)
        hist_header.addWidget(refresh_btn)
        export_btn = QPushButton("Экспорт CSV")
        export_btn.clicked.connect(self._export_csv)
        hist_header.addWidget(export_btn)
        clear_btn = QPushButton("Очистить")
        clear_btn.setObjectName("clearBtn")
        clear_btn.clicked.connect(self._clear_history)
        hist_header.addWidget(clear_btn)
        hist_layout.addLayout(hist_header)

        self.history_table = QTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(
            ["Выражение", "Результат", "Church", "Время (мс)", "Источник", "Дата"]
        )
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        hist_layout.addWidget(self.history_table)

        self.tabs.addTab(hist_tab, "История")

        # Tab 3: About Church
        about_tab = QWidget()
        about_layout = QVBoxLayout(about_tab)
        about_text = QTextEdit()
        about_text.setReadOnly(True)
        about_text.setHtml("""
        <h2>Кодирование Чёрча (Church Encoding)</h2>
        <p>Кодирование Чёрча — способ представления данных и операций исключительно
        с помощью функций (лямбда-термов). Натуральное число <b>n</b> кодируется как:</p>
        <pre style="background:#1e293b;color:#e2e8f0;padding:12px;border-radius:8px;">
n ≡ λf. λx. fⁿ(x)
        </pre>
        <p>То есть функция, которая применяет переданную функцию <code>f</code> ровно <b>n</b> раз
        к аргументу <code>x</code>.</p>

        <h3>Основные операции</h3>
        <ul>
            <li><b>Successor (succ)</b>: λn. λf. λx. f (n f x)</li>
            <li><b>Сложение / умножение / степень</b></li>
            <li><b>Деление и MOD</b> — через Z-комбинатор и предикаты Church</li>
            <li><b>Предшественник</b>: классическая конструкция через пару</li>
        </ul>

                <h3>Лимиты программы</h3>
        <ul>
            <li>Только неотрицательные целые числа; ввод до 6 цифр</li>
            <li>Деление и <code>mod</code>: операнды ≤ 200</li>
            <li>Степень <code>a^b</code>: результат должен быть &lt; 10<sup>5</sup>
                (например 2<sup>16</sup>=65536, 10<sup>4</sup>=10000; 10<sup>5</sup> — нельзя)</li>
            <li>Числа порядка ~1000 и выше при вычислениях могут вызвать переполнение стека рекурсии</li>
            <li>Превью Church для больших n показывается в компактном виде λf. λx. f<sup>n</sup>(x)</li>
        </ul>


        <p>Все вычисления выполняются через Church-числительные,
        затем результат преобразуется в обычное целое для отображения.</p>
        """)
        about_layout.addWidget(about_text)
        self.tabs.addTab(about_tab, "О кодировании")

    def apply_theme(self, dark: bool):
        self.is_dark = dark
        self.setStyleSheet(DARK_THEME if dark else LIGHT_THEME)
        self.theme_btn.setText("☀️ Светлая" if dark else "🌙 Тёмная")

    def toggle_theme(self):
        self.apply_theme(not self.is_dark)

    def on_button(self, text: str):
        if text.isdigit():
            current = self.display.text()
            if self.just_evaluated or current == "0":
                self.display.setText(text)
                self.just_evaluated = False
            else:
                # ограничение длины ввода — иначе UI зависает на to_church при огромных n
                if len(current) >= 6:
                    self.info_label.setText(
                        "Слишком длинное число (макс. 6 цифр). "
                        + ChurchCalculator.limits_text()
                    )
                    return
                self.display.setText(current + text)
            self._update_church_preview()
        elif text == "C":
            self.display.setText("0")
            self.expression_label.setText("")
            self.church_label.setText("Church: λf. λx. x")
            self.first_operand = None
            self.current_op = None
            self.just_evaluated = False
            self.info_label.setText(ChurchCalculator.limits_text())
        elif text == "⌫":
            if self.just_evaluated:
                # после результата backspace начинает с нуля
                self.display.setText("0")
                self.just_evaluated = False
            else:
                current = self.display.text()
                self.display.setText("0" if len(current) <= 1 else current[:-1])
            self._update_church_preview()
        elif text in ("+", "-", "*", "/", "^", "mod"):
            try:
                self.first_operand = int(self.display.text())
                self.current_op = text
                self.expression_label.setText(f"{self.first_operand} {text}")
                self.display.setText("0")
                self.just_evaluated = False
            except ValueError:
                self.info_label.setText("Ошибка: некорректное число")
        elif text in ("succ", "pred"):
            # унарная операция — самостоятельное вычисление, сброс бинарного состояния
            try:
                a = int(self.display.text())
                self.first_operand = None
                self.current_op = None
                record = self.calc.calculate(a, text, source="desktop")
                self._show_result(record)
                self.db.save_record(record)
                self._load_history()
            except Exception as e:
                self.info_label.setText(f"Ошибка: {e}")
                QMessageBox.warning(self, "Ошибка", str(e))
        elif text == "=":
            if self.first_operand is None or self.current_op is None:
                return
            try:
                b = int(self.display.text())
                record = self.calc.calculate(
                    self.first_operand, self.current_op, b, source="desktop"
                )
                self._show_result(record)
                self.db.save_record(record)
                self._load_history()
                self.first_operand = None
                self.current_op = None
            except Exception as e:
                self.info_label.setText(f"Ошибка: {e}")
                QMessageBox.warning(self, "Ошибка", str(e))
        elif text == "Info":
            try:
                n = int(self.display.text())
                info = self.calc.get_info(n)
                zero_txt = "да" if info["is_zero"] else "нет"
                self.church_label.setText(f"Church: {info['church_lambda']}")
                self.info_label.setText(
                    f"Число {n} → {info['church_lambda']}  ·  ноль: {zero_txt}"
                )
            except Exception as e:
                self.info_label.setText(f"Ошибка: {e}")

    def keyPressEvent(self, event):
        """Клавиатурный ввод."""
        key = event.key()
        text = event.text()
        mods = event.modifiers()

        from PyQt6.QtCore import Qt as _Qt

        mapping = {
            _Qt.Key.Key_Return: "=",
            _Qt.Key.Key_Enter: "=",
            _Qt.Key.Key_Equal: "=",
            _Qt.Key.Key_Plus: "+",
            _Qt.Key.Key_Minus: "-",
            _Qt.Key.Key_Asterisk: "*",
            _Qt.Key.Key_Slash: "/",
            _Qt.Key.Key_Backspace: "⌫",
            _Qt.Key.Key_Delete: "C",
            _Qt.Key.Key_Escape: "C",
            _Qt.Key.Key_Period: None,  # не поддерживаем дробные
        }

        if key in mapping and mapping[key] is not None:
            self.on_button(mapping[key])
            return
        if text and text in "0123456789":
            self.on_button(text)
            return
        if text == "^":
            self.on_button("^")
            return
        if text == "%":
            self.on_button("mod")
            return
        # succ / pred с клавиатуры: S / P
        if text.lower() == "s" and not (mods & _Qt.KeyboardModifier.ControlModifier):
            self.on_button("succ")
            return
        if text.lower() == "p" and not (mods & _Qt.KeyboardModifier.ControlModifier):
            self.on_button("pred")
            return
        if text.lower() == "i" and not (mods & _Qt.KeyboardModifier.ControlModifier):
            self.on_button("Info")
            return
        super().keyPressEvent(event)

    def _show_result(self, record: CalculationRecord):
        self.display.setText(str(record.result))
        self.expression_label.setText(f"{record.expression} =")
        self.church_label.setText(f"Church: {record.church_repr_result}")
        extra = ""
        if record.remainder is not None:
            extra = f"  ·  остаток: {record.remainder}"
        self.info_label.setText(
            f"Результат: {record.result}{extra}  ·  время: {record.duration_ms} мс  ·  "
            f"источник: {record.source}"
        )
        self.just_evaluated = True
        self.first_operand = None
        self.current_op = None

    def _export_csv(self):
        """Экспорт истории вычислений в CSV."""
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Экспорт истории",
            "church_history.csv",
            "CSV (*.csv)",
        )
        if not path:
            return
        try:
            records = self.db.get_history(limit=10000)
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow([
                    "expression", "operand1", "operator", "operand2",
                    "result", "remainder", "church_repr", "duration_ms",
                    "source", "timestamp",
                ])
                for r in records:
                    w.writerow([
                        r.expression,
                        r.operand1,
                        r.operator,
                        r.operand2 if r.operand2 is not None else "",
                        r.result,
                        r.remainder if getattr(r, "remainder", None) is not None else "",
                        r.church_repr_result,
                        r.duration_ms,
                        r.source,
                        r.timestamp.isoformat() if r.timestamp else "",
                    ])
            self.info_label.setText(f"История экспортирована: {path} ({len(records)} записей)")
        except Exception as e:
            QMessageBox.warning(self, "Экспорт", f"Не удалось сохранить CSV:\n{e}")

    def _update_church_preview(self):
        try:
            n = int(self.display.text())
            info = self.calc.get_info(n)
            self.church_label.setText(f"Church: {info['church_lambda']}")
        except Exception:
            try:
                n = int(self.display.text())
                if n == 0:
                    self.church_label.setText("Church: λf. λx. x")
                else:
                    self.church_label.setText(f"Church: λf. λx. f^{n}(x)")
            except Exception:
                self.church_label.setText("Church: λf. λx. x")

    def _load_history(self):
        records = self.db.get_history(limit=100)
        self.history_table.setRowCount(len(records))
        for i, r in enumerate(records):
            self.history_table.setItem(i, 0, QTableWidgetItem(r.expression))
            self.history_table.setItem(i, 1, QTableWidgetItem(str(r.result)))
            self.history_table.setItem(i, 2, QTableWidgetItem(r.church_repr_result[:40]))
            self.history_table.setItem(i, 3, QTableWidgetItem(str(r.duration_ms)))
            self.history_table.setItem(i, 4, QTableWidgetItem(r.source))
            ts = r.timestamp.strftime("%Y-%m-%d %H:%M") if r.timestamp else ""
            self.history_table.setItem(i, 5, QTableWidgetItem(ts))

    def _clear_history(self):
        reply = QMessageBox.question(
            self, "Очистка", "Очистить всю историю вычислений?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.clear_history()
            self._load_history()


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = CalculatorWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
