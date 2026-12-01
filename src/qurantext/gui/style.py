"""A thin style over Fusion that keeps outlines visible in the dark theme.

Fusion draws a checkbox's box, a radio's circle and a field's frame in a
shade it derives from the window colour: about 1.1:1 in the dark theme,
which no palette role moves. The sheet cannot help without naming those
widgets, which breaks Fusion's sub-controls. So a proxy draws after Fusion:
a 1 px outline in the palette's placeholder-text colour (the secondary
token) around each indicator that does not have keyboard focus, and a 1 px
frame in the control token around an enabled field that Fusion does not
frame in its highlight (the Mid colour, the lighter border, around a
disabled one). Fusion highlights an indicator and a combo only for keyboard
focus, and a line edit or spin box for any focus; the proxy stays off
exactly what Fusion highlights.

Fusion's keyboard highlight on an indicator is one faint stroke, so the
proxy also rings it: each indicator is given room around it, and a 2 px
ring in the highlight is drawn there while ``gui/focus.py`` marks the
widget as focused from the keyboard. Qt's own keyboard-focus flag is set
only when a key goes through the application, not when code moves the
focus along the tab order. The colours are read at draw time, so a theme
switch needs nothing here.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QProxyStyle, QStyle

from qurantext.gui import theme
from qurantext.gui.focus import KBDFOCUS

__all__ = ["QalunStyle"]

_INDICATORS = (
    QStyle.PrimitiveElement.PE_IndicatorCheckBox,
    QStyle.PrimitiveElement.PE_IndicatorRadioButton,
)
_COMBO = QStyle.ComplexControl.CC_ComboBox
_FIELDS = (_COMBO, QStyle.ComplexControl.CC_SpinBox)
_INDICATOR_SIZES = (
    QStyle.PixelMetric.PM_IndicatorWidth,
    QStyle.PixelMetric.PM_IndicatorHeight,
    QStyle.PixelMetric.PM_ExclusiveIndicatorWidth,
    QStyle.PixelMetric.PM_ExclusiveIndicatorHeight,
)
#: Fusion's corner radius on its boxes and frames.
_RADIUS = 2.0
#: The keyboard-focus ring around an indicator, and the gap between it and the box.
_RING = 2
_RING_ROOM = _RING + 1


class QalunStyle(QProxyStyle):
    """Fusion, with outlines the dark theme can show."""

    def pixelMetric(self, metric, option=None, widget=None) -> int:  # noqa: N802, ANN001 - Qt override
        size = super().pixelMetric(metric, option, widget)
        return size + 2 * _RING_ROOM if metric in _INDICATOR_SIZES else size

    def drawPrimitive(self, element, option, painter, widget=None) -> None:  # noqa: N802, ANN001 - Qt override
        if element in _INDICATORS:
            self._draw_indicator(element, option, painter, widget)
            return
        super().drawPrimitive(element, option, painter, widget)
        if element == QStyle.PrimitiveElement.PE_FrameLineEdit and not _focused(option):
            _frame(painter, option)

    def _draw_indicator(self, element, option, painter, widget) -> None:  # noqa: ANN001 - Qt types
        """Fusion's box in the middle of its room, outlined; ringed while it has keyboard focus."""
        room = QRect(option.rect)
        option.rect = room.adjusted(_RING_ROOM, _RING_ROOM, -_RING_ROOM, -_RING_ROOM)
        try:
            super().drawPrimitive(element, option, painter, widget)
            box = QRectF(option.rect)
        finally:
            option.rect = room
        checkbox = element == QStyle.PrimitiveElement.PE_IndicatorCheckBox
        if _focused(option) and widget is not None and widget.property(KBDFOCUS):
            colour = option.palette.color(QPalette.ColorRole.Highlight)
            half = _RING / 2
            ring = QRectF(room).adjusted(half, half, -half, -half)
            _outline(painter, ring, colour, _RING, _RADIUS + _RING_ROOM if checkbox else None)
        if not _keyboard_focused(option):
            colour = option.palette.color(QPalette.ColorRole.PlaceholderText)
            _outline(
                painter,
                box.adjusted(0.5, 0.5, -0.5, -0.5),
                colour,
                1,
                _RADIUS if checkbox else None,
            )

    def drawComplexControl(self, control, option, painter, widget=None) -> None:  # noqa: N802, ANN001 - Qt override
        super().drawComplexControl(control, option, painter, widget)
        if control not in _FIELDS:
            return
        focused = _keyboard_focused if control == _COMBO else _focused
        if not focused(option):
            _frame(painter, option)


def _focused(option) -> bool:  # noqa: ANN001 - a QStyleOption
    return bool(option.state & QStyle.StateFlag.State_HasFocus)


def _keyboard_focused(option) -> bool:  # noqa: ANN001 - a QStyleOption
    """Focus that came from the keyboard: when Fusion draws its highlight on a box or combo."""
    return _focused(option) and bool(option.state & QStyle.StateFlag.State_KeyboardFocusChange)


def _outline(
    painter: QPainter, rect: QRectF, colour: QColor, width: int, radius: float | None
) -> None:
    """A *width* px stroke along *rect*: a rounded box, or a circle when *radius* is None."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(colour, width))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    if radius is not None:
        painter.drawRoundedRect(rect, radius, radius)
    else:
        painter.drawEllipse(rect)
    painter.restore()


def _frame(painter: QPainter, option) -> None:  # noqa: ANN001 - a QStyleOption
    """A 1 px frame along the control's rounded edge: the control token, or the border when disabled."""
    if option.state & QStyle.StateFlag.State_Enabled:
        colour = QColor(theme.current_tokens().control)
    else:
        colour = option.palette.color(QPalette.ColorRole.Mid)
    rect = QRectF(option.rect).adjusted(0.5, 0.5, -0.5, -0.5)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(colour, 1))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(rect, _RADIUS, _RADIUS)
    painter.restore()
