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
"""Checks of the main window guidance: empty state, status, menus, drops."""
__author__ = "PyMca developers"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy

import PyMca5.PyMcaGui.PyMcaQt as qt
from PyMca5 import PyMcaDataDir
from PyMca5.PyMcaGui.misc.testutils import TestCaseQt


class TestMainWindowUsability(TestCaseQt):
    # The main window creates many helper widgets that live as long as the
    # application, as in the existing TestPyMcaMain.
    allowedLeakingWidgets = 1000

    def setUp(self):
        super().setUp()
        from PyMca5.PyMcaGui.pymca import PyMcaMain
        self.module = PyMcaMain
        self.window = PyMcaMain.PyMcaMain(fresh=True)
        self.window.show()
        self.window._chromeTimer.stop()  # only explicit events may update
        self.qapp.processEvents()
        self.example = os.path.join(PyMcaDataDir.PYMCA_DATA_DIR, "XRFSpectrum.mca")

    def tearDown(self):
        from PyMca5.PyMcaGui.plotting import PyMcaPrintPreview
        self.window._chromeTimer.stop()
        self.window.close()
        PyMcaPrintPreview.resetSingletonPrintPreview()
        super().tearDown()

    def testTabTitlesAreStable(self):
        """Other code looks tabs up by title: guidance must not rename them."""
        tabs = self.window.mainTabWidget
        titles = [tabs.tabText(i) for i in range(tabs.count())]
        self.assertEqual(titles[:2], ["MCA", "SCAN"])
        sourceTabs = self.window.sourceWidget.tabWidget
        sourceTitles = [sourceTabs.tabText(i) for i in range(sourceTabs.count())]
        self.assertIn("SpecFile", sourceTitles)
        self.assertEqual(sourceTabs.tabToolTip(sourceTitles.index("SpecFile")) != "", True)

    def testEmptyStateWelcomesTheUser(self):
        self.window._updateChrome()
        self.assertFalse(self.window.welcome.isHidden())
        self.assertEqual(self.window.welcome.titleLabel.text(), "Welcome to PyMca")
        self.assertEqual(self.window.statusSummary.text(), "No data source open")
        self.assertFalse(self.window.sourceWidget.emptyHint.isHidden())
        self.assertTrue(self.window.sourceWidget.tabWidget.isHidden())

    def testOpeningAFileExplainsTheNextStep(self):
        self.assertTrue(self.window.openDataFile(self.example))
        self.window._updateChrome()
        welcome = self.window.welcome
        self.assertFalse(welcome.isHidden())
        self.assertEqual(welcome.titleLabel.text(), "Choose what to plot")
        self.assertIn("XRFSpectrum.mca", welcome.subtitleLabel.text())
        self.assertTrue(welcome.startBlock.isHidden())
        self.assertIn("nothing plotted yet", self.window.statusSummary.text())
        self.assertIn("XRFSpectrum.mca", self.window.windowTitle())
        self.assertFalse(self.window.sourceWidget.tabWidget.isHidden())
        self.assertTrue(self.window.sourceWidget.emptyHint.isHidden())

    def testPlottingHidesTheGuidance(self):
        self.window.openDataFile(self.example)
        self.window.mcaWindow.addCurve(numpy.arange(10.), numpy.arange(10.),
                                       legend="test", info={}, replot=False)
        self.window._updateChrome()
        self.assertTrue(self.window.welcome.isHidden())
        self.assertIn("1 spectrum plotted", self.window.statusSummary.text())

    def testPlottingFromThePanelUpdatesGuidanceImmediately(self):
        """The real user flow: pick a scan, press ADD. No timer, no manual refresh."""
        self.window.openDataFile(self.example)
        selector = self.window.sourceWidget.selectorWidget["SpecFile"]
        item = selector.list.topLevelItem(1)  # scan 2.1 holds the MCA
        selector.list.setCurrentItem(item)
        item.setSelected(True)
        self.qapp.processEvents()
        selector.addButton.click()
        self.qapp.processEvents()
        self.assertEqual(
            len(self.window.mcaWindow.getAllCurves(just_legend=True)), 1)
        self.assertTrue(self.window.welcome.isHidden())
        self.assertIn("1 spectrum plotted", self.window.statusSummary.text())
        # and removing it brings the guidance back at once
        selector.removeButton.click()
        self.qapp.processEvents()
        self.assertEqual(
            len(self.window.mcaWindow.getAllCurves(just_legend=True)), 0)
        self.assertFalse(self.window.welcome.isHidden())
        self.assertIn("nothing plotted yet", self.window.statusSummary.text())

    def testClosingTheSourceReturnsToTheStart(self):
        self.window.openDataFile(self.example)
        self.window.sourceWidget.sourceSelector.closeFile()
        self.window._updateChrome()
        self.assertEqual(self.window.welcome.titleLabel.text(), "Welcome to PyMca")
        self.assertEqual(self.window.statusSummary.text(), "No data source open")

    def testUnreadableFileIsReportedNotRaised(self):
        shown = []
        with mock.patch.object(qt.QMessageBox, "exec",
                               lambda box: shown.append(box.text()) or 0):
            ok = self.window.openDataFile("/nonexistent/folder/missing.mca")
        self.assertFalse(ok)
        self.assertEqual(len(shown), 1)
        self.assertIn("missing.mca", shown[0])

    def testFileThatCannotBeReadIsNotKept(self):
        """The file exists but PyMca cannot read it: nothing stays behind"""
        self.assertTrue(self.window.openDataFile(self.example))
        selector = self.window.sourceWidget.sourceSelector
        folder = tempfile.mkdtemp(prefix="pymca")
        self.addCleanup(shutil.rmtree, folder)
        contents = {"empty.dat": b"",
                    "document.pdf": b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n",
                    "text.txt": b"hello world\n",
                    "broken.edf": b"{\nHeaderID = EH:1\n",
                    "broken.h5": b"\x89HDF\r\n\x1a\n" + b"\0" * 300}
        for name, content in contents.items():
            filename = os.path.join(folder, name)
            with open(filename, "wb") as f:
                f.write(content)
            shown = []
            with mock.patch.object(qt.QMessageBox, "exec",
                                   lambda box: shown.append(
                                       (box.text(), box.informativeText())) or 0):
                self.assertFalse(self.window.openDataFile(filename), name)
            self.assertEqual(len(shown), 1, name)
            self.assertIn(name, shown[0][0])
            if name in ("empty.dat", "document.pdf", "text.txt"):
                self.assertIn("No numeric data", shown[0][1])
            self.assertEqual(list(selector.mapCombo), ["XRFSpectrum.mca"])
            self.assertEqual(selector.fileCombo.count(), 1)
            self.assertEqual(len(self.window.sourceWidget.sourceList), 1)
            self.assertIn("Could not open", self.window.statusBar().currentMessage())
        # the source that was open can still be used
        panel = self.window.sourceWidget.selectorWidget["SpecFile"]
        self.assertGreater(panel.list.topLevelItemCount(), 0)

    def testLeavingFullScreenKeepsTheWindowMaximized(self):
        self.window.showMaximized()
        self.qapp.processEvents()
        self.assertTrue(self.window.isMaximized())
        self.window._setFullScreen(True)
        self.qapp.processEvents()
        self.assertTrue(self.window.isFullScreen())
        self.window._setFullScreen(False)
        self.qapp.processEvents()
        self.assertFalse(self.window.isFullScreen())
        self.assertTrue(self.window.isMaximized())

    def testPrintUsesTheCurrentTab(self):
        printed = []
        # what the main window uses of an image window
        image = qt.QWidget()
        image.setPlotEnabled = lambda value: None
        image.graphWidget = mock.Mock()
        image.graphWidget.printGraph = lambda: printed.append("image")
        self.window.imageWindowDict["Image"] = image
        self.addCleanup(self.window.imageWindowDict.pop, "Image")
        tabs = self.window.mainTabWidget
        tabs.addTab(image, "Image")
        with mock.patch.object(self.window.mcaWindow, "printGraph",
                               lambda: printed.append("mca")), \
             mock.patch.object(self.window.scanWindow, "printGraph",
                               lambda: printed.append("scan")):
            for widget in (self.window.mcaWindow, self.window.scanWindow, image):
                tabs.setCurrentWidget(widget)
                self.qapp.processEvents()
                self.window.onPrint()
        self.assertEqual(printed, ["mca", "scan", "image"])
        tabs.removeTab(tabs.indexOf(image))
        image.deleteLater()

    def testDroppedFiles(self):
        directory = os.path.dirname(self.example)
        mime = qt.QMimeData()
        mime.setUrls([qt.QUrl.fromLocalFile(self.example),
                      qt.QUrl.fromLocalFile(directory),
                      qt.QUrl("http://example.com/data.mca")])
        self.assertEqual(self.window._droppedFiles(mime), [self.example])
        self.assertEqual(self.window._droppedFiles(qt.QMimeData()), [])

    def testDropEventOpensTheFile(self):
        mime = qt.QMimeData()
        mime.setUrls([qt.QUrl.fromLocalFile(self.example)])
        enter = qt.QDragEnterEvent(qt.QPoint(50, 50), qt.Qt.CopyAction, mime,
                                   qt.Qt.LeftButton, qt.Qt.NoModifier)
        enter.ignore()
        self.window.dragEnterEvent(enter)
        self.assertTrue(enter.isAccepted())
        text = qt.QMimeData()
        text.setText("not a file")
        refused = qt.QDragEnterEvent(qt.QPoint(50, 50), qt.Qt.CopyAction, text,
                                     qt.Qt.LeftButton, qt.Qt.NoModifier)
        refused.accept()
        self.window.dragEnterEvent(refused)
        self.assertFalse(refused.isAccepted())
        drop = qt.QDropEvent(qt.QPointF(50, 50), qt.Qt.CopyAction, mime,
                             qt.Qt.LeftButton, qt.Qt.NoModifier)
        self.window.dropEvent(drop)
        for _ in range(5):
            self.qapp.processEvents()
        self.assertEqual(
            self.window.sourceWidget.sourceSelector.fileCombo.count(), 1)

    def testReadoutsAreSizedByTheirTextNotTheWidestGlyph(self):
        """Fields sized with maxWidth() * length made the window wider than
        most laptop screens."""
        from PyMca5.PyMcaGui.pymca import ScanWindowInfoWidget
        mca = self.window.mcaWindow
        limit = mca._xPos.fontMetrics().horizontalAdvance("#" * 14) + 40
        self.assertLessEqual(mca._xPos.maximumWidth(), limit)
        self.assertLessEqual(mca._yPos.maximumWidth(), limit)
        hkl = ScanWindowInfoWidget.HKL()
        limit = hkl.h.fontMetrics().horizontalAdvance("##.####") + 40
        self.assertLessEqual(hkl.h.maximumWidth(), limit)

    def testWindowFitsALaptopScreen(self):
        self.assertLess(self.window.mdi.minimumSizeHint().width()
                        + self.window.sourceFrame.minimumWidth(), 1366)

    def testPanelActionFollowsThePanel(self):
        action = self.window.actionToggleSource
        self.assertTrue(action.isChecked())
        action.trigger()
        self.qapp.processEvents()
        self.assertTrue(self.window.sourceFrame.isHidden())
        self.assertFalse(action.isChecked())
        action.trigger()
        self.qapp.processEvents()
        self.assertFalse(self.window.sourceFrame.isHidden())
        self.assertTrue(action.isChecked())
        # hiding with the panel's own button must update the menu check mark
        self.window.closeButton.click()
        self.qapp.processEvents()
        self.assertFalse(action.isChecked())

    def testSaveActionNamesWhatItSaves(self):
        self.window._showMcaTab()
        self.window._updateSaveAction()
        self.assertIn("Spectrum", self.window.actionSaveAs.text())
        self.window._showScanTab()
        self.window._updateSaveAction()
        self.assertIn("Scan", self.window.actionSaveAs.text())

    def testShortcutsDoNotCollide(self):
        sections = self.window._shortcutSections()
        keys = [key for _, entries in sections for _, key in entries]
        self.assertTrue(all(keys))
        self.assertEqual(len(keys), len(set(keys)), keys)
        actions = [a for a in self.window.findChildren(qt.QAction)
                   if not a.shortcut().isEmpty() and a.parent() is self.window]
        shortcuts = [a.shortcut().toString() for a in actions]
        # actions created by the base class are never attached to a widget
        def owners(action):
            if hasattr(action, "associatedObjects"):   # Qt6
                return action.associatedObjects()
            return action.associatedWidgets()
        attached = [a.shortcut().toString() for a in actions
                    if a in self.window.actions() or owners(a)]
        self.assertEqual(len(attached), len(set(attached)), shortcuts)

    def testEveryMenuEntryExplainsItself(self):
        for action in (self.window.actionOpen, self.window.actionSaveAs,
                       self.window.actionToggleSource,
                       self.window.actionQuickStart,
                       self.window.actionIdentifyPeaks):
            self.assertTrue(action.toolTip())
            self.assertTrue(action.statusTip())
        self.assertIn("Ctrl+O", self.window.actionOpen.toolTip().replace("⌘", "Ctrl+"))

    def testHelpDialogs(self):
        from PyMca5.PyMcaGui.pymca import PyMcaWelcome
        about = PyMcaWelcome.AboutDialog(self.window)
        self.assertIn("PyMca:", about.plainText())
        self.assertIn("Python:", about.plainText())
        guide = PyMcaWelcome.QuickStartDialog(self.window)
        self.assertIn("ADD", guide.browser.toPlainText())
        sheet = PyMcaWelcome.ShortcutsDialog(self.window,
                                             self.window._shortcutSections())
        self.assertIn("Ctrl+O", sheet.browser.toPlainText().replace("⌘", "Ctrl+"))


