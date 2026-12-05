"""Optional touch-friendly sizing for the NextGen ERP desktop UI."""

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDoubleSpinBox, QLineEdit,
    QPushButton, QSpinBox, QTabBar, QTextEdit, QPlainTextEdit,
    QTimeEdit, QToolButton, QScrollBar,
)


def apply_touch_mode(root, enabled: bool) -> None:
    """Apply larger, forgiving hit targets without changing business logic."""
    if root is None:
        return
    widgets = [root]
    try:
        widgets.extend(root.findChildren(object))
    except Exception:
        pass
    for widget in widgets:
        try:
            if isinstance(widget, (QPushButton, QToolButton)):
                widget.setMinimumHeight(48 if enabled else 0)
                if enabled:
                    widget.setStyleSheet(widget.styleSheet() + "\\nQPushButton, QToolButton { padding: 11px 16px; }")
            elif isinstance(widget, (QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit)):
                widget.setMinimumHeight(46 if enabled else 0)
            elif isinstance(widget, (QTextEdit, QPlainTextEdit)):
                widget.setMinimumHeight(84 if enabled else 0)
            elif isinstance(widget, QCheckBox):
                widget.setMinimumHeight(42 if enabled else 0)
                if enabled:
                    widget.setStyleSheet(widget.styleSheet() + "\\nQCheckBox { spacing: 12px; padding: 5px 2px; }")
            elif isinstance(widget, QTabBar):
                widget.setMinimumHeight(48 if enabled else 0)
            elif isinstance(widget, QScrollBar):
                widget.setStyleSheet("QScrollBar:vertical { width: 18px; } QScrollBar:horizontal { height: 18px; }" if enabled else "")
        except RuntimeError:
            # A page can be rebuilt while Qt is disposing an old child widget.
            continue
