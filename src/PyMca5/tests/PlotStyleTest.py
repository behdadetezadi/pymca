#/*##########################################################################
#
# The PyMca X-Ray Fluorescence Toolkit
#
# Copyright (c) 2026 European Synchrotron Radiation Facility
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
"""Readability of the plots: colours, themes, labels, legend and margins."""
__author__ = "PyMca developers"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"
import io
import os
import sys
import unittest

import matplotlib
import numpy

import PyMca5.PyMcaGui.PyMcaQt as qt
from PyMca5.PyMcaGui.misc.testutils import TestCaseQt
from PyMca5.PyMcaGraph import Colors
from PyMca5.PyMcaGraph.backends import _plotstyle

DARK_BASE = "#252526"


class TestPlotStyle(unittest.TestCase):
    """The style logic needs neither Qt nor a display."""

    def testReadableColoursKeepTheirContrast(self):
        dark = _plotstyle.PlotStyle(DARK_BASE, "#e6e6e6")
        for style in (_plotstyle.LIGHT, dark):
            for name, value in Colors.COLORDICT.items():
                shown = style.readable(value)
                self.assertGreaterEqual(
                    _plotstyle.contrast(shown, style.background), 3.0 - 0.05,
                    "%s on %s -> %s" % (name, style.background, shown))

    def testBlackIsInkAndHuesAreKept(self):
        dark = _plotstyle.PlotStyle(DARK_BASE, "#e6e6e6")
        self.assertEqual(dark.readable("#000000"), dark.ink)
        self.assertEqual(dark.readable("k"), dark.ink)
        self.assertEqual(_plotstyle.LIGHT.readable("black"), "#000000")
        # a colour that is already readable is not touched
        self.assertEqual(_plotstyle.LIGHT.readable("#0072b2"), "#0072b2")
        # lime is darkened but stays green
        lime = _plotstyle.toRGB(_plotstyle.LIGHT.readable("#00ff00"))
        self.assertGreater(lime[1], lime[0])
        self.assertGreater(lime[1], lime[2])

    def testColourArraysAndUnknownNamesPassThrough(self):
        colors = numpy.zeros((5, 4))
        self.assertIs(_plotstyle.LIGHT.readable(colors), colors)
        self.assertEqual(_plotstyle.LIGHT.readable("not a colour"), "not a colour")

    def testCurvePalette(self):
        colors = Colors.CURVE_COLORS
        self.assertEqual(len(colors), len(set(colors)))
        self.assertEqual(colors[0], "#000000")  # the active curve colour
        for color in colors:
            self.assertGreaterEqual(_plotstyle.contrast(color, "#ffffff"), 3.0)

    def testMarginsFollowTheFont(self):
        small = _plotstyle.margins(10, 100)
        large = _plotstyle.margins(14, 100)
        self.assertTrue(all(b > a for a, b in zip(small, large)))
        withLegend = _plotstyle.margins(10, 100, legendRows=2)
        self.assertGreater(withLegend[3], small[3])
        self.assertGreater(_plotstyle.margins(10, 100, rightAxis=True)[2], small[2])

    def testLegendShape(self):
        shape = _plotstyle.legendShape
        characters, extra = 8.0, 60.0
        # everything fits on one row
        self.assertEqual(shape(["c%d" % i for i in range(7)], 800, 1, characters, extra),
                         (7, 7))
        # also when more rows are allowed: the height is for the plot
        self.assertEqual(shape(["c%d" % i for i in range(7)], 800, 3, characters, extra),
                         (7, 7))
        self.assertEqual(shape(["c%d" % i for i in range(7)], 400, 3, characters, extra),
                         (4, 7))
        # a long name only makes its own column wide
        names = ["a long long long curve name"] + ["c%d" % i for i in range(5)]
        columns, shown = shape(names, 800, 1, characters, extra)
        self.assertEqual((columns, shown), (6, 6))
        # too many names for the room: as many as fit, never more than the rows allow
        names = ["a rather long curve name %d" % i for i in range(14)]
        columns, shown = shape(names, 500, 3, characters, extra)
        self.assertLess(shown, len(names))
        self.assertLessEqual(shown, columns * 3)
        self.assertGreaterEqual(columns, 1)
        # side by side when they fit, one above the other when they do not
        self.assertEqual(shape(["one", "two"], 600, 3, characters, extra), (2, 2))
        self.assertEqual(shape(["one", "two"], 100, 3, characters, extra), (1, 2))

    def testStylesCompareByColours(self):
        self.assertEqual(_plotstyle.PlotStyle("#ffffff", "#000000"), _plotstyle.LIGHT)
        self.assertNotEqual(_plotstyle.DARK, _plotstyle.LIGHT)
        self.assertTrue(_plotstyle.DARK.dark)
        self.assertFalse(_plotstyle.LIGHT.dark)


