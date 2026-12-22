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
"""Colours and sizes used by the Matplotlib plot backend.

Nothing here depends on Qt: a :class:`PlotStyle` is built from a background
and a foreground colour (the system palette in the GUI, black on white for
exports) and tells how to draw everything else so that it stays readable.
"""
__author__ = "PyMca developers"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"

import colorsys

from matplotlib import colors as mcolors

MINIMUM_CONTRAST = 3.0
"""WCAG contrast ratio asked for graphical objects such as curves and markers."""

TEXT_CONTRAST = 4.5
"""WCAG contrast ratio asked for text."""


def toRGB(color):
    """Return ``(r, g, b)`` in 0..1 for names, hex strings and tuples."""
    return mcolors.to_rgb(color)


def _linear(value):
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def luminance(color):
    red, green, blue = toRGB(color)
    return 0.2126 * _linear(red) + 0.7152 * _linear(green) + 0.0722 * _linear(blue)


def contrast(first, second):
    """WCAG contrast ratio between two colours (1 to 21)."""
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def blend(foreground, background, ratio):
    """Colour ``ratio`` (0..1) of the way from ``background`` to ``foreground``."""
    fg, bg = toRGB(foreground), toRGB(background)
    return mcolors.to_hex(tuple(f * ratio + b * (1.0 - ratio)
                                for f, b in zip(fg, bg)))


def _isBlack(rgb):
    return max(rgb) < 0.02


def isDisplayable(color):
    """False for colour arrays (scatter plots) and anything unreadable."""
    if isinstance(color, str):
        return True
    try:
        return len(color) in (3, 4) and not hasattr(color[0], "__len__")
    except TypeError:
        return False


class PlotStyle(object):
    """How to draw a plot on a given background."""

    def __init__(self, background="#ffffff", foreground="#000000"):
        self.background = mcolors.to_hex(background)
        self.ink = mcolors.to_hex(foreground)
        self.dark = luminance(self.background) < luminance(self.ink)
        self.muted = blend(self.ink, self.background, 0.6)
        self.grid = blend(self.ink, self.background, 0.14)
        self.minorGrid = blend(self.ink, self.background, 0.08)
        self.labelBackground = self.background

    def __eq__(self, other):
        return isinstance(other, PlotStyle) and \
            (self.background, self.ink) == (other.background, other.ink)

    def __ne__(self, other):
        return not self == other

    def __hash__(self):
        return hash((self.background, self.ink))

    def readable(self, color, minimum=MINIMUM_CONTRAST):
        """Return ``color`` or, if it would be hard to see, a variant of it.

        Black is the colour of "ink" and follows the foreground. Other
        colours keep their hue and saturation, and only their lightness is
        moved away from the background until the contrast is enough.
        """
        if not isDisplayable(color):
            return color
        try:
            red, green, blue = toRGB(color)
        except ValueError:
            return color
        if _isBlack((red, green, blue)):
            return self.ink
        if contrast((red, green, blue), self.background) >= minimum:
            return color
        hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
        step = 0.02 if self.dark else -0.02
        for _ in range(60):
            lightness = min(1.0, max(0.0, lightness + step))
            candidate = colorsys.hls_to_rgb(hue, lightness, saturation)
            if contrast(candidate, self.background) >= minimum:
                return mcolors.to_hex(candidate)
        return self.ink


LIGHT = PlotStyle("#ffffff", "#000000")
"""Used for printing and exporting, whatever the application theme is."""

DARK = PlotStyle("#1e1f22", "#e8e8e8")
"""Used when a dark plot is asked for explicitly."""

THEMES = ("auto", "light", "dark")


def fontSizes(points):
    """``(ticks, labels)`` point sizes for a base font of ``points``."""
    ticks = min(12.0, max(9.5, float(points)))
    return ticks, ticks + 1.0


def legendShape(names, width, maxRows, characterWidth, itemExtra):
    """How many legend columns to use, and how many of the names fit.

    The columns are filled one after the other and each is as wide as its
    longest name. As few rows as the ``width`` in pixels allows are used, to
    leave the height to the plot. When there is not enough room for all the
    names in ``maxRows`` rows, as many as fit are shown.

    :return: ``(columns, number of names shown)``
    """
    count = len(names)

    def used(columns, rows):
        total = 0.0
        for index in range(columns):
            column = names[index * rows:(index + 1) * rows]
            if column:
                total += max(len(name) for name in column) * characterWidth + itemExtra
        return total

    for rows in range(1, maxRows + 1):
        columns = -(-count // rows)
        if used(columns, rows) <= width:
            return columns, count
    columns = 1
    for candidate in range(1, count + 1):
        if used(candidate, maxRows) <= width:
            columns = candidate
    return columns, min(count, columns * maxRows)


def fontHeight(points, dpi):
    """Height in pixels of the text of a plot for a base font of ``points``.

    The size the text is drawn with is not always the one of the base font.
    """
    return fontSizes(points)[0] * dpi / 72.0


def margins(points, dpi, titled=False, rightAxis=False, legendRows=0):
    """Space around the axes, in units of the font height.

    :return: ``(left, bottom, right, top)`` in pixels
    """
    em = fontHeight(points, dpi)
    left = 4.6 * em
    bottom = 3.6 * em
    right = (5.4 if rightAxis else 1.2) * em
    top = (2.6 if titled else 1.7) * em + 1.5 * em * legendRows
    return left, bottom, right, top
