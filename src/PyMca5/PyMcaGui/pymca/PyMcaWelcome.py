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
"""First-run guidance and help dialogs for the PyMca main window.

* :class:`WelcomeWidget`: empty state shown over the MCA tab until data is loaded
* :class:`QuickStartDialog`: the same guidance as a reference
* :class:`ShortcutsDialog`: keyboard shortcut sheet
* :class:`AboutDialog`: version information that can be copied to a bug report
"""
__author__ = "PyMca developers"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"

import sys
import platform
import html

from PyMca5.PyMcaGui import PyMcaQt as qt
from PyMca5.PyMcaGui import PyMcaTheme

DOCUMENTATION_URL = "http://www.silx.org/doc/PyMca/dev/"

SUPPORTED_FORMATS = "Spec, EDF, HDF5/NeXus, SPE, CSV, TIFF and JCAMP-DX"


def showOpenError(parent, name, error, details=""):
    """Tell that a data source could not be opened and what can be done."""
    msg = qt.QMessageBox(parent)
    msg.setIcon(qt.QMessageBox.Warning)
    msg.setWindowTitle("Can\u2019t Open File")
    msg.setText("PyMca couldn\u2019t open \u201c%s\u201d." % name)
    msg.setInformativeText(
        "Check that the file exists, that you can read it and that it is a "
        "supported format (%s).\n\nReason: %s" % (SUPPORTED_FORMATS, error))
    if details:
        msg.setDetailedText(details)
    msg.exec()

QUICK_START_STEPS = (
    ("Open your data",
     "Choose <b>File \u25b8 Open Data File\u2026</b> (Ctrl+O) or drop a file on "
     "the window. Supported formats: %s." % SUPPORTED_FORMATS),
    ("Choose what to plot",
     "In the <b>Data Sources</b> panel, select a spectrum, scan or image and "
     "press <b>ADD</b> to plot it next to what is already shown, or "
     "<b>REPLACE</b> to start from a clean plot. <b>REMOVE</b> takes it off."),
    ("Inspect and calibrate",
     "Zoom with the mouse, use the toolbar above the plot for ROIs, peak "
     "search and axes. Set the energy calibration in the "
     "<b>Calibration</b> row under the plot."),
    ("Fit",
     "Use the <b>Fit</b> button of the plot toolbar and choose "
     "<b>Advanced</b> for a full XRF fit, or open "
     "<b>Tools \u25b8 Batch Fitting\u2026</b> to fit many spectra."),
)


WELCOME_STEPS = (
    ("Open a file", "Spec, EDF, HDF5/NeXus, CSV, TIFF and more."),
    ("Pick what to plot",
     "Select a spectrum, scan or image in <b>Data Sources</b>, then press <b>ADD</b>."),
    ("Calibrate and fit",
     "Use the <b>Calibration</b> row and the <b>Fit</b> button of the plot toolbar."),
)


def _styled(widget, sheet):
    if widget.styleSheet() != sheet:
        widget.setStyleSheet(sheet)


