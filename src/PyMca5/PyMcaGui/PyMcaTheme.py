#/*##########################################################################
# Copyright (C) 2026 European Synchrotron Radiation Facility
#
# This file is part of the PyMca X-ray Fluorescence Toolkit developed at
# the ESRF.
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#
#############################################################################*/
"""Shared look-and-feel helpers.

Colours are derived from the active ``QPalette`` instead of being hard coded,
so the widgets using them follow light and dark system themes. Style sheets
are scoped to object names owned by PyMca widgets: nothing here restyles
third party widgets such as the plot toolbars.
"""
__author__ = "PyMca developers"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"

import os
import sys

from PyMca5.PyMcaGui import PyMcaQt as qt


def blend(foreground, background, ratio):
    """Return the colour ``ratio`` (0..1) of the way from background to foreground."""
    r = foreground.redF() * ratio + background.redF() * (1.0 - ratio)
    g = foreground.greenF() * ratio + background.greenF() * (1.0 - ratio)
    b = foreground.blueF() * ratio + background.blueF() * (1.0 - ratio)
    return qt.QColor.fromRgbF(r, g, b)


def _luminance(color):
    def linear(value):
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
    return (0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF()) +
            0.0722 * linear(color.blueF()))


def contrastRatio(first, second):
    """WCAG contrast ratio between two colours (1 to 21)."""
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def readableBackground(background, text, minimum=4.5):
    """Move ``background`` away from ``text`` until their contrast is enough."""
    candidate = qt.QColor(background)
    lighter = _luminance(text) < _luminance(background)
    for _ in range(30):
        if contrastRatio(candidate, text) >= minimum:
            break
        candidate = candidate.lighter(108) if lighter else candidate.darker(108)
    return candidate


def mutedTextColor(palette):
    """Secondary text colour: readable (>= 4.5:1) on the base colour."""
    return blend(palette.color(qt.QPalette.WindowText),
                 palette.color(qt.QPalette.Base), 0.68)


def borderColor(palette):
    return blend(palette.color(qt.QPalette.WindowText),
                 palette.color(qt.QPalette.Window), 0.22)


def primaryButtonStyleSheet(palette, selector="QPushButton#pymcaPrimary"):
    accentText = palette.color(qt.QPalette.HighlightedText)
    accent = readableBackground(palette.color(qt.QPalette.Highlight), accentText)
    hover = accent.lighter(112) if accent.lightnessF() < 0.5 else accent.darker(108)
    pressed = accent.darker(122)
    focus = palette.color(qt.QPalette.WindowText)
    return (
        "%(s)s { background-color: %(a)s; color: %(t)s; border: 1px solid %(a)s;"
        " border-radius: 4px; padding: 8px 22px; font-weight: 600; }"
        "%(s)s:hover { background-color: %(h)s; border-color: %(h)s; }"
        "%(s)s:pressed { background-color: %(p)s; border-color: %(p)s; }"
        "%(s)s:focus { border: 2px solid %(f)s; }"
    ) % {"s": selector, "a": accent.name(), "t": accentText.name(),
         "h": hover.name(), "p": pressed.name(), "f": focus.name()}


def secondaryButtonStyleSheet(palette, selector="QPushButton#pymcaSecondary"):
    border = borderColor(palette)
    return (
        "%(s)s { background-color: palette(button); color: palette(button-text);"
        " border: 1px solid %(b)s; border-radius: 4px; padding: 5px 12px; }"
        "%(s)s:hover { border-color: palette(highlight); }"
        "%(s)s:pressed { background-color: palette(midlight); }"
        "%(s)s:focus { border: 2px solid palette(highlight); padding: 4px 11px; }"
    ) % {"s": selector, "b": border.name()}


def panelHeaderStyleSheet(palette):
    border = borderColor(palette)
    return (
        "QWidget#pymcaPanelHeader { background-color: palette(window);"
        " border-bottom: 1px solid %s; }"
        "QLabel#pymcaPanelTitle { font-weight: 600; }"
        "QToolButton#pymcaPanelButton { border: 1px solid transparent;"
        " border-radius: 3px; padding: 2px; }"
        "QToolButton#pymcaPanelButton:hover { border-color: %s;"
        " background-color: palette(button); }"
        "QToolButton#pymcaPanelButton:focus { border-color: palette(highlight); }"
    ) % (border.name(), border.name())


def useReadableStyle(app):
    """Use the Fusion style where Qt fell back to its legacy "Windows" style.

    This happens on Linux desktops without a platform theme plugin. An
    explicit user choice (``QT_STYLE_OVERRIDE``) is always respected.
    """
    if sys.platform in ("win32", "darwin"):
        return
    if os.environ.get("QT_STYLE_OVERRIDE"):
        return
    try:
        if app.style().objectName().lower() == "windows":
            app.setStyle("Fusion")
    except Exception:
        pass