class TestTheme(TestCaseQt):
    def testGuidanceTextIsReadable(self):
        from PyMca5.PyMcaGui import PyMcaTheme
        for window, text, base in ((qt.QColor(239, 239, 239), qt.QColor(0, 0, 0),
                                    qt.QColor(255, 255, 255)),
                                   (qt.QColor(45, 45, 48), qt.QColor(230, 230, 230),
                                    qt.QColor(37, 37, 38))):
            palette = qt.QPalette()
            palette.setColor(qt.QPalette.Window, window)
            palette.setColor(qt.QPalette.WindowText, text)
            palette.setColor(qt.QPalette.Base, base)
            muted = PyMcaTheme.mutedTextColor(palette)
            self.assertGreaterEqual(PyMcaTheme.contrastRatio(muted, base), 4.5)

    def testAccentIsAdjustedForContrast(self):
        from PyMca5.PyMcaGui import PyMcaTheme
        white = qt.QColor(255, 255, 255)
        # Qt's default highlight blue gives white text only 3.7:1
        blue = qt.QColor(48, 140, 198)
        self.assertLess(PyMcaTheme.contrastRatio(blue, white), 4.5)
        fixed = PyMcaTheme.readableBackground(blue, white)
        self.assertGreaterEqual(PyMcaTheme.contrastRatio(fixed, white), 4.5)
        # a colour that is already fine is left alone
        self.assertEqual(PyMcaTheme.readableBackground(qt.QColor(0, 0, 0), white),
                         qt.QColor(0, 0, 0))


class TestCalibrationControls(TestCaseQt):
    def testStockChoicesAreExplained(self):
        from PyMca5.PyMcaGui.pymca import McaCalibrationControlGUI as gui
        widget = gui.McaCalibrationControlGUI()
        box = widget.calbox
        for index in range(box.count()):
            self.assertTrue(box.itemData(index, qt.Qt.ToolTipRole))
        # user defined calibrations added later are explained too
        box.setOptions(["None", "my calibration"])
        self.assertIn("my calibration", box.itemData(1, qt.Qt.ToolTipRole))

    def testCalibrateButtonOwnsItsMenu(self):
        from PyMca5.PyMcaGui.pymca import McaCalibrationControlGUI as gui
        widget = gui.McaCalibrationControlGUI()
        self.assertIs(widget.calbut.menu(), widget.calmenu)
        texts = [a.text() for a in widget.calmenu.actions() if a.text()]
        self.assertEqual(len(texts), 4)
        self.assertTrue(all(a.statusTip() for a in widget.calmenu.actions()
                            if a.text()))


def getSuite(auto=True):
    test_suite = unittest.TestSuite()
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
    for TestCaseCls in (TestMainWindowUsability, TestTheme,
                        TestCalibrationControls):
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