class WelcomeWidget(qt.QFrame):
    """Empty state: one obvious next step plus a short orientation."""
    sigOpenFile = qt.pyqtSignal()
    sigLoadExample = qt.pyqtSignal(str)
    sigShowGuide = qt.pyqtSignal()
    sigShowDocumentation = qt.pyqtSignal()

    EXAMPLES = (("XRF spectrum", "XRF Analysis"),
                ("Steel, tertiary excitation", "Tertiary Excitation"))

    def __init__(self, parent=None, openShortcut="Ctrl+O"):
        qt.QFrame.__init__(self, parent)
        self.setObjectName("pymcaWelcome")
        self.setAutoFillBackground(True)
        self.setFrameShape(qt.QFrame.NoFrame)

        card = qt.QWidget(self)
        card.setMaximumWidth(640)
        cardLayout = qt.QVBoxLayout(card)
        cardLayout.setContentsMargins(24, 16, 24, 16)
        cardLayout.setSpacing(8)

        self.titleLabel = qt.QLabel("Welcome to PyMca", card)
        self.titleLabel.setObjectName("pymcaWelcomeTitle")
        self.subtitleLabel = qt.QLabel(
            "X-ray fluorescence analysis: load a spectrum, calibrate it and fit it.", card)
        self.subtitleLabel.setObjectName("pymcaWelcomeMuted")
        self.subtitleLabel.setWordWrap(True)

        self.startBlock = qt.QWidget(card)
        startLayout = qt.QVBoxLayout(self.startBlock)
        startLayout.setContentsMargins(0, 0, 0, 0)
        startLayout.setSpacing(10)

        self.openButton = qt.QPushButton("Open Data File\u2026", self.startBlock)
        self.openButton.setObjectName("pymcaPrimary")
        self.openButton.setToolTip("Choose a data file to plot (%s)" % openShortcut)
        self.openButton.setCursor(qt.QCursor(qt.Qt.PointingHandCursor))
        self.openButton.setDefault(True)
        self.openButton.setMinimumHeight(38)
        self.openButton.clicked.connect(self.sigOpenFile.emit)

        self.dropHint = qt.QLabel(
            "or press %s, or drop a file anywhere in this window"
            % openShortcut, self.startBlock)
        self.dropHint.setObjectName("pymcaWelcomeMuted")
        self.dropHint.setWordWrap(True)

        self.exampleLabel = qt.QLabel("No data at hand? Try an example", self.startBlock)
        self.exampleLabel.setObjectName("pymcaWelcomeHeading")
        exampleRow = qt.QHBoxLayout()
        exampleRow.setSpacing(8)
        self.exampleButtons = []
        for label, key in self.EXAMPLES:
            button = qt.QPushButton(label, self.startBlock)
            button.setObjectName("pymcaSecondary")
            button.setMinimumHeight(30)
            button.setToolTip("Load the bundled example \u201c%s\u201d" % label)
            button.clicked.connect(lambda checked=False, k=key: self.sigLoadExample.emit(k))
            exampleRow.addWidget(button)
            self.exampleButtons.append(button)
        exampleRow.addStretch(1)

        self.stepsLabel = qt.QLabel(self._stepsHtml(), card)
        self.stepsLabel.setObjectName("pymcaWelcomeMuted")
        self.stepsLabel.setWordWrap(True)
        self.stepsLabel.setTextFormat(qt.Qt.RichText)

        linkRow = qt.QHBoxLayout()
        linkRow.setSpacing(16)
        self.guideButton = qt.QPushButton("Getting started guide", card)
        self.docsButton = qt.QPushButton("Online documentation", card)
        self.openAnotherButton = qt.QPushButton("Open another file\u2026", card)
        self.openAnotherButton.clicked.connect(self.sigOpenFile.emit)
        for button in (self.guideButton, self.docsButton, self.openAnotherButton):
            button.setObjectName("pymcaLink")
            button.setFlat(True)
            button.setCursor(qt.QCursor(qt.Qt.PointingHandCursor))
        self.guideButton.clicked.connect(self.sigShowGuide.emit)
        self.docsButton.clicked.connect(self.sigShowDocumentation.emit)
        linkRow.addWidget(self.openAnotherButton)
        linkRow.addWidget(self.guideButton)
        linkRow.addWidget(self.docsButton)
        linkRow.addStretch(1)

        cardLayout.addWidget(self.titleLabel)
        cardLayout.addWidget(self.subtitleLabel)
        cardLayout.addSpacing(6)
        startLayout.addWidget(self.openButton, 0, qt.Qt.AlignLeft)
        startLayout.addWidget(self.dropHint)
        startLayout.addSpacing(8)
        startLayout.addWidget(self.exampleLabel)
        startLayout.addLayout(exampleRow)
        cardLayout.addWidget(self.startBlock)
        cardLayout.addSpacing(8)
        cardLayout.addWidget(self.stepsLabel)
        cardLayout.addLayout(linkRow)

        row = qt.QHBoxLayout()
        row.addStretch(1)
        row.addWidget(card, 100)
        row.addStretch(1)
        outer = qt.QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(2)

        self.setTabOrder(self.openButton, self.exampleButtons[0])
        self.setTabOrder(self.exampleButtons[-1], self.guideButton)
        self.setTabOrder(self.guideButton, self.docsButton)
        self._mode = None
        self._focusGiven = False
        self._styling = False
        self.setMode("start")
        self._applyStyle()

    @staticmethod
    def _stepsHtml(steps=WELCOME_STEPS, first=1):
        items = "".join(
            "<tr><td valign='top' style='padding-right:10px'><b>%d</b></td>"
            "<td style='padding-bottom:6px'><b>%s.</b> %s</td></tr>"
            % (number, title, text)
            for number, (title, text) in enumerate(steps, first))
        return "<table cellspacing='0'>%s</table>" % items

    def setMode(self, mode, sourceName=""):
        """``"start"``: no data source yet. ``"select"``: a source is open
        but nothing is plotted, so explain what to do next."""
        key = (mode, sourceName)
        if key == self._mode:
            return
        self._mode = key
        start = mode == "start"
        self.startBlock.setVisible(start)
        self.openAnotherButton.setVisible(not start)
        if start:
            self.titleLabel.setText("Welcome to PyMca")
            self.subtitleLabel.setText(
                "X-ray fluorescence analysis: load a spectrum, calibrate it "
                "and fit it.")
            self.stepsLabel.setText(self._stepsHtml())
        else:
            self.titleLabel.setText("Choose what to plot")
            self.subtitleLabel.setText(
                "\u201c%s\u201d is open. Pick something from it in the "
                "<b>Data Sources</b> panel." % html.escape(sourceName))
            self.stepsLabel.setText(self._stepsHtml(WELCOME_STEPS[1:]))

    def _applyStyle(self):
        # Read the application palette: a widget style sheet rewrites the
        # widget's own palette, which would re-trigger this very method.
        if self._styling:
            return
        self._styling = True
        try:
            self._buildStyle(qt.QApplication.palette())
        finally:
            self._styling = False

    def _buildStyle(self, palette):
        muted = PyMcaTheme.mutedTextColor(palette).name()
        base = palette.color(qt.QPalette.Base).name()
        sheet = (
            "QFrame#pymcaWelcome { background-color: %s; }"
            "QLabel#pymcaWelcomeTitle { font-size: 26pt; font-weight: 600; }"
            "QLabel#pymcaWelcomeHeading { font-weight: 600; }"
            "QLabel#pymcaWelcomeMuted { color: %s; }"
            "QPushButton#pymcaLink { border: 1px solid transparent; color: palette(link);"
            " text-decoration: underline; padding: 2px 4px; text-align: left; }"
            "QPushButton#pymcaLink:focus { border: 1px solid palette(highlight); }"
        ) % (base, muted)
        sheet += PyMcaTheme.primaryButtonStyleSheet(palette)
        sheet += PyMcaTheme.secondaryButtonStyleSheet(palette)
        _styled(self, sheet)

    def changeEvent(self, event):
        if event.type() == qt.QEvent.PaletteChange:
            self._applyStyle()
        qt.QFrame.changeEvent(self, event)

    def showEvent(self, event):
        qt.QFrame.showEvent(self, event)
        # Give keyboard focus once, on first launch. Taking it back every time
        # the page reappears would steal it from the data sources panel.
        if not self._focusGiven and self._mode and self._mode[0] == "start":
            self._focusGiven = True
            self.openButton.setFocus(qt.Qt.OtherFocusReason)