def darkPalette():
    palette = qt.QPalette()
    palette.setColor(qt.QPalette.Base, qt.QColor(DARK_BASE))
    palette.setColor(qt.QPalette.Window, qt.QColor(45, 45, 48))
    palette.setColor(qt.QPalette.WindowText, qt.QColor(230, 230, 230))
    palette.setColor(qt.QPalette.Text, qt.QColor(230, 230, 230))
    return palette


class _BackendCase(TestCaseQt):
    allowedLeakingWidgets = 1000

    def setUp(self):
        super().setUp()
        from PyMca5.PyMcaGraph.backends import MatplotlibBackend
        self.module = MatplotlibBackend
        # sizes are checked: do not depend on the matplotlibrc of the machine
        context = matplotlib.rc_context({"figure.dpi": 100.})
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        self.module.setPlotTheme("auto")
        self.originalPalette = qt.QApplication.palette()
        self.backends = []

    def tearDown(self):
        qt.QApplication.setPalette(self.originalPalette)
        self.module.setPlotTheme("auto")
        for backend in self.backends:
            backend.graph.close()
        super().tearDown()

    def newBackend(self, width=900, height=600):
        backend = self.module.MatplotlibBackend()
        self.backends.append(backend)
        backend.graph.resize(width, height)
        backend.graph.show()
        self.qapp.processEvents()
        return backend

    def addCurves(self, backend, count=1, replot=True):
        x = numpy.arange(100.)
        for i in range(count):
            backend.addCurve(x, x * (i + 1.), legend="curve %d" % i, info={},
                             color=Colors.CURVE_COLORS[i % len(Colors.CURVE_COLORS)],
                             replot=False)
        backend.enableActiveCurveHandling(True)
        backend.setActiveCurve("curve 0", replot=False)
        if replot:
            backend.replot()
        self.qapp.processEvents()

    @staticmethod
    def insideColor(backend, image):
        """Colour of an image pixel at the centre of the axes."""
        graph = backend.graph
        box = backend.ax.get_window_extent()
        ratio = image.devicePixelRatio() if hasattr(image, "devicePixelRatio") else 1
        x = int(0.5 * (box.x0 + box.x1) / ratio)
        y = int((graph.fig.bbox.height - 0.2 * box.y1 - 0.8 * box.y0) / ratio)
        return qt.QColor(image.pixel(x, y)).name()


class TestPlotTheme(_BackendCase):
    def testFollowsTheApplicationColours(self):
        light = self.newBackend()
        self.assertFalse(light.graph.style.dark)
        qt.QApplication.setPalette(darkPalette())
        dark = self.newBackend()
        self.assertTrue(dark.graph.style.dark)
        self.assertEqual(dark.graph.style.background, DARK_BASE)

    def testThemeChoiceOverridesThePalette(self):
        qt.QApplication.setPalette(darkPalette())
        backend = self.newBackend()
        self.assertTrue(backend.graph.style.dark)
        self.module.setPlotTheme("light")
        self.assertFalse(backend.graph.style.dark)
        self.assertEqual(self.module.getPlotTheme(), "light")
        self.module.setPlotTheme("auto")
        self.assertTrue(backend.graph.style.dark)
        with self.assertRaises(ValueError):
            self.module.setPlotTheme("sepia")

    def testPaletteChangeWhileRunning(self):
        backend = self.newBackend()
        self.assertFalse(backend.graph.style.dark)
        qt.QApplication.setPalette(darkPalette())
        self.qapp.processEvents()
        self.assertTrue(backend.graph.style.dark)
        qt.QApplication.setPalette(self.originalPalette)
        self.qapp.processEvents()
        self.assertFalse(backend.graph.style.dark)

    def testDarkPlotIsDarkInsideAndCurvesAreVisible(self):
        qt.QApplication.setPalette(darkPalette())
        backend = self.newBackend()
        self.addCurves(backend, 3)
        graph = backend.graph
        graph.draw()
        pixels = numpy.asarray(graph.buffer_rgba())
        centre = tuple(int(v) for v in pixels[pixels.shape[0] // 2, 20][:3])
        self.assertEqual(centre, (0x25, 0x25, 0x26))
        active = backend.ax.lines[0]
        self.assertEqual(active.get_color(), graph.style.ink)  # light ink
        for line in backend.ax.lines:
            self.assertGreaterEqual(
                _plotstyle.contrast(line.get_color(), graph.style.background), 2.95)

    def testSnapshotIsWhiteWithAnyLightPalette(self):
        backend = self.newBackend()
        self.addCurves(backend, 1)
        cream = _plotstyle.PlotStyle("#fff8dc", "#000000")
        backend.graph.setStyle(cream)
        image = backend.graph.grab().toImage()
        self.assertEqual(qt.QColor(image.pixel(3, 3)).name(), "#ffffff")
        self.assertEqual(backend.graph.style, cream)

    def testSnapshotsAndExportsAreLightWhateverTheTheme(self):
        qt.QApplication.setPalette(darkPalette())
        backend = self.newBackend()
        self.addCurves(backend, 2)
        backend.insertXMarker(10., "m", text="marker", color="yellow")
        self.assertTrue(backend.graph.style.dark)
        picture = backend.graph.grab().toImage()  # print, copy, save widget
        self.assertEqual(self.insideColor(backend, picture), "#ffffff")
        self.assertTrue(backend.graph.style.dark)  # and back to dark
        buffer = io.BytesIO()
        backend.saveGraph(buffer, fileFormat="png")
        exported = qt.QImage.fromData(buffer.getvalue())
        self.assertFalse(exported.isNull())
        self.assertEqual(qt.QColor(exported.pixel(3, 3)).name(), "#ffffff")
        self.assertTrue(backend.graph.style.dark)
        svg = io.BytesIO()
        backend.saveGraph(svg, fileFormat="svg")
        self.assertIn(b"</svg>", svg.getvalue())
        self.assertTrue(backend.graph.style.dark)

    def testClearingKeepsTheLook(self):
        qt.QApplication.setPalette(darkPalette())
        backend = self.newBackend()
        backend.clear()
        style = backend.graph.style
        self.assertEqual(backend.ax.xaxis.label.get_color(), style.ink)
        self.assertEqual(backend.ax.spines["left"].get_edgecolor(),
                         matplotlib_rgba(style.muted))
        self.assertFalse(backend.ax2.patch.get_visible())
        self.assertTrue(backend.ax.xaxis.get_major_formatter().get_useMathText())

    def testScientificNotationSurvivesScaleChanges(self):
        backend = self.newBackend()
        backend.setYAxisLogarithmic(True)
        backend.setYAxisLogarithmic(False)
        self.assertTrue(backend.ax.yaxis.get_major_formatter().get_useMathText())
        backend.setXAxisLogarithmic(True)
        backend.setXAxisLogarithmic(False)
        self.assertTrue(backend.ax.xaxis.get_major_formatter().get_useMathText())


def matplotlib_rgba(color):
    from matplotlib.colors import to_rgba
    return to_rgba(color)


class TestPlotLayout(_BackendCase):
    def testThePlotUsesMostOfTheWidget(self):
        backend = self.newBackend(1200, 800)
        box = backend.ax.get_position()
        self.assertGreater(box.width, 0.85)   # it used to be 0.75
        self.assertGreater(box.height, 0.80)
        # the labels still fit in the margins
        backend.setGraphXLabel("Channel")
        backend.setGraphYLabel("Counts")
        backend.graph.draw()
        renderer = backend.graph.get_renderer()
        figure = backend.graph.fig.bbox
        for label in (backend.ax.xaxis.label, backend.ax.yaxis.label):
            extent = label.get_window_extent(renderer)
            self.assertGreaterEqual(extent.x0, figure.x0 - 1)
            self.assertGreaterEqual(extent.y0, figure.y0 - 1)

    def testWideTickLabelsAreNeverCut(self):
        backend = self.newBackend(700, 450)
        x = numpy.arange(100.)
        backend.addCurve(x, x * 2000.0 + 12345.0, legend="big numbers", info={})
        backend.setGraphXLabel("Channel")
        backend.setGraphYLabel("Counts")
        backend.setGraphYLimits(0., 987654.)
        backend.graph.draw()
        renderer = backend.graph.get_renderer()
        figure = backend.graph.fig.bbox
        for axis in (backend.ax.yaxis, backend.ax.xaxis):
            box = axis.get_tightbbox(renderer)
            self.assertGreaterEqual(box.x0, figure.x0)
            self.assertGreaterEqual(box.y0, figure.y0)
            self.assertLessEqual(box.x1, figure.x1)
        # the plot is not made smaller than needed for short labels
        narrow = self.newBackend(700, 450)
        narrow.addCurve(x, x / 100.0, legend="small", info={})
        narrow.graph.draw()
        self.assertGreater(narrow.ax.get_position().width,
                           backend.ax.get_position().width)

    def testTextSizeDoesNotDependOnMatplotlibrc(self):
        """That resolution is for the saved files"""
        with matplotlib.rc_context({"figure.dpi": 250.}):
            backend = self.newBackend(600, 400)
            backend.addCurve(numpy.arange(5.), numpy.arange(5.), legend="a", info={})
            ratio = backend.graph.devicePixelRatioF()
            self.assertAlmostEqual(backend.graph.fig.dpi, 100. * ratio)
            sizes = []
            for dpi in (None, 125):
                buffer = io.BytesIO()
                backend.saveGraph(buffer, fileFormat="png", dpi=dpi)
                sizes.append(qt.QImage.fromData(buffer.getvalue()).width())
        self.assertAlmostEqual(sizes[0] / sizes[1], 2.0, 1)

    def testMarginsFollowTheTextThatIsDrawn(self):
        """Text has a minimum size: a small application font needs room too"""
        for points in (6.0, 8.0, 9.0, 12.0, 20.0):
            size = _plotstyle.fontSizes(points)[0]
            self.assertAlmostEqual(_plotstyle.fontHeight(points, 72.0), size)
            self.assertEqual(_plotstyle.margins(points, 100),
                             _plotstyle.margins(size, 100))

    def testMarginsGrowForTitleAndRightAxis(self):
        backend = self.newBackend()
        height = backend.ax.get_position().height
        width = backend.ax.get_position().width
        backend.setGraphTitle("A title")
        self.assertLess(backend.ax.get_position().height, height)
        backend.setGraphTitle("  ")
        self.assertAlmostEqual(backend.ax.get_position().height, height)
        backend.enableAxis("right", True)
        self.assertLess(backend.ax.get_position().width, width)
        self.assertEqual(tuple(backend.ax2.get_position().bounds),
                         tuple(backend.ax.get_position().bounds))

    def testLayoutFollowsResizing(self):
        backend = self.newBackend(600, 400)
        small = backend.ax.get_position().width
        backend.graph.resize(1400, 500)
        self.qapp.processEvents()
        self.assertGreater(backend.ax.get_position().width, small)


class TestMarkerLabels(_BackendCase):
    def labelPositions(self, backend):
        backend.graph.draw()
        return {text.get_text().strip(): text for text in backend.ax.texts
                if getattr(text, "_xmarker", False)}

    def testLabelsStayAtTheTopWhateverTheZoom(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.insertXMarker(50., "m", text="peak", color="blue")
        top = self.labelPositions(backend)["peak"].get_position()[1]
        self.assertGreater(top, 0.9)
        backend.setGraphYLimits(0., 1.0e9)
        backend.setYAxisLogarithmic(True)
        backend.setGraphYLimits(1., 1.0e9)
        self.assertEqual(self.labelPositions(backend)["peak"].get_position()[1], top)

    def testCloseLabelsAreStackedNotOverlapping(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.setGraphXLimits(0., 100.)
        for position, name in ((40., "ROI min"), (41., "ROI max"), (42., "Peak 3")):
            backend.insertXMarker(position, name, text=name, color="blue")
        labels = self.labelPositions(backend)
        heights = sorted(labels[name].get_position()[1]
                         for name in ("ROI min", "ROI max", "Peak 3"))
        self.assertEqual(len(set(heights)), 3, heights)
        renderer = backend.graph.get_renderer()
        extents = [text.get_window_extent(renderer) for text in labels.values()]
        for i, first in enumerate(extents):
            for second in extents[i + 1:]:
                self.assertFalse(first.overlaps(second))

    def testFarApartLabelsShareTheTopRow(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.setGraphXLimits(0., 100.)
        backend.insertXMarker(10., "a", text="a", color="blue")
        backend.insertXMarker(80., "b", text="b", color="blue")
        labels = self.labelPositions(backend)
        self.assertEqual(labels["a"].get_position()[1], labels["b"].get_position()[1])

    def testLabelNearTheRightEdgeStaysInside(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.setGraphXLimits(0., 100.)
        backend.insertXMarker(99.5, "edge", text="a long label at the edge", color="blue")
        label = self.labelPositions(backend)["a long label at the edge"]
        self.assertEqual(label.get_ha(), "right")
        extent = label.get_window_extent(backend.graph.get_renderer())
        self.assertLessEqual(extent.x1, backend.ax.get_window_extent().x1 + 1)

    def testLabelsOutsideTheVisibleRangeAreHidden(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.setGraphXLimits(0., 100.)
        backend.insertXMarker(150., "far", text="far away", color="blue")
        self.assertFalse(self.labelPositions(backend)["far away"].get_visible())
        backend.setGraphXLimits(0., 200.)
        self.assertTrue(self.labelPositions(backend)["far away"].get_visible())

    def testLabelsAreReadableOverCurves(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.insertXMarker(50., "m", text="peak", color="pink")
        text = self.labelPositions(backend)["peak"]
        self.assertIsNotNone(text.get_bbox_patch())
        self.assertGreaterEqual(
            _plotstyle.contrast(text.get_color(), backend.graph.style.background), 2.95)

    def testDraggingAMarkerMovesItsLabelAlong(self):
        backend = self.newBackend()
        self.addCurves(backend)
        backend.setGraphXLimits(0., 100.)
        marker = backend.insertXMarker(20., "m", text="peak", color="blue",
                                       draggable=True)
        marker._infoText.set_position((60., marker._infoText.get_position()[1]))
        label = self.labelPositions(backend)["peak"]
        self.assertEqual(label.get_position()[0], 60.)
        self.assertGreater(label.get_position()[1], 0.9)

    def testMarkersWithoutTextDrawNoLabelBox(self):
        backend = self.newBackend()
        self.addCurves(backend)
        marker = backend.insertXMarker(20., "middle", text="", color="yellow")
        backend.graph.draw()
        self.assertEqual(marker._infoText.get_text(), "")

    def testMarkerTextIsReadableAndLinesAreVisible(self):
        for dark in (False, True):
            if dark:
                qt.QApplication.setPalette(darkPalette())
            backend = self.newBackend()
            for name in ("pink", "yellow", "blue", "cyan", "red", "k"):
                marker = backend.insertXMarker(10., name, text=name, color=name)
                background = backend.graph.style.background
                self.assertGreaterEqual(
                    _plotstyle.contrast(marker.get_color(), background), 2.95)
                self.assertGreaterEqual(
                    _plotstyle.contrast(marker._infoText.get_color(), background),
                    4.45, "%s text (dark=%s)" % (name, dark))

    def testMarkerColoursFollowTheTheme(self):
        backend = self.newBackend()
        marker = backend.insertXMarker(20., "m", text="x", color="yellow")
        shown = marker.get_color()
        self.assertNotEqual(shown, "yellow")
        qt.QApplication.setPalette(darkPalette())
        self.qapp.processEvents()
        self.assertTrue(backend.graph.style.dark)
        self.assertNotEqual(marker.get_color(), shown)
        self.assertGreaterEqual(
            _plotstyle.contrast(marker.get_color(), backend.graph.style.background),
            2.95)


class TestCurvesAndLegend(_BackendCase):
    def testActiveCurveIsThickerAndOnTop(self):
        backend = self.newBackend()
        self.addCurves(backend, 3)
        lines = {line.get_label(): line for line in backend.ax.lines}
        base = self.module.DEFAULT_LINEWIDTH
        self.assertAlmostEqual(lines["curve 1"].get_linewidth(), base)
        self.assertAlmostEqual(lines["curve 0"].get_linewidth(),
                               base + self.module.ACTIVE_LINEWIDTH_INCREMENT)
        self.assertGreater(lines["curve 0"].get_zorder(), lines["curve 1"].get_zorder())
        backend.setActiveCurve("curve 1")
        self.assertAlmostEqual(lines["curve 0"].get_linewidth(), base)
        self.assertAlmostEqual(lines["curve 1"].get_linewidth(),
                               base + self.module.ACTIVE_LINEWIDTH_INCREMENT)
        # the colour that was given to the curve comes back
        self.assertEqual(lines["curve 0"].get_color(), Colors.CURVE_COLORS[0]
                         if not backend.graph.style.dark else backend.graph.style.ink)

    def testExplicitLineWidthIsKept(self):
        backend = self.newBackend()
        backend.addCurve(numpy.arange(5.), numpy.arange(5.), legend="thin",
                         info={}, linewidth=0.5)
        self.assertEqual(backend.ax.lines[0].get_linewidth(), 0.5)

    def testLegendOnlyForSeveralCurves(self):
        backend = self.newBackend()
        backend.setInPlotLegend(True)
        self.addCurves(backend, 1)
        self.assertIsNone(backend.ax.get_legend())
        self.assertEqual(backend.graph.legendRows, 0)
        self.addCurves(backend, 2)
        legend = backend.ax.get_legend()
        self.assertIsNotNone(legend)
        self.assertEqual([t.get_text() for t in legend.get_texts()],
                         ["curve 0", "curve 1"])
        self.assertGreaterEqual(backend.graph.legendRows, 1)

    def testLegendIsOffUnlessAsked(self):
        backend = self.newBackend()
        self.addCurves(backend, 3)
        self.assertIsNone(backend.ax.get_legend())

    def testUpdatedActiveCurveKeepsItsLookInAnyTheme(self):
        """Refreshing the data replaces the active curve by a new line"""
        backend = self.newBackend()
        backend.graph.setStyle(_plotstyle.LIGHT)
        self.addCurves(backend, 2)
        x = numpy.arange(20.)
        backend.addCurve(x, x + 5., legend="curve 0", info={}, color="#ff0000")
        def active():
            return [line for line in backend.ax.lines
                    if line.get_label() == "curve 0"][0]
        self.assertGreater(active().get_zorder(), 1)
        for style in (_plotstyle.LIGHT, _plotstyle.DARK, _plotstyle.LIGHT):
            backend.graph.setStyle(style)
            self.assertEqual(active().get_color(), style.ink)
        # and it goes back to its own colour when another one is selected
        backend.setActiveCurve("curve 1")
        self.assertEqual(active().get_color(), "#ff0000")

    def testColourArrays(self):
        backend = self.newBackend()
        x = numpy.arange(20.)
        colors = numpy.random.RandomState(0).rand(20, 4)
        for _ in range(2):
            backend.addCurve(x, x, legend="scatter", info={}, color=colors,
                             symbol="o", linestyle=" ")
        self.assertEqual(len(backend.ax.collections), 1)

    def testGridCanBeTurnedOff(self):
        backend = self.newBackend()
        x = numpy.arange(1., 200.)
        backend.addCurve(x, x, legend="a", info={})
        backend.setYAxisLogarithmic(True)
        def shown():
            axis = backend.ax.yaxis
            return tuple(any(tick.gridline.get_visible() for tick in ticks)
                         for ticks in (axis.get_major_ticks(), axis.get_minor_ticks()))
        for level, expected in ((2, (True, True)), (1, (True, False)),
                                (2, (True, True)), (0, (False, False))):
            backend.showGrid(level)
            backend.graph.draw()
            self.assertEqual(shown(), expected, "grid level %d" % level)
        # emptying the plot is not a reason to lose the grid
        backend.showGrid(1)
        backend.clear()
        backend.graph.draw()
        self.assertEqual(shown(), (True, False))

    def testLegendNeverCoversTheData(self):
        backend = self.newBackend()
        backend.setInPlotLegend(True)
        self.addCurves(backend, 4)
        backend.graph.draw()
        legend = backend.ax.get_legend().get_window_extent(backend.graph.get_renderer())
        axes = backend.ax.get_window_extent()
        self.assertGreaterEqual(legend.y0, axes.y1 - 1)

    def testLegendGoesAboveTheTitle(self):
        backend = self.newBackend()
        backend.setInPlotLegend(True)
        self.addCurves(backend, 3)
        backend.setGraphTitle("The active curve")
        backend.graph.draw()
        renderer = backend.graph.get_renderer()
        legend = backend.ax.get_legend().get_window_extent(renderer)
        title = backend.ax.title.get_window_extent(renderer)
        self.assertGreaterEqual(legend.y0, title.y1 - 1)
        self.assertLessEqual(legend.y1, backend.graph.fig.bbox.y1 + 1)
        backend.setGraphTitle("  ")
        backend.graph.draw()
        legend = backend.ax.get_legend().get_window_extent(renderer)
        self.assertGreaterEqual(legend.y0, backend.ax.get_window_extent().y1 - 1)

    def testLegendNeverTakesMoreThanAFifthOfTheHeight(self):
        backend = self.newBackend(500, 260)
        backend.setInPlotLegend(True)
        self.addCurves(backend, 14)
        backend.graph.draw()
        em = _plotstyle.fontHeight(backend.graph._fontPoints,
                                   backend.graph.fig.dpi)
        self.assertLessEqual(backend.graph.legendRows * 1.5 * em,
                             0.2 * backend.graph.fig.bbox.height + 1)
        self.assertGreaterEqual(backend.graph.legendRows, 1)

    def testLegendFitsShortNamesOnOneRow(self):
        backend = self.newBackend(900, 240)
        backend.setInPlotLegend(True)
        x = numpy.arange(20.)
        for i in range(7):
            backend.addCurve(x, x * (i + 1.), legend="c%d" % i, info={},
                             replot=False)
        backend.replot()
        legend = backend.ax.get_legend()
        self.assertEqual(len(legend.get_texts()), 7)
        self.assertEqual(backend.graph.legendRows, 1)
        self.assertFalse(any(t.get_text().startswith("+")
                             for t in legend.get_texts()))

    def testLegendWithoutRoomForNamesIsNotShown(self):
        """A lonely "+3 more" would not help"""
        backend = self.newBackend(320, 260)
        backend.setInPlotLegend(True)
        x = numpy.arange(20.)
        for i in range(4):
            backend.addCurve(x, x * i, legend="a long name of a curve %d " % i * 3,
                             info={}, replot=False)
        backend.replot()
        legend = backend.ax.get_legend()
        if legend is not None:
            self.assertGreater(len(legend.get_texts()), 1)
        backend = self.newBackend(320, int(9 * _plotstyle.fontHeight(
            qt.QApplication.font().pointSizeF(), 100.)))
        backend.setInPlotLegend(True)
        for i in range(4):
            backend.addCurve(x, x * i, legend="a long name of a curve %d " % i * 3,
                             info={}, replot=False)
        backend.replot()
        self.assertIsNone(backend.ax.get_legend())
        self.assertEqual(backend.graph.legendRows, 0)

    def testNoLegendInATinyPlot(self):
        height = 7 * _plotstyle.fontHeight(
            qt.QApplication.font().pointSizeF(), 100.)
        backend = self.newBackend(500, int(height))
        backend.setInPlotLegend(True)
        self.addCurves(backend, 3)
        self.assertIsNone(backend.ax.get_legend())
        self.assertEqual(backend.graph.legendRows, 0)
        backend.graph.resize(500, 500)
        self.qapp.processEvents()
        self.assertIsNotNone(backend.ax.get_legend())

    def testLegendWrapsAndSummarisesLongLists(self):
        backend = self.newBackend(500, 400)
        backend.setInPlotLegend(True)
        self.addCurves(backend, 14)
        legend = backend.ax.get_legend()
        texts = [t.get_text() for t in legend.get_texts()]
        self.assertTrue(texts[-1].startswith("+"), texts)
        self.assertLessEqual(backend.graph.legendRows, 3)
        # markers and other helpers are never listed
        backend.insertXMarker(10., "m", text="x", color="blue")
        self.assertNotIn("__MARKER__m", [t.get_text() for t in
                                         backend.ax.get_legend().get_texts()])

    def testLegendSpaceIsGivenBack(self):
        backend = self.newBackend()
        backend.setInPlotLegend(True)
        height = backend.ax.get_position().height
        self.addCurves(backend, 3)
        self.assertLess(backend.ax.get_position().height, height)
        for line in list(backend.ax.lines)[1:]:
            backend.removeCurve(line.get_label())
        backend.replot()
        self.assertIsNone(backend.ax.get_legend())
        self.assertAlmostEqual(backend.ax.get_position().height, height)

    def testCurvesAreReadableOnTheirBackground(self):
        backend = self.newBackend()
        backend.addCurve(numpy.arange(5.), numpy.arange(5.), legend="lime",
                         info={}, color="#00ff00")
        self.assertGreaterEqual(
            _plotstyle.contrast(backend.ax.lines[0].get_color(), "#ffffff"), 2.95)
        # the colour asked for is what the plot remembers (saved in settings)
        self.assertEqual(backend.ax.lines[0]._plot_info["color"], "#00ff00")


class TestCurveWindows(TestCaseQt):
    allowedLeakingWidgets = 1000

    def tearDown(self):
        from PyMca5.PyMcaGui.plotting import PyMcaPrintPreview
        PyMcaPrintPreview.resetSingletonPrintPreview()
        super().tearDown()

    def testScanWindowUsesTheCuratedPalette(self):
        from PyMca5.PyMcaGui.pymca import ScanWindow
        from PyMca5.PyMcaGraph import Plot
        window = ScanWindow.ScanWindow(backend="matplotlib")
        self.assertEqual(window.colorList, Colors.CURVE_COLORS)
        # other users of the class level list (mask colours) are unchanged
        self.assertNotEqual(Plot.Plot.colorList, Colors.CURVE_COLORS)

    def testLegendListAndPlotLegendDoNotRepeatEachOther(self):
        from PyMca5.PyMcaGui.pymca import McaWindow
        window = McaWindow.McaWindow(backend="matplotlib")
        window.show()
        self.qapp.processEvents()
        x = numpy.arange(50.)
        for i in range(3):
            window.addCurve(x, x * (i + 1), legend="curve %d" % i, info={},
                            replot=False)
        window.replot()
        backend = window._plot
        self.assertIsNotNone(backend.ax.get_legend())
        window.showLegends(True)   # the legend list takes over
        self.qapp.processEvents()
        self.assertIsNone(backend.ax.get_legend())
        window.showLegends(False)
        self.qapp.processEvents()
        self.assertIsNotNone(backend.ax.get_legend())

    def testImageWindowsDoNotGetALegend(self):
        from PyMca5.PyMcaGui.plotting import PlotWindow
        window = PlotWindow.PlotWindow(backend="matplotlib")
        self.assertFalse(window._inPlotLegendAllowed)


def getSuite(auto=True):
    test_suite = unittest.TestSuite()
    test_suite.addTest(
        unittest.defaultTestLoader.loadTestsFromTestCase(TestPlotStyle))
    if sys.platform.startswith('linux') and not os.environ.get('DISPLAY', ''):
        class SkipGUITest(unittest.TestCase):
            def runTest(self):
                self.skipTest('Widgets tests disabled (DISPLAY env. variable not set)')
        test_suite.addTest(SkipGUITest())
        return test_suite
    if os.environ.get('WITH_QT_TEST', 'True') == 'False':
        class SkipGUITest(unittest.TestCase):
            def runTest(self):
                self.skipTest('Widgets tests skipped by WITH_QT_TEST env var')
        test_suite.addTest(SkipGUITest())
        return test_suite
    for TestCaseCls in (TestPlotTheme, TestPlotLayout, TestMarkerLabels,
                        TestCurvesAndLegend, TestCurveWindows):
        test_suite.addTest(
            unittest.defaultTestLoader.loadTestsFromTestCase(TestCaseCls))
    return test_suite


def test(auto=False):
    return unittest.TextTestRunner(verbosity=2).run(getSuite(auto=auto))


if __name__ == '__main__':
    app = qt.QApplication([])
    result = test(auto=len(sys.argv) <= 1)
    app = None
    sys.exit(not result.wasSuccessful())