class _TextDialog(qt.QDialog):
    def __init__(self, parent, title, htmlText, size=(580, 600)):
        qt.QDialog.__init__(self, parent)
        self.setWindowTitle(title)
        self.resize(*size)
        layout = qt.QVBoxLayout(self)
        self.browser = qt.QTextBrowser(self)
        self.browser.setOpenExternalLinks(True)
        self.browser.setHtml(htmlText)
        layout.addWidget(self.browser)
        buttons = qt.QHBoxLayout()
        buttons.addStretch(1)
        self.buttonLayout = buttons
        self.closeButton = qt.QPushButton("Close", self)
        self.closeButton.setDefault(True)
        self.closeButton.clicked.connect(self.accept)
        buttons.addWidget(self.closeButton)
        layout.addLayout(buttons)


class QuickStartDialog(_TextDialog):
    def __init__(self, parent=None):
        steps = "".join(
            "<li style='margin-bottom:8px'><b>%s.</b> %s</li>" % step
            for step in QUICK_START_STEPS)
        text = (
            "<h2>Getting started with PyMca</h2>"
            "<ol>%s</ol>"
            "<p>Press <b>F1</b> at any time to come back to this guide. "
            "Hover over a button to see what it does and its shortcut.</p>"
            "<p>More help: <b>Help \u25b8 MCA HOWTO</b>, "
            "<b>Help \u25b8 Data Display HOWTO</b> and the "
            "<a href='%s'>online documentation</a>.</p>"
        ) % (steps, DOCUMENTATION_URL)
        _TextDialog.__init__(self, parent, "Getting Started", text)


class ShortcutsDialog(_TextDialog):
    """``sections`` is a list of ``(heading, [(label, shortcut), ...])``."""
    def __init__(self, parent=None, sections=()):
        body = []
        for heading, entries in sections:
            rows = "".join(
                "<tr><td width='260' style='padding:2px 18px 2px 0'>%s</td>"
                "<td><b>%s</b></td></tr>" % (html.escape(label), html.escape(key))
                for label, key in entries)
            body.append("<h3>%s</h3><table>%s</table>" % (html.escape(heading), rows))
        _TextDialog.__init__(self, parent, "Keyboard Shortcuts",
                             "".join(body), size=(480, 600))


def versionInfo():
    """Return ``[(name, version), ...]`` for the components that matter in a bug report."""
    import PyMca5
    info = [("PyMca", PyMca5.version()),
            ("Python", platform.python_version()),
            ("Platform", platform.platform())]
    binding = qt.BINDING
    bindingVersion = getattr(qt, "PYQT_VERSION_STR", None) or \
        getattr(sys.modules.get(binding), "__version__", "unknown")
    info.append((binding, bindingVersion))
    info.append(("Qt", qt.qVersion()))
    for name in ("numpy", "silx", "h5py", "matplotlib", "fisx"):
        try:
            module = __import__(name)
            version = getattr(module, "__version__", None) or \
                getattr(module, "version", None)
            info.append((name, version if isinstance(version, str) else "unknown"))
        except Exception:
            info.append((name, "not installed"))
    return info


class AboutDialog(_TextDialog):
    def __init__(self, parent=None, settingsFile=None):
        self._info = versionInfo()
        rows = "".join(
            "<tr><td style='padding-right:16px'>%s</td><td>%s</td></tr>"
            % (html.escape(name), html.escape(str(value)))
            for name, value in self._info)
        if settingsFile:
            rows += ("<tr><td style='padding-right:16px'>Settings file</td>"
                     "<td>%s</td></tr>" % html.escape(settingsFile))
        text = (
            "<h2>PyMca</h2>"
            "<p>X-ray fluorescence toolkit developed at the ESRF. "
            "Released under the MIT license.</p>"
            "<p><a href='%s'>Documentation</a></p>"
            "<h3>Version information</h3><table>%s</table>"
            "<p>Please include this information when reporting a problem.</p>"
        ) % (DOCUMENTATION_URL, rows)
        _TextDialog.__init__(self, parent, "About PyMca", text, size=(540, 560))
        self.copyButton = qt.QPushButton("Copy Version Info", self)
        self.copyButton.clicked.connect(self._copy)
        self.buttonLayout.insertWidget(0, self.copyButton)

    def plainText(self):
        return "\n".join("%s: %s" % item for item in self._info)

    def _copy(self):
        qt.QApplication.clipboard().setText(self.plainText())
        self.copyButton.setText("Copied")
