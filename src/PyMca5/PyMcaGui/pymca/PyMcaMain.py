#!/usr/bin/env python
#/*##########################################################################
# Copyright (C) 2004-2026 European Synchrotron Radiation Facility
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
__author__ = "V.A. Sole - ESRF"
__contact__ = "sole@esrf.fr"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"

from PyMca5.PyMcaGui import PyMcaAppInit

if __name__== '__main__':
    PyMcaAppInit.init_before_app_import()

import os
import sys
import profile
import pstats
import traceback
import logging

if sys.platform == 'win32':
    import ctypes
    from ctypes.wintypes import MAX_PATH

from PyMca5.PyMcaMisc import CliUtils

from PyMca5.PyMcaGui import PyMcaQt as qt
from PyMca5.PyMcaGui import PyMcaTheme
from PyMca5.PyMcaGui.io import PyMcaFileDialogs
QTVERSION = qt.qVersion()

try:
    import silx
    # try to import silx prior to importing matplotlib to prevent
    # unnecessary warning
    import silx.gui.plot
except Exception:
    pass

from PyMca5.PyMcaGui.pymca import PyMcaMdi
from PyMca5.PyMcaGui.pymca import PyMcaWelcome
IconDict = PyMcaMdi.IconDict
IconDict0 = PyMcaMdi.IconDict0
QString = qt.safe_str

try:
    from PyMca5.PyMcaGui.physics.xrf import XRFMCPyMca
    XRFMC_FLAG = True
except Exception:
    XRFMC_FLAG = False

try:
    from PyMca5.PyMcaGui.pymca import SumRulesTool
    SUMRULES_FLAG = True
except Exception:
    SUMRULES_FLAG = False

# prefer lazy import to avoid OpenCL related crashes on startup
TOMOGUI_FLAG = True

import PyMca5
from PyMca5 import PyMcaDataDir
__version__ = PyMca5.version()

_logger = logging.getLogger(__name__)

from PyMca5.PyMcaGraph.Plot import Plot
from PyMca5.PyMcaGui.pymca import ScanWindow
from PyMca5.PyMcaGui.pymca import McaWindow

from PyMca5.PyMcaGui.pymca import PyMcaImageWindow
from PyMca5.PyMcaGui.pymca import PyMcaHKLImageWindow

try:
    #This is to make sure it is properly frozen
    #and that Object3D is fully supported
    import OpenGL.GL
    OBJECT3D = False
    if ("PySide6.QtOpenGL") in sys.modules or \
       ("PySide2.QtOpenGL") in sys.modules or \
       ("PyQt5.QtOpenGL") in sys.modules:
        OBJECT3D = True
except Exception:
    _logger.info("pyopengl not installed")
    OBJECT3D = False

# Silx OpenGL availability (former Object3D)
try:
    import PyMca5.PyMcaGui.pymca.SilxGLWindow
    isSilxGLAvailable = True
except ImportError:
    isSilxGLAvailable = False

if isSilxGLAvailable:
    SceneGLWindow = PyMca5.PyMcaGui.pymca.SilxGLWindow
else:
    SceneGLWindow = None

try:
    from PyMca5.PyMcaGui.pymca import SilxScatterWindow
except Exception:
    _logger.info("Cannot import SilxScatterWindow")

# check that OpenGL is actually supported (ESRF rnice problems)
OPENGL_DRIVERS_OK = True
if sys.platform.startswith("linux"):
    import subprocess
    if subprocess.call("which glxinfo > /dev/null", shell=True) == 0:
        if subprocess.call("glxinfo > /dev/null", shell=True):
            OPENGL_DRIVERS_OK = False
            isSilxGLAvailable = False
            OBJECT3D = False
            _logger.warning("OpenGL disabled. Errors using glxinfo command")

    if OPENGL_DRIVERS_OK and isSilxGLAvailable:
        # additional test (takes care of disabled forwarding)
        try:
            from silx.gui.utils.glutils import isOpenGLAvailable
            isSilxGLAvailable = isOpenGLAvailable(version=(2, 1), runtimeCheck=True)
            if not isSilxGLAvailable:
                _logger.info("OpenGL >= 2.1 not available")
                if not isOpenGLAvailable(version=(1, 4), runtimeCheck=True):
                    _logger.info("OpenGL >= 1.4 not available")
                    OPENGL_DRIVERS_OK = False
                    OBJECT3D = False
        except Exception:
            _logger.info("Cannot test OpenGL availability %s" % sys.exc_info()[1])

# PyMca 3D disabled in favor of silx
OBJECT3D = isSilxGLAvailable
_logger.info("SilxGL availability: %s", isSilxGLAvailable)

from PyMca5.PyMcaGui.pymca import QDispatcher
from PyMca5.PyMcaGui.physics.xrf import ElementsInfo
from PyMca5.PyMcaGui.physics.xrf import PeakIdentifier
from PyMca5.PyMcaGui.pymca import PyMcaBatch
from PyMca5.PyMcaGui.pymca import Mca2Edf
try:
    from PyMca5.PyMcaGui.pymca import QStackWidget
    from PyMca5.PyMcaGui.pymca import StackSelector
    STACK = True
except Exception:
    STACK = False
from PyMca5.PyMcaGui.pymca import PyMcaPostBatch
from PyMca5.PyMcaGui.pymca import RGBCorrelator
from PyMca5.PyMcaGui.physics.xrf import MaterialEditor
from PyMca5.PyMcaGui.pymca import ChangeLog

from PyMca5.PyMcaIO import ConfigDict
from PyMca5 import PyMcaDirs

try:
    from PyMca5.PyMcaCore import XiaCorrect
    XIA_CORRECT = True
except Exception:
    XIA_CORRECT = False

SOURCESLIST = QDispatcher.QDataSource.source_types.keys()

class PyMcaMain(PyMcaMdi.PyMcaMdi):
    def __init__(
            self, parent=None, name="PyMca", fl=None, spec=None, shm=None, fresh=None, backend=None
        ):
            if fl is None:
                fl = qt.Qt.WA_DeleteOnClose
            PyMcaMdi.PyMcaMdi.__init__(self, parent, name, fl)
            maxheight = qt.QDesktopWidget().height()
            if maxheight < 799 and maxheight > 0:
                self.setMinimumHeight(int(0.8*maxheight))
                self.setMaximumHeight(int(0.9*maxheight))
            self.setWindowTitle(name)
            self.setWindowIcon(qt.QIcon(qt.QPixmap(IconDict['gioconda16'])))
            self.changeLog = None

            self._widgetDict = {}
            self.initSourceBrowser()
            self.initSource()

            self.elementsInfo= None
            self.attenuationTool =  None
            self.identifier  = None
            self.__batch     = None
            self.__mca2Edf   = None
            self.__fit2Spec  = None
            self.__correlator  = None
            self.__imagingTool = None
            self._xrfmcTool = None
            self._sumRulesTool = None
            self.__reconsWidget = None
            self.trainingDataMenu = None

            self.__useTabWidget = True

            if not self.__useTabWidget:
                self.mcaWindow = McaWindow.McaWidget(self.mdi)
                self.scanWindow = ScanWindow.ScanWindow(self.mdi)
                self.imageWindowDict = None
                self.connectDispatcher(self.mcaWindow, self.sourceWidget)
                self.connectDispatcher(self.scanWindow, self.sourceWidget)
                self.mdi.addWindow(self.mcaWindow)
                self.mdi.addWindow(self.scanWindow)
            else:
                if backend is not None:
                    Plot.defaultBackend = backend
                self.mainTabWidget = qt.QTabWidget(self.mdi)
                self.mainTabWidget.setWindowTitle("Main Window")
                self.mcaWindow = McaWindow.McaWindow(backend=backend)
                self.mcaWindow.showRoiWidget(qt.Qt.BottomDockWidgetArea)

                self.scanWindow = ScanWindow.ScanWindow(info=True,
                                                        backend=backend)
                self.scanWindow._togglePointsSignal()
                if OBJECT3D or isSilxGLAvailable:
                    self.glWindow = SceneGLWindow.SceneGLWindow()
                self.mainTabWidget.addTab(self.mcaWindow, "MCA")
                self.mainTabWidget.addTab(self.scanWindow, "SCAN")
                if OBJECT3D or isSilxGLAvailable:
                    self.mainTabWidget.addTab(self.glWindow, "OpenGL")
                subWindow = self.mdi.addSubWindow(self.mainTabWidget)
                # The plot area is not a document: no minimize/maximize/close
                # buttons in the menu bar corner (close would hide all plots).
                subWindow.setWindowFlags(qt.Qt.SubWindow |
                                         qt.Qt.CustomizeWindowHint)
                #print "Markus patch"
                #self.mainTabWidget.show()
                #print "end Markus patch"
                self.mainTabWidget.showMaximized()
                self.imageWindowDict = {}
                self.imageWindowCorrelator = None
                self.sourceWidget.sigAddSelection.connect( \
                         self.dispatcherAddSelectionSlot)
                self.sourceWidget.sigRemoveSelection.connect( \
                         self.dispatcherRemoveSelectionSlot)
                self.sourceWidget.sigReplaceSelection.connect( \
                         self.dispatcherReplaceSelectionSlot)
                self.mainTabWidget.currentChanged[int].connect( \
                    self.currentTabIndexChanged)
                self._initUiChrome()

            self.sourceWidget.sigOtherSignals.connect( \
                         self.dispatcherOtherSignalsSlot)
            currentConfigDict = ConfigDict.ConfigDict()
            try:
                defaultFileName = PyMca5.getDefaultSettingsFile()
                self.configDir  = os.path.dirname(defaultFileName)
            except Exception:
                if not fresh:
                    raise
            if not fresh:
                if os.path.exists(defaultFileName):
                    try:
                        currentConfigDict.read(defaultFileName)
                        self.setConfig(currentConfigDict)
                    except Exception as e:
                        _logger.warning(
                            "Could not apply default settings from '%s': %s\n"
                            "Ignoring them and starting with built-in defaults. "
                            "Use 'File -> Purge Default Settings' or "
                            "'pymca --clean_ini' to remove the file, or "
                            "'pymca -f' to bypass it.",
                            defaultFileName, e)
                        _logger.debug("Default settings traceback:", exc_info=True)
            if spec and shm:
                if len(shm) >= 8:
                    #if shm[0:8] in ['MCA_DATA', 'XIA_DATA']:
                    if shm[0:8] in ['MCA_DATA']:
                        #self.mcaWindow.showMaximized()
                        self.toggleSource()
                        self._startupSelection(source=spec,
                                                selection=shm)
                    else:
                        self._startupSelection(source=spec,
                                                selection=None)
                else:
                     self._startupSelection(source=spec,
                                                selection=None)

    def connectDispatcher(self, viewer, dispatcher=None):
        #I could connect sourceWidget to myself and then
        #pass the selections to the active window!!
        #That will be made in a next iteration I guess
        if dispatcher is None:
            dispatcher = self.sourceWidget
        dispatcher.sigAddSelection.connect(viewer._addSelection)
        dispatcher.sigRemoveSelection.connect(viewer._removeSelection)
        dispatcher.sigReplaceSelection.connect(viewer._replaceSelection)

    def currentTabIndexChanged(self, index):
        legend = "%s" % self.mainTabWidget.tabText(index)
        for key in self.imageWindowDict.keys():
            if key == legend:
                value = True
            else:
                value = False
            self.imageWindowDict[key].setPlotEnabled(value)

    # ------------------------------------------------------------------
    # Window chrome: status bar, empty state, drag and drop
    # ------------------------------------------------------------------
    def _initUiChrome(self):
        self.setAcceptDrops(True)
        self._baseTitle = self.windowTitle()
        self.statusBar().setSizeGripEnabled(True)
        self.statusSummary = qt.QLabel()
        self.statusSummary.setContentsMargins(0, 0, 8, 0)
        self.statusSummary.setToolTip("Current data source and what is plotted")
        self.statusBar().addPermanentWidget(self.statusSummary)

        self.mainTabWidget.setTabToolTip(
            self.mainTabWidget.indexOf(self.mcaWindow),
            "MCA spectra: plot, calibrate and fit (Ctrl+1)")
        self.mainTabWidget.setTabToolTip(
            self.mainTabWidget.indexOf(self.scanWindow),
            "Scans: plot counters and scan data (Ctrl+2)")
        if OBJECT3D or isSilxGLAvailable:
            self.mainTabWidget.setTabToolTip(
                self.mainTabWidget.indexOf(self.glWindow),
                "3D view of the selected data (needs OpenGL)")
        self.mainTabWidget.currentChanged[int].connect(self._updateSaveAction)
        self.mainTabWidget.currentChanged[int].connect(self._updateChrome)

        central = self.mcaWindow.centralWidget()
        self.welcome = PyMcaWelcome.WelcomeWidget(
            central,
            openShortcut=self.actionOpen.shortcut().toString(
                qt.QKeySequence.NativeText))
        self.welcome.sigOpenFile.connect(self.onOpen)
        self.welcome.sigLoadExample.connect(self.loadTrainingData)
        self.welcome.sigShowGuide.connect(self.showQuickStart)
        self.welcome.sigShowDocumentation.connect(self.onWebDocumentation)
        central.installEventFilter(self)
        self.welcome.setGeometry(central.rect())

        self.sourceFrame.installEventFilter(self)
        self.sourceWidget.sourceSelector.sigSourceSelectorSignal.connect(
            self._sourceEvent)
        # Connected after the slots that draw: the status is refreshed as soon
        # as the plot has changed, not at the next timer tick.
        self.sourceWidget.sigAddSelection.connect(self._updateChrome)
        self.sourceWidget.sigRemoveSelection.connect(self._updateChrome)
        self.sourceWidget.sigReplaceSelection.connect(self._updateChrome)

        # Curves may also be added or removed by plugins and tools, which do
        # not go through the dispatcher: a light periodic check keeps the
        # status in sync with what is really plotted.
        self._chromeTimer = qt.QTimer(self)
        self._chromeTimer.setInterval(500)
        self._chromeTimer.timeout.connect(self._updateChrome)
        self._chromeTimer.start()
        self._updateSaveAction()
        self._updateChrome()

    def eventFilter(self, obj, event):
        eventType = event.type()
        if obj is self.sourceFrame:
            if eventType in (qt.QEvent.Show, qt.QEvent.Hide):
                self.actionToggleSource.setChecked(
                    not self.sourceFrame.isHidden())
        elif eventType in (qt.QEvent.Resize, qt.QEvent.Show):
            central = self.mcaWindow.centralWidget()
            if obj is central:
                self.welcome.setGeometry(central.rect())
                self.welcome.raise_()
        return qt.QMainWindow.eventFilter(self, obj, event)

    @staticmethod
    def _plural(count, singular, plural):
        return "%d %s" % (count, singular if count == 1 else plural)

    def _updateChrome(self, *args):
        """Keep the empty state, status bar and window title truthful."""
        try:
            combo = self.sourceWidget.sourceSelector.fileCombo
            nSources = combo.count()
            sourceName = qt.safe_str(combo.currentText())
            nSpectra = len(self.mcaWindow.getAllCurves(just_legend=True))
            nScans = len(self.scanWindow.getAllCurves(just_legend=True))
            nImages = len(self.imageWindowDict)
        except Exception:
            _logger.debug("Cannot update window status", exc_info=True)
            return

        if nSpectra + nScans + nImages > 0:
            self.welcome.setVisible(False)
        else:
            self.welcome.setMode("select" if nSources else "start", sourceName)
            self.welcome.setVisible(True)
            self.welcome.raise_()

        if not nSources:
            summary = "No data source open"
        else:
            parts = []
            if nSpectra:
                parts.append(self._plural(nSpectra, "spectrum", "spectra"))
            if nScans:
                parts.append(self._plural(nScans, "scan curve", "scan curves"))
            if nImages:
                parts.append(self._plural(nImages, "image", "images"))
            summary = "%s \u00b7 %s" % (
                sourceName,
                (", ".join(parts) + " plotted") if parts else "nothing plotted yet")
        if self.statusSummary.text() != summary:
            self.statusSummary.setText(summary)
        title = ("%s \u2013 %s" % (sourceName, self._baseTitle)) if nSources \
            else self._baseTitle
        if self.windowTitle() != title:
            self.setWindowTitle(title)

    def _sourceEvent(self, ddict):
        event = ddict.get("event")
        if event == "NewSourceSelected":
            if self.sourceFrame.isHidden():
                self._setSourceVisible(True)
            if ddict["combokey"] in self.sourceWidget.sourceSelector.mapCombo:
                text = "Opened %s"
            else:
                text = "Could not open %s"
            self.statusBar().showMessage(text % ddict["combokey"], 6000)
        elif event == "SourceClosed":
            self.statusBar().showMessage("Closed %s" % ddict["combokey"], 4000)
        qt.QTimer.singleShot(0, self._updateChrome)

    # drag and drop: open files by dropping them anywhere on the window
    @staticmethod
    def _droppedFiles(mimeData):
        if not mimeData.hasUrls():
            return []
        return [url.toLocalFile() for url in mimeData.urls()
                if url.isLocalFile() and os.path.isfile(url.toLocalFile())]

    def dragEnterEvent(self, event):
        if self._droppedFiles(event.mimeData()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        files = self._droppedFiles(event.mimeData())
        if not files:
            event.ignore()
            return
        event.acceptProposedAction()
        # let the drag finish before any (possibly modal) dialog opens
        qt.QTimer.singleShot(0, lambda: self._openDroppedFiles(files))

    def _openDroppedFiles(self, files):
        for filename in files:
            self.openDataFile(filename)

    # view actions
    def _setSourceVisible(self, visible=True):
        if visible:
            self.sourceFrame.show()
            self.sourceFrame.raise_()
        else:
            self.sourceFrame.hide()

    @staticmethod
    def _plotBackendModule():
        try:
            from PyMca5.PyMcaGraph.backends import MatplotlibBackend
        except Exception:
            return None
        return MatplotlibBackend

    def _setPlotTheme(self, theme):
        backend = self._plotBackendModule()
        if backend is not None:
            backend.setPlotTheme(theme)

    def _updateViewActions(self):
        self.actionToggleSource.setChecked(not self.sourceFrame.isHidden())
        self.actionFullScreen.setChecked(self.isFullScreen())
        backend = self._plotBackendModule()
        if backend is not None and self.plotThemeActions:
            self.plotThemeActions[backend.getPlotTheme()].setChecked(True)

    def _showMcaTab(self):
        self.mainTabWidget.setCurrentWidget(self.mcaWindow)

    def _showScanTab(self):
        self.mainTabWidget.setCurrentWidget(self.scanWindow)

    def _setFullScreen(self, checked):
        # not showNormal(): a maximized window has to be maximized afterwards
        if checked:
            self.setWindowState(self.windowState() | qt.Qt.WindowFullScreen)
        else:
            self.setWindowState(self.windowState() & ~qt.Qt.WindowFullScreen)

    # help
    def showQuickStart(self):
        PyMcaWelcome.QuickStartDialog(self).exec()

    def _shortcutSections(self):
        labels = {self.actionSaveAs: "Save the data of the current tab"}

        def entries(actions):
            result = []
            for action in actions:
                if action.shortcut().isEmpty():
                    continue
                label = labels.get(action) or \
                    action.text().replace("&", "").rstrip(u"\u2026")
                result.append((label, action.shortcut().toString(
                    qt.QKeySequence.NativeText)))
            return result

        return [
            ("File", entries([self.actionOpen, self.actionSaveAs,
                              self.actionPrint, self.actionLoadConfig,
                              self.actionSaveConfig, self.actionQuit])),
            ("View", entries([self.actionToggleSource, self.actionShowMca,
                              self.actionShowScan, self.actionFullScreen])),
            ("Tools", entries([action for _, action in self.toolActions])),
            ("Data sources", [("Reload the selected source", "F5")]),
            ("Help", entries([self.actionQuickStart])),
        ]

    def showShortcuts(self):
        PyMcaWelcome.ShortcutsDialog(self, self._shortcutSections()).exec()

    def _is2DSelection(self, ddict):
        if 'imageselection' in ddict:
            if ddict['imageselection']:
                return True
        if 'selection' in ddict:
            if ddict['selection'] is None:
                return False
            if 'selectiontype' in ddict['selection']:
                if ddict['selection']['selectiontype'] == '2D':
                    return True
        return False

    def _isScatterSelection(self, ddict):
        if 'imageselection' in ddict:
            if ddict['imageselection']:
                return False
        if 'selection' in ddict:
            if ddict['selection'] is None:
                return False
            if "x" in ddict['selection']:
                if hasattr(ddict['selection']['x'], "__len__"):
                    if len(ddict['selection']['x']) != 2:
                        return False
                    size0 = ddict['dataobject'].x[0].size
                    size1 = ddict['dataobject'].x[1].size
                    if size0 != size1:
                        return False
                    if hasattr(ddict['dataobject'], "y"):
                        if ddict['dataobject'].y:
                            if ddict['dataobject'].y[0].size != size0 * size1:
                                return False
                    if "PyMca5.PyMcaGui.pymca.SilxScatterWindow" in sys.modules:
                        if silx.version_info > (0, 10, 2):
                            return True
        return False

    def _is3DSelection(self, ddict):
        if self._is2DSelection(ddict):
            return False

        if 'selection' in ddict:
            if ddict['selection'] is None:
                return False
            if 'selectiontype' in ddict['selection']:
                if ddict['selection']['selectiontype'] == '3D':
                    return True

            if 'x' in ddict['selection']:
                if hasattr(ddict['selection']['x'], "__len__"):
                    if len(ddict['selection']['x']) > 1:
                        return True
        return False

    def _isStackSelection(self, ddict):
        if self._is2DSelection(ddict):
            return False
        if self._is3DSelection(ddict):
            return False
        if 'selection' in ddict:
            if ddict['selection'] is None:
                return False
            if 'selectiontype' in ddict['selection']:
                if ddict['selection']['selectiontype'] == 'STACK':
                    return True
        return False


    def dispatcherAddSelectionSlot(self, ddict):
        if self.__useTabWidget:
            if self.mainTabWidget.isHidden():
                #make sure it is visible in case of being closed
                self.mainTabWidget.show()

        try:
            self._dispatcherAddSelectionSlot(ddict)
        except Exception:
            if _logger.getEffectiveLevel() == logging.DEBUG:
                raise
            msg = qt.QMessageBox(self)
            msg.setIcon(qt.QMessageBox.Critical)
            msg.setText("Error: %s" % sys.exc_info()[1])
            msg.setInformativeText(str(sys.exc_info()[1]))
            msg.setDetailedText(traceback.format_exc())
            msg.exec()

    def _dispatcherAddSelectionSlot(self, dictOrList):
        # `debug` instead of `info` to avoid spam during `auto-refresh`
        _logger.debug("self._dispatcherAddSelectionSlot(ddict), ddict = %s",
                      dictOrList)
        if type(dictOrList) == type([]):
            ddict = dictOrList[0]
        else:
            ddict = dictOrList

        toadd = False
        if self._isScatterSelection(ddict):
            _logger.info("ScatterPlot selection")
            legend = ddict['legend']
            if legend not in self.imageWindowDict.keys():
                if OPENGL_DRIVERS_OK:
                    backend = "gl"
                else:
                    backend = "mpl"
                imageWindow = SilxScatterWindow.SilxScatterWindow(backend=backend)
                self.imageWindowDict[legend] = imageWindow
                self.imageWindowDict[legend].setPlotEnabled(True)
                if self.mainTabWidget.indexOf(self.imageWindowDict[legend]) < 0:
                    self.mainTabWidget.addTab(self.imageWindowDict[legend],
                                          legend)
                self.imageWindowDict[legend]._addSelection(ddict)
                self.mainTabWidget.setCurrentWidget(imageWindow)
                return
            if self.mainTabWidget.indexOf(self.imageWindowDict[legend]) < 0:
                self.mainTabWidget.addTab(self.imageWindowDict[legend],
                                          legend)
                #self.imageWindowDict[legend].setPlotEnabled(False)
                self.imageWindowDict[legend]._addSelection(ddict)
                self.mainTabWidget.setCurrentWidget(self.imageWindowDict\
                                                        [legend])
            else:
                self.imageWindowDict[legend]._addSelection(ddict)
            return
        elif self._is2DSelection(ddict):
            _logger.debug("2D selection")
            if self.imageWindowCorrelator is None:
                self.imageWindowCorrelator = RGBCorrelator.RGBCorrelator()
                #toadd = True
            title  = "ImageWindow RGB Correlator"
            self.imageWindowCorrelator.setWindowTitle(title)
            legend = ddict['legend']
            if legend not in self.imageWindowDict.keys():
                hkl = False
                try:
                    motor_mne = ddict['dataobject'].info['motor_mne'].split()
                    if ('phi' in motor_mne) and ('chi' in motor_mne):
                        if ('mu'  in motor_mne) and ('gam' in motor_mne) :
                           if 'del' in motor_mne:
                               #SIXC
                               hkl = True
                        if ('tth' in motor_mne) and ('th' in motor_mne):
                            #FOURC
                            hkl = True
                except Exception:
                    pass
                if hkl:
                    imageWindow = PyMcaHKLImageWindow.PyMcaHKLImageWindow(
                            name=legend,
                            correlator=self.imageWindowCorrelator,
                            scanwindow=self.scanWindow)
                else:
                    imageWindow = PyMcaImageWindow.PyMcaImageWindow(
                            name=legend,
                            correlator=self.imageWindowCorrelator,
                            scanwindow=self.scanWindow,
                            usesilx=None)
                self.imageWindowDict[legend] = imageWindow

                imageWindow.sigAddImageClicked.connect( \
                     self.imageWindowCorrelator.addImageSlot)
                imageWindow.sigRemoveImageClicked.connect( \
                     self.imageWindowCorrelator.removeImageSlot)
                imageWindow.sigReplaceImageClicked.connect( \
                     self.imageWindowCorrelator.replaceImageSlot)
                self.mainTabWidget.addTab(imageWindow, legend)
                if toadd:
                    self.mainTabWidget.addTab(self.imageWindowCorrelator,
                        "RGB Correlator")
                self.imageWindowDict[legend].setPlotEnabled(False)
                self.imageWindowDict[legend]._addSelection(ddict)
                self.mainTabWidget.setCurrentWidget(imageWindow)
                #self.imageWindowDict[legend].setPlotEnabled(True)
                return
            if self.mainTabWidget.indexOf(self.imageWindowDict[legend]) < 0:
                self.mainTabWidget.addTab(self.imageWindowDict[legend],
                                          legend)
                self.imageWindowDict[legend].setPlotEnabled(False)
                self.imageWindowDict[legend]._addSelection(ddict)
                self.mainTabWidget.setCurrentWidget(self.imageWindowDict\
                                                        [legend])
            else:
                self.imageWindowDict[legend]._addSelection(ddict)
        elif self._isStackSelection(ddict):
            _logger.info("Stack selection")
            legend = ddict['legend']
            widget = QStackWidget.QStackWidget()
            widget.notifyCloseEventToWidget(self)
            widget.setStack(ddict['dataobject'])
            widget.setWindowTitle(legend)
            widget.show()
            self._widgetDict[id(widget)] = widget
        else:
            # `debug` instead of `info` to avoid spam during `auto-refresh`
            if OBJECT3D or isSilxGLAvailable:
                if ddict['dataobject'].info['selectiontype'] == "1D":
                    _logger.debug("1D selection")
                    self.mcaWindow._addSelection(dictOrList)
                    self.scanWindow._addSelection(dictOrList)
                else:
                    _logger.debug("3D selection")
                    self.mainTabWidget.setCurrentWidget(self.glWindow)
                    self.glWindow._addSelection(dictOrList)
            else:
                _logger.debug("1D selection")
                self.mcaWindow._addSelection(dictOrList)
                self.scanWindow._addSelection(dictOrList)

    def dispatcherRemoveSelectionSlot(self, ddict):
        try:
            return self._dispatcherRemoveSelectionSlot(ddict)
        except Exception:
            msg = qt.QMessageBox(self)
            msg.setIcon(qt.QMessageBox.Critical)
            txt = "Error: %s" % sys.exc_info()[1]
            msg.setInformativeText(txt)
            msg.setDetailedText(traceback.format_exc())
            msg.exec()

    def _dispatcherRemoveSelectionSlot(self, dictOrList):
        _logger.debug("self.dispatcherRemoveSelectionSlot(ddict), ddict = %s", dictOrList)
        if type(dictOrList) == type([]):
            ddict = dictOrList[0]
        else:
            ddict = dictOrList
        if self._is2DSelection(ddict) or self._isScatterSelection(ddict):
            legend = ddict['legend']
            if legend in self.imageWindowDict.keys():
                index = self.mainTabWidget.indexOf(self.imageWindowDict[legend])
                if index >0:
                    self.imageWindowDict[legend].close()
                    self.imageWindowDict[legend].setParent(None)
                    self.mainTabWidget.removeTab(index)
                    self.imageWindowDict[legend]._removeSelection(ddict)
                    del self.imageWindowDict[legend]
        elif self._is3DSelection(ddict):
            self.glWindow._removeSelection(dictOrList)
        else:
            self.mcaWindow._removeSelection(dictOrList)
            self.scanWindow._removeSelection(dictOrList)

    def dispatcherReplaceSelectionSlot(self, ddict):
        try:
            return self._dispatcherReplaceSelectionSlot(ddict)
        except Exception:
            msg = qt.QMessageBox(self)
            msg.setIcon(qt.QMessageBox.Critical)
            txt = "Error: %s" % sys.exc_info()[1]
            msg.setInformativeText(txt)
            msg.setDetailedText(traceback.format_exc())
            msg.exec()

    def _dispatcherReplaceSelectionSlot(self, dictOrList):
        _logger.debug("self.dispatcherReplaceSelectionSlot(ddict), ddict = %s",
                      dictOrList)
        if type(dictOrList) == type([]):
            ddict = dictOrList[0]
        else:
            ddict = dictOrList
        if self._isScatterSelection(ddict) or self._is2DSelection(ddict):
            legend = ddict['legend']
            for key in list(self.imageWindowDict.keys()):
                index = self.mainTabWidget.indexOf(self.imageWindowDict[key])
                if key == legend:
                    continue
                if index >= 0:
                    self.imageWindowDict[key].close()
                    self.imageWindowDict[key].setParent(None)
                    self.mainTabWidget.removeTab(index)
                    self.imageWindowDict[key]._removeSelection(ddict)
                    del self.imageWindowDict[key]
            if legend in self.imageWindowDict.keys():
                self.imageWindowDict[legend].setPlotEnabled(False)
            self.dispatcherAddSelectionSlot(ddict)
            index = self.mainTabWidget.indexOf(self.imageWindowDict[legend])
            if index != self.mainTabWidget.currentIndex():
                self.mainTabWidget.setCurrentWidget(self.imageWindowDict[legend])
            if legend in self.imageWindowDict.keys():
                # force an update
                self.imageWindowDict[legend].setPlotEnabled(True)
                self.imageWindowDict[legend].setPlotEnabled(False)
        elif self._is3DSelection(ddict):
            self.glWindow._replaceSelection(dictOrList)
        else:
            self.mcaWindow._replaceSelection(dictOrList)
            self.scanWindow._replaceSelection(dictOrList)

    def dispatcherOtherSignalsSlot(self, dictOrList):
        _logger.debug("self.dispatcherOtherSignalsSlot(ddict), ddict = %s",
                      dictOrList)
        if type(dictOrList) == type([]):
            ddict = dictOrList[0]
        else:
            ddict = dictOrList
        if not self.__useTabWidget:
            return
        if ddict['event'] == "SelectionTypeChanged":
            if ddict['SelectionType'].upper() == "COUNTERS":
                self.mainTabWidget.setCurrentWidget(self.scanWindow)
                return
            for i in range(self.mainTabWidget.count()):
                if str(self.mainTabWidget.tabText(i)) == \
                                   ddict['SelectionType']:
                    self.mainTabWidget.setCurrentIndex(i)
            return
        if ddict['event'] == "SourceTypeChanged":
            pass
            return
        _logger.debug("Unhandled dict")

    def setConfig(self, configDict):
        if 'PyMca' in configDict:
            self.__configurePyMca(configDict['PyMca'])
        if 'ROI' in configDict:
            self.__configureRoi(configDict['ROI'])
        if 'Elements' in configDict:
            self.__configureElements(configDict['Elements'])
        if 'Fit' in configDict:
            self.__configureFit(configDict['Fit'])
        if 'ScanSimpleFit' in configDict:
            self.__configureScanSimpleFit(configDict['ScanSimpleFit'])
        if 'ScanCustomFit' in configDict:
            self.__configureScanCustomFit(configDict['ScanCustomFit'])

    def getConfig(self):
        d = {}
        d['PyMca']    = {}
        d['PyMca']['VERSION']   = __version__
        d['PyMca']['ConfigDir'] = self.configDir
        d['PyMca']['nativeFileDialogs'] = PyMcaDirs.nativeFileDialogs
        backend = self._plotBackendModule()
        if backend is not None:
            d['PyMca']['PlotTheme'] = backend.getPlotTheme()

        #geometry
        d['PyMca']['Geometry']  ={}
        r = self.geometry()
        d['PyMca']['Geometry']['MainWindow'] = [r.x(), r.y(), r.width(), r.height()]
        r = self.splitter.sizes()
        d['PyMca']['Geometry']['Splitter'] = r
        r = self.mcaWindow.geometry()
        d['PyMca']['Geometry']['McaWindow'] = [r.x(), r.y(), r.width(), r.height()]

        #sources
        d['PyMca']['Sources'] = {}
        d['PyMca']['Sources']['lastFileFilter'] = self.sourceWidget.sourceSelector.lastFileFilter
        for source in SOURCESLIST:
            d['PyMca'][source] = {}
            if (self.sourceWidget.sourceSelector.lastInputDir is not None) and \
               len(self.sourceWidget.sourceSelector.lastInputDir):
                d['PyMca'][source]['lastInputDir'] = self.sourceWidget.sourceSelector.lastInputDir
                try:
                    PyMcaDirs.inputDir = self.sourceWidget.sourceSelector.lastInputDir
                except ValueError:
                    pass
            else:
                d['PyMca'][source]['lastInputDir'] = "None"
            if source == "SpecFile":
                d['PyMca'][source]['SourceName'] = []
                for key in self.sourceWidget.sourceList:
                    if key.sourceType == source:
                        d['PyMca'][source]['SourceName'].append(key.sourceName)
            elif source == "EdfFile":
                d['PyMca'][source]['SourceName'] = []
                for key in self.sourceWidget.sourceList:
                    if key.sourceType == source:
                        d['PyMca'][source]['SourceName'].append(key.sourceName)
                    #if key == "EDF Stack":
                    #    d['PyMca'][source]['SourceName'].append(self.sourceWidget.selectorWidget[source]._edfstack)
                    #else:
                    #    d['PyMca'][source]['SourceName'].append(self.sourceWidget.selectorWidget[source].mapComboName[key])
            elif source == "HDF5":
                d['PyMca'][source]['SourceName'] = []
                for key in self.sourceWidget.sourceList:
                    if key.sourceType == source:
                        d['PyMca'][source]['SourceName'].append(key.sourceName)
            selectorWidget = self.sourceWidget.selectorWidget[source]
            if hasattr(selectorWidget,'setWidgetConfiguration'):
                d['PyMca'][source]['WidgetConfiguration'] = selectorWidget.getWidgetConfiguration()

            #d['PyMca'][source]['Selection'] = self.sourceWidget[source].getSelection()

        # McaWindow calibrations
        d["PyMca"]["McaWindow"] = {}
        d["PyMca"]["McaWindow"]["calibrations"] = self.mcaWindow.getCalibrations()

        #ROIs
        d['ROI'] = {}
        if self.mcaWindow.roiWidget is None:
            roilist = []
            roidict = {}
        else:
            roilist, roidict = self.mcaWindow.roiWidget.getROIListAndDict()
        d['ROI']['roilist'] = roilist
        d['ROI']['roidict'] = {}
        d['ROI']['roidict'].update(roidict)

        #fit related
        d['Elements'] = {}
        d['Elements']['Material'] = {}
        d['Elements']['Material'].update(ElementsInfo.Elements.Material)
        d['Fit'] = {}
        if self.mcaWindow.advancedfit.configDir is not None:
            d['Fit'] ['ConfigDir'] = self.mcaWindow.advancedfit.configDir * 1
        d['Fit'] ['Configuration'] = {}
        d['Fit'] ['Configuration'].update(self.mcaWindow.advancedfit.mcafit.configure())
        d['Fit'] ['Information'] = {}
        d['Fit'] ['Information'].update(self.mcaWindow.advancedfit.info)
        d['Fit'] ['LastFit'] = {}
        d['Fit'] ['LastFit']['hidden'] = self.mcaWindow.advancedfit.isHidden()
        d['Fit'] ['LastFit']['xdata0'] = self.mcaWindow.advancedfit.mcafit.xdata0
        d['Fit'] ['LastFit']['ydata0'] = self.mcaWindow.advancedfit.mcafit.ydata0
        d['Fit'] ['LastFit']['sigmay0']= self.mcaWindow.advancedfit.mcafit.sigmay0
        d['Fit'] ['LastFit']['fitdone']= self.mcaWindow.advancedfit._fitdone()
        #d['Fit'] ['LastFit']['fitdone']= 1
        #d['Fit'] ['LastFit']['xmin'] = self.mcaWindow.advancedfit.mcafit.sigma0
        #d['Fit'] ['LastFit']['xmax'] = self.mcaWindow.advancedfit.mcafit.sigma0

        #ScanFit related
        d['ScanSimpleFit'] = {}
        d['ScanSimpleFit']['Configuration'] = {}

        try:
            d['ScanSimpleFit']['Configuration'].update(
                self.scanWindow.scanFit.getConfiguration())
        except Exception:
            if _logger.getEffectiveLevel() == logging.DEBUG:
                raise
            _logger.warning("Error getting ScanFit configuration")
        return d

    def saveConfig(self, config, filename = None):
        d = ConfigDict.ConfigDict()
        d.update(config)
        if filename is None:
            filename = PyMca5.getDefaultSettingsFile()
        d.write(filename)

    def __configurePyMca(self, ddict):
        savedVersion = ddict.get("VERSION", '4.7.2')
        if 'ConfigDir' in ddict:
            self.configDir = ddict['ConfigDir']
        backend = self._plotBackendModule()
        if backend is not None and ddict.get('PlotTheme') in ("auto", "light", "dark"):
            backend.setPlotTheme(ddict['PlotTheme'])

        if 'Geometry' in ddict:
            r = qt.QRect(*ddict['Geometry']['MainWindow'])
            self.setGeometry(r)
            key = 'Splitter'
            if key in ddict['Geometry'].keys():
                self.splitter.setSizes(ddict['Geometry'][key])
            key = 'McaWindow'
            if key in ddict['Geometry'].keys():
                r = qt.QRect(*ddict['Geometry']['McaWindow'])
                self.mcaWindow.setGeometry(r)
            if hasattr(self.mcaWindow, "graph"):
                # this was the way of working of 4.x.x versions
                key = 'McaGraph'
                if key in ddict['Geometry'].keys():
                    r = qt.QRect(*ddict['Geometry']['McaGraph'])
                    self.mcaWindow.graph.setGeometry(r)
            self.show()
            qApp = qt.QApplication.instance()
            qApp.processEvents()
            qApp.postEvent(self, qt.QResizeEvent(qt.QSize(ddict['Geometry']['MainWindow'][2]+1,
                                                          ddict['Geometry']['MainWindow'][3]+1),
                                                 qt.QSize(ddict['Geometry']['MainWindow'][2],
                                                          ddict['Geometry']['MainWindow'][3])))
            self.mcaWindow.showMaximized()

        native = ddict.get('nativeFileDialogs', True)
        if native in ["False", "0", 0]:
            native = False
        else:
            native = True
        PyMcaDirs.nativeFileDialogs = native

        if 'Sources' in ddict:
            if 'lastFileFilter' in ddict['Sources']:
                self.sourceWidget.sourceSelector.lastFileFilter = ddict['Sources']['lastFileFilter']
        for source in SOURCESLIST:
            if source in ddict:
                if 'lastInputDir' in ddict[source]:
                    if ddict[source] ['lastInputDir'] not in ["None", []]:
                        self.sourceWidget.sourceSelector.lastInputDir =  ddict[source] ['lastInputDir']
                        try:
                            PyMcaDirs.inputDir = ddict[source] ['lastInputDir']
                        except ValueError:
                            _logger.info("Cannot open directory <%s>" % ddict[source] ['lastInputDir'])
                            pass
                if 'SourceName' in ddict[source]:
                    if type(ddict[source]['SourceName']) != type([]):
                        ddict[source]['SourceName'] = [ddict[source]['SourceName'] * 1]
                    for SourceName0 in ddict[source]['SourceName']:
                        if type(SourceName0) == type([]):
                            SourceName = SourceName0[0]
                        else:
                            SourceName = SourceName0
                        if len(SourceName):
                            try:
                                if not os.path.exists(SourceName):
                                    continue
                                self.sourceWidget.sourceSelector.openFile(SourceName, justloaded =1)
                                continue
                            except Exception:
                                msg = qt.QMessageBox(self)
                                msg.setIcon(qt.QMessageBox.Critical)
                                txt = "Error: %s\n opening file %s" % (sys.exc_info()[1],SourceName )
                                msg.setInformativeText(txt)
                                msg.setDetailedText(traceback.format_exc())
                                msg.exec()

                if 'WidgetConfiguration' in ddict[source]:
                    selectorWidget = self.sourceWidget.selectorWidget[source]
                    if hasattr(selectorWidget,'setWidgetConfiguration'):
                        try:
                            selectorWidget.setWidgetConfiguration(ddict[source]['WidgetConfiguration'])
                        except Exception:
                            msg = qt.QMessageBox(self)
                            msg.setIcon(qt.QMessageBox.Critical)
                            txt = "Error: %s\n configuring %s widget" % (sys.exc_info()[1], source )
                            msg.setInformativeText(txt)
                            msg.setDetailedText(traceback.format_exc())
                            msg.exec()
        if "McaWindow" in ddict:
            self.mcaWindow.setCalibrations(ddict["McaWindow"]["calibrations"])

    def __configureRoi(self, ddict):
        if 'roidict' in ddict:
            if 'roilist' in ddict:
                roilist = ddict['roilist']
                if type(roilist) != type([]):
                    roilist=[roilist]
                roidict = ddict['roidict']
                if self.mcaWindow.roiWidget is None:
                    self.mcaWindow.showRoiWidget(qt.Qt.BottomDockWidgetArea)
                self.mcaWindow.roiWidget.fillFromROIDict(roilist=roilist,
                                                         roidict=roidict)

    def __configureElements(self, ddict):
        if 'Material' in ddict:
            ElementsInfo.Elements.Material.update(ddict['Material'])

    def __configureFit(self, d):
        if 'Configuration' in d:
            self.mcaWindow.advancedfit.configure(d['Configuration'])
            if not self.mcaWindow.advancedfit.isHidden():
                self.mcaWindow.advancedfit._updateTop()
        if 'ConfigDir' in d:
            self.mcaWindow.advancedfit.configDir = d['ConfigDir'] * 1
        if False and ('LastFit' in d):
            if (d['LastFit']['ydata0'] != None) and \
               (d['LastFit']['ydata0'] != 'None'):
                self.mcaWindow.advancedfit.setdata(x=d['LastFit']['xdata0'],
                                                   y=d['LastFit']['ydata0'],
                                              sigmay=d['LastFit']['sigmay0'],
                                              **d['Information'])
                if d['LastFit']['hidden'] == 'False':
                    self.mcaWindow.advancedfit.show()
                    self.mcaWindow.advancedfit.raise_()
                    if d['LastFit']['fitdone']:
                        try:
                            self.mcaWindow.advancedfit.fit()
                        except Exception:
                            pass
                else:
                    print("hidden")

    def __configureFit(self, d):
        if 'Configuration' in d:
            self.mcaWindow.advancedfit.mcafit.configure(d['Configuration'])
            if not self.mcaWindow.advancedfit.isHidden():
                self.mcaWindow.advancedfit._updateTop()
        if 'ConfigDir' in d:
            self.mcaWindow.advancedfit.configDir = d['ConfigDir'] * 1
        if False and ('LastFit' in d):
            if (d['LastFit']['ydata0'] != None) and \
               (d['LastFit']['ydata0'] != 'None'):
                self.mcaWindow.advancedfit.setdata(x=d['LastFit']['xdata0'],
                                                   y=d['LastFit']['ydata0'],
                                              sigmay=d['LastFit']['sigmay0'],
                                              **d['Information'])
                if d['LastFit']['hidden'] == 'False':
                    self.mcaWindow.advancedfit.show()
                    self.mcaWindow.advancedfit.raise_()
                    if d['LastFit']['fitdone']:
                        try:
                            self.mcaWindow.advancedfit.fit()
                        except Exception:
                            pass
                else:
                    _logger.info("hidden")

    def __configureScanCustomFit(self, ddict):
        pass

    def __configureScanSimpleFit(self, ddict):
        if 'Configuration' in ddict:
            self.scanWindow.scanFit.setConfiguration(ddict['Configuration'])

    def _newAction(self, text, slot, shortcut=None, tip=None, iconName=None,
                   iconText=None, checkable=False):
        """Create an action with a tooltip that also teaches its shortcut."""
        action = qt.QAction(QString(text), self)
        if iconName is not None:
            action.setIcon(self.Icons[iconName])
        if iconText is not None:
            action.setIconText(iconText)
        tooltip = tip or text.replace("&", "").rstrip(u"\u2026")
        if shortcut:
            keys = qt.QKeySequence(shortcut)
            action.setShortcut(keys)
            tooltip += " (%s)" % keys.toString(qt.QKeySequence.NativeText)
        action.setToolTip(tooltip)
        if tip:
            action.setStatusTip(tip)
        if checkable:
            action.setCheckable(True)
            action.triggered.connect(lambda checked=False, f=slot: f(checked))
        else:
            action.triggered.connect(lambda checked=False, f=slot: f())
        return action

    def _createActions(self):
        new = self._newAction
        self.actionOpen = new(
            "&Open Data File\u2026", self.onOpen, "Ctrl+O",
            "Choose a data file to plot", "fileopen", "Open")
        self.actionOpenLive = new(
            "Open &Live Data Source\u2026", self.onOpenLive, None,
            "Connect to a running SPEC or BLISS session")
        self.actionSaveAs = new(
            "&Save\u2026", self.onSaveAs, "Ctrl+S",
            "Save the data shown in the current tab", "filesave", "Save")
        self.actionLoadConfig = new(
            "Lo&ad Configuration\u2026", self.openSource, "Ctrl+Shift+O",
            "Load fit and display settings from an .ini file")
        self.actionSaveConfig = new(
            "Save &Configuration As\u2026", self._onSaveAs, "Ctrl+Shift+S",
            "Save the current fit and display settings to an .ini file")
        self.actionSave = new(
            "Save Settings as &Default\u2026", self.onSave, None,
            "Use the current settings every time PyMca starts")
        self.actionPurge = new(
            "&Reset Saved Default Settings\u2026", self.onPurge, None,
            "Go back to the built-in settings on the next start")
        self.actionPrint = new(
            "&Print\u2026", self.onPrint, "Ctrl+P",
            "Print the plot of the current tab", "fileprint", "Print")
        self.actionQuit = new(
            "&Quit", qt.QApplication.instance().closeAllWindows, "Ctrl+Q",
            "Close PyMca")
        self.exampleActions = []
        for label, key in PyMcaWelcome.WelcomeWidget.EXAMPLES:
            self.exampleActions.append(new(
                label, lambda k=key: self.loadTrainingData(k), None,
                "Load the bundled example \u201c%s\u201d" % label))

        self.actionToggleSource = new(
            "&Data Sources Panel", self._setSourceVisible, "Ctrl+B",
            "Show or hide the list of open files and their content",
            None, "Data Sources", checkable=True)
        self.actionToggleSource.setChecked(True)
        self.actionShowMca = new(
            "&MCA Spectra", self._showMcaTab, "Ctrl+1",
            "Go to the MCA spectra tab")
        self.actionShowScan = new(
            "S&cans", self._showScanTab, "Ctrl+2",
            "Go to the scans tab")
        self.actionFullScreen = new(
            "&Full Screen", self._setFullScreen, "F11",
            "Use the whole screen", checkable=True)
        self.plotThemeActions = {}
        self.plotThemeGroup = qt.QActionGroup(self)
        if self._plotBackendModule() is not None:
            for theme, text, tip in (
                    ("auto", "&Match Application Colors",
                     "Dark plots with a dark theme, light plots otherwise"),
                    ("light", "&Light", "Always dark curves on white"),
                    ("dark", "&Dark", "Always light curves on dark")):
                action = new(text, lambda checked, t=theme: self._setPlotTheme(t),
                             None, tip, checkable=True)
                self.plotThemeGroup.addAction(action)
                self.plotThemeActions[theme] = action

        self.toolActions = []
        def tool(text, slot, section, shortcut=None, tip=None, iconText=None):
            action = new(text, slot, shortcut, tip, None, iconText)
            self.toolActions.append((section, action))
            return action
        self.actionIdentifyPeaks = tool(
            "&Identify Peaks\u2026", self.__peakIdentifier,
            "Spectrum Analysis", "Ctrl+I",
            "Find which elements and lines match an energy", "Identify Peaks")
        self.actionElementsInfo = tool(
            "&Elements Info\u2026", self.__elementsInfo,
            "Spectrum Analysis", "Ctrl+E",
            "Look up emission lines and edges of any element", "Elements Info")
        tool("Material &Transmission\u2026", self.__attTool,
             "Spectrum Analysis", None,
             "Compute X-ray attenuation and transmission of materials")
        self.actionBatchFitting = tool(
            "&Batch Fitting\u2026", self.__batchFitting,
            "Batch Processing", None,
            "Fit many spectra with the same configuration", "Batch Fitting")
        tool("Convert MCA to &EDF\u2026", self.__mca2EdfConversion,
             "Batch Processing", None,
             "Convert spectra to EDF images")
        tool("&RGB Correlator\u2026", self.__rgbCorrelator,
             "Imaging", None, "Compare images as colour channels")
        if STACK:
            tool("R&OI Imaging\u2026", self.__roiImaging,
                 "Imaging", None, "Build element maps from a stack of spectra")
        if XIA_CORRECT:
            tool("&XIA Correct\u2026", self.__xiaCorrect,
                 "Specialized", None, "Correct XIA acquisition files")
        if XRFMC_FLAG:
            tool("XMI-MSIM &PyMca\u2026", self._xrfmcPyMca,
                 "Specialized", None, "Monte Carlo simulation of XRF spectra")
        if SUMRULES_FLAG:
            tool("&Sum Rules Tool\u2026", self._sumRules,
                 "Specialized", None, "Sum rules analysis of XMCD spectra")
        if TOMOGUI_FLAG:
            tool("Tomography Reconstruction\u2026", self.__tomoRecons,
                 "Specialized", None, "Reconstruct tomographic data")

        self.actionQuickStart = new(
            "&Getting Started", self.showQuickStart, "F1",
            "A short guide to opening, plotting and fitting data")
        self.actionShortcuts = new(
            "&Keyboard Shortcuts\u2026", self.showShortcuts, None,
            "List the keyboard shortcuts")

    def initMenuBar(self):
        self._createActions()
        menubar = self.menuBar()
        if self.options["MenuFile"]:
            self.menuFile = qt.QMenu(menubar)
            self.menuFile.setTitle("&File")
            self.menuFile.addAction(self.actionOpen)
            if sys.platform != "win32":
                self.menuFile.addAction(self.actionOpenLive)
            self.menuExamples = self.menuFile.addMenu("Load &Example Data")
            for action in self.exampleActions:
                self.menuExamples.addAction(action)
            self.menuFile.addSeparator()
            self.menuFile.addAction(self.actionSaveAs)
            self.menuFile.addAction(self.actionPrint)
            self.menuFile.addSeparator()
            self.menuFile.addAction(self.actionLoadConfig)
            self.menuFile.addAction(self.actionSaveConfig)
            self.menuFile.addAction(self.actionSave)
            self.menuFile.addAction(self.actionPurge)
            self.menuFile.addSeparator()
            self.menuFile.addAction(self.actionQuit)
            self.menuFile.aboutToShow.connect(self._updateSaveAction)
            menubar.addMenu(self.menuFile)
            self.onInitMenuBar(menubar)

            self.menuView = qt.QMenu(menubar)
            self.menuView.setTitle("&View")
            self.menuView.addAction(self.actionToggleSource)
            self.menuView.addSeparator()
            self.menuView.addAction(self.actionShowMca)
            self.menuView.addAction(self.actionShowScan)
            self.menuView.addSeparator()
            self.menuView.addAction(self.actionFullScreen)
            if self.plotThemeActions:
                self.menuPlotTheme = self.menuView.addMenu("&Plot Background")
                for theme in ("auto", "light", "dark"):
                    self.menuPlotTheme.addAction(self.plotThemeActions[theme])
            self.menuView.aboutToShow.connect(self._updateViewActions)
            menubar.addMenu(self.menuView)

        if self.options["MenuTools"]:
            self.menuTools= qt.QMenu(menubar)
            self.menuTools.setTitle("&Tools")
            section = None
            for toolSection, action in self.toolActions:
                if toolSection != section:
                    section = toolSection
                    self.menuTools.addSection(section)
                self.menuTools.addAction(action)
            menubar.addMenu(self.menuTools)

        if self.options["MenuWindow"]:
            self.menuWindow= qt.QMenu()
            #self.menuWindow.setCheckable(1)
            self.menuWindow.aboutToShow[()].connect(self.menuWindowAboutToShow)
            self.menuWindow.setTitle("&Window")
            menubar.addMenu(self.menuWindow)

        if self.options["MenuHelp"]:
            self.menuHelp= qt.QMenu(self)
            self.menuHelp.addAction(self.actionQuickStart)
            self.menuHelp.addAction(self.actionShortcuts)
            self.menuHelp.addSeparator()
            self.menuHelp.addAction("MCA &HOWTO", self.onMcaHowto)
            self.menuHelp.addAction("&Data Display HOWTO", self.onDisplayHowto)
            self.menuHelp.addAction("&Menu Reference", self.onMenuHelp)
            self.menuHelp.addAction("&Online Documentation",
                                    self.onWebDocumentation)
            self.menuHelp.addSeparator()
            self.menuHelp.addAction("What\u2019s &New", self.onChanges)
            self.menuHelp.addAction("&About PyMca", self.onAbout)
            self.menuHelp.addAction("About &Qt",self.onAboutQt)
            self.menuHelp.setTitle("&Help")
            menubar.addMenu(self.menuHelp)
            self.menuBrowser    = None
            self.displayBrowser = None
            self.mcaBrowser     = None

    def initToolBar(self):
        if self.options["FileToolBar"]:
            self.fileToolBar = self.addToolBar("File")
            self.fileToolBar.setObjectName("fileToolBar")
            self.fileToolBar.setMovable(False)
            self.fileToolBar.setToolButtonStyle(qt.Qt.ToolButtonTextBesideIcon)
            self.fileToolBar.addAction(self.actionOpen)
            self.fileToolBar.addAction(self.actionSaveAs)
            self.fileToolBar.addAction(self.actionPrint)
            self.fileToolBar.addSeparator()
            self.fileToolBar.addAction(self.actionToggleSource)
            self.fileToolBar.addSeparator()
            self.fileToolBar.addAction(self.actionIdentifyPeaks)
            self.fileToolBar.addAction(self.actionElementsInfo)
            self.fileToolBar.addAction(self.actionBatchFitting)
        self.onInitToolBar()

    def initSourceBrowser(self):
        self.sourceFrame     = qt.QWidget(self.splitter)
        self.splitter.insertWidget(0, self.sourceFrame)
        self.sourceFrame.setWindowTitle("Data Sources")
        self.sourceFrame.setWindowIcon(self.windowIcon())
        self.sourceFrame.setMinimumWidth(390)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.sourceFrameLayout = qt.QVBoxLayout(self.sourceFrame)
        self.sourceFrameLayout.setContentsMargins(0, 0, 0, 0)
        self.sourceFrameLayout.setSpacing(0)

        header = PanelHeader(self.sourceFrame)
        header.setObjectName("pymcaPanelHeader")
        layout1 = qt.QHBoxLayout(header)
        layout1.setContentsMargins(8, 3, 3, 3)
        layout1.setSpacing(2)
        title = qt.QLabel("Data Sources", header)
        title.setObjectName("pymcaPanelTitle")
        layout1.addWidget(title, 1)
        self.floatButton = self._panelButton(
            header, "window_new", "Detach into a separate window",
            "Detach data sources panel")
        self.closeButton = self._panelButton(
            header, "close", "Hide the data sources panel (Ctrl+B)",
            "Hide data sources panel")
        layout1.addWidget(self.floatButton)
        layout1.addWidget(self.closeButton)
        self.sourceHeader = header
        self.sourceFrameLayout.addWidget(header)

        #connections
        header.sigLineDoubleClickEvent.connect(self.sourceReparent)
        self.floatButton.clicked.connect(self.sourceReparent)
        self.closeButton.clicked.connect(self.toggleSource)

    def _panelButton(self, parent, iconName, tip, accessibleName):
        button = qt.QToolButton(parent)
        button.setObjectName("pymcaPanelButton")
        button.setIcon(self.Icons[iconName])
        button.setToolTip(tip)
        button.setAccessibleName(accessibleName)
        button.setAutoRaise(True)
        return button

    def sourceReparent(self,ddict = None):
        if self.sourceFrame.parent() is not None:
            self.sourceFrame.setParent(None)
            self.sourceFrame.move(self.cursor().pos())
            self.sourceFrame.show()
        else:
            try:
                self.splitter.insertWidget(0, self.sourceFrame)
            except Exception:
                self.sourceFrame.setParent(self.splitter)

    def initSource(self):
        self.sourceWidget = QDispatcher.QDispatcher(self.sourceFrame)
        self.sourceFrameLayout.addWidget(self.sourceWidget)

    def _startupSelection(self, source, selection):
        self.sourceWidget.sourceSelector.openSource(source)
        if selection is None:
            return

        if len(selection) >= 8:
            if selection[0:8] == "MCA_DATA":
                ddict= {}
                ddict['event'] = "addSelection"
                ddict['SourceName'] = source
                ddict['Key'] = selection
                ddict["selection"] = {'cols': {'y': [1], 'x': [0]}}
                ddict["legend"] = ddict['SourceName'] + ' %s.c.1' %selection
                ddict["SourceType"] =  'SPS'
                self.sourceWidget._addSelectionSlot([ddict])
                self.mcaWindow.controlWidget.calbox.setCurrentIndex(2)
                self.mcaWindow.calibration = self.mcaWindow.calboxoptions[2]
                self.mcaWindow.controlWidget._calboxactivated("Internal")
        else:
            return
        """
        elif selection == "XIA_DATA":
            ddict= {}
            ddict['event'] = "addSelection"
            ddict['SourceName'] = "armando5"
            ddict['Key'] = selection
            ddict["selection"] = {'rows': {'y': [1], 'x': [0]}}
            ddict["legend"] = ddict['SourceName'] + ' XIA_DATA.c.1'
            ddict["SourceType"] =  'SPS'
            self.sourceWidget._addSelectionSlot([ddict])
        """

    def fontdialog(self):
        fontd = qt.QFontDialog.getFont(self)
        if fontd[1]:
            qApp = qt.QApplication.instance()
            qApp.setFont(fontd[0],1)


    def toggleSource(self, *args, **kw):
        _logger.debug("toggleSource called")
        if self.sourceFrame.isHidden():
            self.sourceFrame.show()
            self.sourceFrame.raise_()
        else:
            self.sourceFrame.hide()

    def __elementsInfo(self):
        if self.elementsInfo is None:
            self.elementsInfo=ElementsInfo.ElementsInfo(None,"Elements Info")
        if self.elementsInfo.isHidden():
           self.elementsInfo.show()
        self.elementsInfo.raise_()

    def __attTool(self):
        if self.attenuationTool is None:
            self.attenuationTool = MaterialEditor.MaterialEditor(toolmode=True)
        if self.attenuationTool.isHidden():
            self.attenuationTool.show()
        self.attenuationTool.raise_()

    def __peakIdentifier(self):
        if self.identifier is None:
            self.identifier=PeakIdentifier.PeakIdentifier(energy=5.9,
                                useviewer=1)
            self.identifier.mySlot()
        if self.identifier.isHidden():
            self.identifier.show()
        self.identifier.raise_()

    def __batchFitting(self):
        if self.__batch is None:
            self.__batch = PyMcaBatch.McaBatchGUI(fl=0,actions=1)
        if self.__batch.isHidden():
            self.__batch.show()
        self.__batch.raise_()

    def __mca2EdfConversion(self):
        if self.__mca2Edf is None:
            self.__mca2Edf = Mca2Edf.Mca2EdfGUI(fl=0,actions=1)
        if self.__mca2Edf.isHidden():
            self.__mca2Edf.show()
        self.__mca2Edf.raise_()

    def __fit2SpecConversion(self):
        from PyMca5.PyMcaGui.pymca import Fit2Spec

        if self.__fit2Spec is None:
            self.__fit2Spec = Fit2Spec.Fit2SpecGUI(fl=0,actions=1)
        if self.__fit2Spec.isHidden():
            self.__fit2Spec.show()
        self.__fit2Spec.raise_()

    def __rgbCorrelator(self):
        if self.__correlator is None:
            self.__correlator = []
        fileTypeList = [
            "HDF5 Files *.h5 *.nxs *.hdf *.hdf5",
            "ASCII Files *dat",
            "EDF Files *edf",
            "EDF Files *ccd",
            "CSV Files *csv",
            "TIFF Files *tiff *tif",
            "TextImage Files *txt",
            "All Files *",
        ]
        message = "Open ONE Batch result .dat file or SEVERAL EDF files"
        filelist = self.__getStackOfFiles(fileTypeList, message)
        if filelist:
            filelist.sort()
            self.sourceWidget.sourceSelector.lastInputDir = os.path.dirname(filelist[0])
            PyMcaDirs.inputDir = os.path.dirname(filelist[0])
        self.__correlator.append(PyMcaPostBatch.PyMcaPostBatch())
        for correlator in self.__correlator:
            if correlator.isHidden():
                correlator.show()
            correlator.raise_()
        self.__correlator[-1].sigRGBCorrelatorSignal.connect( \
                self._deleteCorrelator)
        if filelist:
            correlator.addFileList(filelist)

    def __sumRules(self):
        if self.__correlator is None:
            self.__correlator = []

    def __tomoRecons(self):
        if self.__reconsWidget is None:
            try:
                from tomogui.gui.ProjectWidget \
                     import ProjectWindow as TomoguiProjectWindow
            except ImportError:
                msg = qt.QMessageBox(self)
                msg.setIcon(qt.QMessageBox.Critical)
                txt = "This functionality requires tomogui, silx and FreeART"
                msg.setInformativeText(txt)
                msg.setDetailedText(traceback.format_exc())
                msg.exec()
                return
            self.__reconsWidget = TomoguiProjectWindow()
        if self.__reconsWidget.isHidden():
            self.__reconsWidget.show()
        self.__reconsWidget.raise_()

    def _deleteCorrelator(self, ddict):
        n = len(self.__correlator)
        if ddict['event'] == "RGBCorrelatorClosed":
            for i in range(n):
                if id(self.__correlator[i]) == ddict["id"]:
                    self.__correlator[i].deleteLater()
                    del self.__correlator[i]
                    break

    def __getStackOfFiles(self, typelist, message="", getfilter=False):
        wdir = PyMcaDirs.inputDir
        fileTypeList = typelist
        filterused = None
        #windows cannot handle thousands of files in a file dialog force Qt dialogs
        output = PyMcaFileDialogs.getFileList(self, filetypelist=typelist, message=message, currentdir=wdir,
                                        mode="OPEN", getfilter=getfilter, single=False, currentfilter=None, native=False)
        if getfilter:
            return output[0], output[1]
        else:
            return output

    def __roiImaging(self):
        if self.__imagingTool is None:
            rgbWidget = None
            try:
                widget = QStackWidget.QStackWidget(mcawidget=self.mcaWindow,
                                                   rgbwidget=rgbWidget,
                                                   primary=True)
                widget.notifyCloseEventToWidget(self)
                self.__imagingTool = id(widget)
                self._widgetDict[self.__imagingTool] = widget
                #w = StackSelector.StackSelector(self)
                #stack = w.getStack()
                widget.loadStack()
                widget.show()
            except IOError:
                widget = None
                del self._widgetDict[self.__imagingTool]
                self.__imagingTool = None
                msg = qt.QMessageBox(self)
                msg.setIcon(qt.QMessageBox.Critical)
                txt = "Input Output Error: %s" % (sys.exc_info()[1])
                msg.setInformativeText(txt)
                msg.setDetailedText(traceback.format_exc())
                msg.exec()
                return
            except Exception:
                widget = None
                del self._widgetDict[self.__imagingTool]
                self.__imagingTool = None
                msg = qt.QMessageBox(self)
                msg.setIcon(qt.QMessageBox.Critical)
                txt = "Error info = %s" % (sys.exc_info()[1])
                msg.setInformativeText(txt)
                msg.setDetailedText(traceback.format_exc())
                msg.exec()
                return
        else:
            widget = self._widgetDict[self.__imagingTool]
            if widget.isHidden():
                widget.show()
            widget.raise_()


    def customEvent(self, event):
        if hasattr(event, 'dict'):
            ddict = event.dict
            if 'event' in ddict:
                if ddict['event'] == "closeEventSignal":
                    if ddict['id'] in self._widgetDict:
                        if ddict['id'] == self.__imagingTool:
                            self.__imagingTool = None
                        del self._widgetDict[ddict['id']]

    def closeEvent(self, event):
        if __name__ == "__main__":
            app = qt.QApplication.instance()
            allWidgets = app.allWidgets()
            for widget in allWidgets:
                try:
                    # we cannot afford to crash here
                    if id(widget) != id(self):
                        if widget.parent() is None:
                            widget.close()
                except Exception:
                    _logger.debug("Error closing widget")
            from PyMca5.PyMcaGui.plotting import PyMcaPrintPreview
            PyMcaPrintPreview.resetSingletonPrintPreview()
        return PyMcaMdi.PyMcaMdi.closeEvent(self, event)

    def __xiaCorrect(self):
        qApp = qt.QApplication.instance()
        XiaCorrect.mainGUI(qApp)

    def _xrfmcPyMca(self):
        if self._xrfmcTool is None:
            self._xrfmcTool = XRFMCPyMca.XRFMCPyMca()
        self._xrfmcTool.show()
        self._xrfmcTool.raise_()

    def _sumRules(self):
        if self._sumRulesTool is None:
            self._sumRulesTool = SumRulesTool.SumRulesWindow()
        self._sumRulesTool.show()
        self._sumRulesTool.raise_()

    def onOpen(self):
        self.sourceWidget.sourceSelector._openFileSlot()

    def onOpenLive(self):
        self.sourceWidget.sourceSelector.openBlissOrSpec()

    def openDataFile(self, filename):
        """Open a file as a data source, reporting failures in a dialog."""
        try:
            self.sourceWidget.sourceSelector.openSource(filename)
        except Exception:
            PyMcaWelcome.showOpenError(self, os.path.basename(filename),
                                       sys.exc_info()[1], traceback.format_exc())
            return False
        # a file that exists but cannot be read is reported by the dispatcher,
        # that also removes it from the list of sources
        sources = self.sourceWidget.sourceSelector.mapCombo.values()
        return filename in sources or [filename] in sources

    def onSave(self):
        filename = PyMca5.getDefaultSettingsFile()
        msg = qt.QMessageBox(self)
        msg.setIcon(qt.QMessageBox.Question)
        msg.setWindowTitle("Save Default Settings")
        msg.setText("Save the current configuration as the default "
                    "settings to be used on the next launches?")
        msg.setInformativeText("File: %s" % filename)
        msg.setStandardButtons(qt.QMessageBox.Yes | qt.QMessageBox.No)
        msg.setDefaultButton(qt.QMessageBox.Yes)
        if msg.exec() != qt.QMessageBox.Yes:
            return
        self._saveAs(filename)
        self.statusBar().showMessage("Default settings saved to %s" % filename, 8000)

    def onPurge(self):
        filename = PyMca5.getDefaultSettingsFile()
        msg = qt.QMessageBox(self)
        msg.setIcon(qt.QMessageBox.Warning)
        msg.setWindowTitle("Purge Default Settings")
        msg.setText("Remove the saved default settings? PyMca will start "
                    "with the built-in defaults on the next launches.")
        msg.setInformativeText("File: %s" % filename)
        msg.setStandardButtons(qt.QMessageBox.Yes | qt.QMessageBox.No)
        msg.setDefaultButton(qt.QMessageBox.No)
        if msg.exec() != qt.QMessageBox.Yes:
            return
        if not os.path.exists(filename):
            msg = qt.QMessageBox(self)
            msg.setIcon(qt.QMessageBox.Information)
            msg.setWindowTitle("Purge Default Settings")
            msg.setText("There are no default settings to remove.")
            msg.exec()
            return
        try:
            os.remove(filename)
        except Exception as e:
            msg = qt.QMessageBox(self)
            msg.setIcon(qt.QMessageBox.Critical)
            msg.setWindowTitle("Purge Default Settings")
            msg.setText("Error removing default settings: %s" % e)
            msg.exec()

    def _saveTarget(self):
        """Return ``(menu text, callback)`` for the current tab, or None."""
        index = self.mainTabWidget.currentIndex()
        text  = str(self.mainTabWidget.tabText(index))
        if text.upper() == 'MCA':
            return "Save Active &Spectrum\u2026", self.mcaWindow._saveIconSignal
        elif text.upper() == 'SCAN':
            return "Save Active &Scan\u2026", self.scanWindow._saveIconSignal
        elif text in self.imageWindowDict.keys():
            return ("Save Active &Image\u2026",
                    self.imageWindowDict[text].graphWidget._saveIconSignal)
        return None

    def _updateSaveAction(self, *args):
        target = self._saveTarget()
        if target is None:
            self.actionSaveAs.setText("&Save\u2026")
            self.actionSaveAs.setEnabled(False)
            self.actionSaveAs.setStatusTip("There is nothing to save in this tab")
        else:
            self.actionSaveAs.setText(target[0])
            self.actionSaveAs.setEnabled(True)
            self.actionSaveAs.setStatusTip("Save the data shown in the current tab")

    def onSaveAs(self):
        target = self._saveTarget()
        if target is None:
            self.statusBar().showMessage("There is nothing to save in this tab.", 5000)
            return
        target[1]()

    def _onSaveAs(self):
        cwd = os.getcwd()
        if os.path.exists(self.configDir):
            cwd = self.configDir

        outputFile = PyMcaFileDialogs.getFileList(self, filetypelist=['PyMca (*.ini)'],
                                                message="Provide output file",
                                                currentdir=cwd, mode="SAVE",
                                                getfilter=False, single=False,
                                                currentfilter=None, native=None)
        if not len(outputFile):
            return
        extension = ".ini"
        outputFile = outputFile[0]
        try:
            outputDir  = os.path.dirname(outputFile)
        except Exception:
            outputDir  = "."
        try:
            outputFile = os.path.basename(outputFile)
        except Exception:
            outputFile  = "PyMca.ini"

        #always overwrite for the time being
        if len(outputFile) < len(extension[:]):
            outputFile += extension[:]
        elif outputFile[-4:] != extension[:]:
            outputFile += extension[:]
        filename = os.path.join(outputDir, outputFile)
        if os.path.exists(filename):
            try:
                os.remove(filename)
            except IOError:
                msg = qt.QMessageBox(self)
                msg.setIcon(qt.QMessageBox.Critical)
                txt = "Input Output Error: %s" % (sys.exc_info()[1])
                msg.setInformativeText(txt)
                msg.setDetailedText(traceback.format_exc())
                msg.exec()
                return
        try:
            self._saveAs(filename)
            self.configDir = outputDir
        except Exception:
            msg = qt.QMessageBox(self)
            msg.setIcon(qt.QMessageBox.Critical)
            msg.setWindowTitle("Save Configuration")
            msg.setText("PyMca couldn\u2019t save the configuration.")
            msg.setInformativeText("%s\n\nTry a different folder or file name." %
                                   (sys.exc_info()[1],))
            msg.exec()
            return
        self.statusBar().showMessage("Configuration saved to %s" % filename, 8000)

    def _saveAs(self, filename=None):
        if filename is None:
            filename = PyMca5.getDefaultSettingsFile()
        self.saveConfig(self.getConfig(), filename)

    def loadTrainingData(self, key=None):
        """Open one of the bundled examples (``key`` names it)."""
        self.trainingSources = {
            "XRF Analysis": os.path.join(PyMcaDataDir.PYMCA_DATA_DIR, 'XRFSpectrum.mca'),
            "Tertiary Excitation": os.path.join(PyMcaDataDir.PYMCA_DATA_DIR, 'Steel.spe')}
        if key is None:
            # legacy behavior: ask with a menu at the cursor position
            if self.trainingDataMenu is None:
                self.trainingDataMenu = qt.QMenu()
                self.trainingActions = []
                for name in ["XRF Analysis", "Tertiary Excitation"]:
                    action = qt.QAction(name, None)
                    self.trainingActions.append(action)
                    self.trainingDataMenu.addAction(action)
            selectedAction = self.trainingDataMenu.exec(qt.QCursor.pos())
            if selectedAction is None:
                return
            key = qt.safe_str(selectedAction.text())
        source = self.trainingSources[key]
        if not self.openDataFile(source):
            return
        # only in case of the steel sample we set the input dir to simplify accessing the supplied cfg file
        if key in ["Tertiary Excitation"]:
            # we do not change the input dir currently used by the source selector
            # but we change the input dir to allow easy loading of the config file from the
            # fit configuration window
            PyMcaDirs.inputDir = os.path.dirname(source)
            self.statusBar().showMessage(
                "Opened Steel.spe. Its fit configuration, Steel.cfg, is in the "
                "same folder: load it from the Advanced Fit window.", 15000)

    def openSource(self,index=0):
        _logger.debug("index = %d ", index)
        if index <= 0:
            if os.path.exists(self.configDir):
                currentdir = self.configDir
            else:
                currentdir = None
            filename = PyMcaFileDialogs.getFileList(parent=self,
                                                   filetypelist=['PyMca (*.ini)'],
                                                   message="Select PyMca Configuration File",
                                                   currentdir=currentdir,
                                                   mode="OPEN",
                                                   getfilter=False,
                                                   single=False,
                                                   currentfilter=None,
                                                   native=None)
            if not len(filename):
                return
            filename = filename[0]
            currentConfigDict = ConfigDict.ConfigDict()
            self.configDir  = os.path.dirname(filename)
            currentConfigDict.read(filename)
            self.setConfig(currentConfigDict)
            self.statusBar().showMessage("Configuration loaded from %s" % filename, 8000)
            return
        else:
            index -= 1
        source = SOURCESLIST[index]
        if self.sourceFrame.isHidden():
            self.sourceFrame.show()
        self.sourceFrame.raise_()
        self.sourceBrowserTab.showPage(self.sourceWidget[source])
        qApp = qt.QApplication.instance()
        qApp.processEvents()
        self.sourceWidget[source].openFile()

    def onMenuHelp(self):
        if self.menuBrowser is None:
            self.menuBrowser= qt.QTextBrowser()
            self.menuBrowser.setWindowTitle(QString("Main Menu Help"))
            ddir=PyMcaDataDir.PYMCA_DOC_DIR
            if not os.path.exists(os.path.join(ddir,"HTML","Menu.html")):
                ddir = os.path.dirname(ddir)
            self.menuBrowser.setSearchPaths([os.path.join(ddir,"HTML")])
            self.menuBrowser.setSource(qt.QUrl(QString("Menu.html")))
            self.menuBrowser.show()
        if self.menuBrowser.isHidden():
            self.menuBrowser.show()
        self.menuBrowser.raise_()

    def onDisplayHowto(self):
        if self.displayBrowser is None:
            self.displayBrowser= qt.QTextBrowser()
            self.displayBrowser.setWindowTitle(QString("Data Display HOWTO"))
            ddir=PyMcaDataDir.PYMCA_DOC_DIR
            if not os.path.exists(os.path.join(ddir,"HTML","Display-HOWTO.html")):
                ddir = os.path.dirname(ddir)
            self.displayBrowser.setSearchPaths([os.path.join(ddir,"HTML")])
            self.displayBrowser.setSource(qt.QUrl(QString("Display-HOWTO.html")))
            self.displayBrowser.show()
        if self.displayBrowser.isHidden():
            self.displayBrowser.show()
        self.displayBrowser.raise_()

    def onMcaHowto(self):
        if self.mcaBrowser is None:
            self.mcaBrowser= MyQTextBrowser()
            self.mcaBrowser.setWindowTitle(QString("MCA HOWTO"))
            ddir=PyMcaDataDir.PYMCA_DOC_DIR
            if not os.path.exists(ddir+"/HTML"+"/MCA-HOWTO.html"):
                ddir = os.path.dirname(ddir)
            self.mcaBrowser.setSearchPaths([os.path.join(ddir,"HTML"),
                                            os.path.join(ddir,"HTML", "PyMCA_files"),
                                            os.path.join(ddir,"HTML", "images")])
            self.mcaBrowser.setSource(qt.QUrl(QString("MCA-HOWTO.html")))
            #f = open(os.path.join(dir,"HTML","MCA-HOWTO.html"))
            #self.mcaBrowser.setHtml(f.read())
            #f.close()
            self.mcaBrowser.show()
        if self.mcaBrowser.isHidden():
            self.mcaBrowser.show()
        self.mcaBrowser.raise_()

    def onAbout(self):
        try:
            settingsFile = PyMca5.getDefaultSettingsFile()
        except Exception:
            settingsFile = None
        PyMcaWelcome.AboutDialog(self, settingsFile=settingsFile).exec()

    def onWebDocumentation(self):
        import webbrowser
        url = "http://www.silx.org/doc/PyMca/dev/"
        webbrowser.open(url)

    def onChanges(self):
        if self.changeLog is None:
            self.changeLog = qt.QTextEdit()
            self.changeLog.setCursor(self.cursor())
            self.changeLog.setWindowTitle("PyMCA %s Changes" % __version__)
            self.changeLog.setWindowIcon(qt.QIcon(qt.QPixmap(IconDict['gioconda16'])))
            # Does this belong to the data dir or the doc dir?
            mpath = PyMcaDataDir.PYMCA_DATA_DIR
            fname = os.path.join(mpath,'changelog.txt')
            if not os.path.exists(fname):
               while len(mpath) > 3:
                 fname = os.path.join(mpath,'changelog.txt')
                 #print "looking for ", fname
                 if not os.path.exists(fname):
                     mpath = os.path.dirname(mpath)
                 else:
                     break
            if os.path.exists(fname):
                self.log = ChangeLog.ChangeLog(textfile='changelog.txt')
                self.changeLog.setDocument(self.log)
                self.changeLog.setMinimumWidth(500)
            else:
                self.log = ChangeLog.ChangeLog()
                self.log.setPlainText('Cannot find file changelog.txt')
        self.changeLog.show()

    def onDebug(self):
        if "PyQt5.QtCore" in sys.modules:
            _logger.debug("Module name PyQt  %s", qt.PYQT_VERSION_STR)
        for module in sys.modules.values():
            try:
                if 'Revision' in module.__revision__:
                    if module.__name__ != "__main__":
                        _logger.debug("Module name = %s, %s",
                                      module.__name__,
                                      module.__revision__.replace("$", ""))
            except Exception:
                pass

    def onPrint(self):
        _logger.debug("onPrint called")

        if not self.scanWindow.isHidden():
            self.scanWindow.printGraph()
            return

        text = str(self.mainTabWidget.tabText(self.mainTabWidget.currentIndex()))
        if self.imageWindowDict and text in self.imageWindowDict:
            graphWidget = self.imageWindowDict[text].graphWidget
            if hasattr(graphWidget, "printGraph"):
                graphWidget.printGraph()
                return

        if not self.__useTabWidget:
            self.mcaWindow.show()
            self.mcaWindow.raise_()
        else:
            self.mainTabWidget.setCurrentWidget(self.mcaWindow)
        self.mcaWindow.printGraph()


class MyQTextBrowser(qt.QTextBrowser):
    def myWrappedSource(self, name, ignored=None):
        if name == QString("./PyMCA.html") or ("PyMCA.html" in ("%s" % name)):
            if sys.platform == 'win32':
                ddir=PyMcaDataDir.PYMCA_DOC_DIR
                if not os.path.exists(os.path.join(ddir, "HTML", "PyMCA.html")):
                    ddir = os.path.dirname(ddir)
                cmd = os.path.join(ddir,"HTML", "PyMCA.pdf")
                os.system('"%s"' % cmd)
                return
            try:
                self.report.show()
            except Exception:
                self.report = qt.QTextBrowser()
                self.report.setCaption(QString("PyMca Report"))
                ddir=PyMcaDataDir.PYMCA_DOC_DIR
                self.report.mimeSourceFactory().addFilePath(QString(ddir+"/HTML"))
                self.report.mimeSourceFactory().addFilePath(QString(ddir+"/HTML/PyMCA_files"))
                self.report.setSource(name)
            if self.report.isHidden():
                self.report.show()
            self.report.raise_()
        else:
            if QTVERSION.startswith('6'):
                qt.QTextBrowser.doSetSource(self, name)
            else:
                qt.QTextBrowser.setSource(self, name)

    if QTVERSION.startswith('6'):
        def doSetSource(self, name, ignored=None):
            return self.myWrappedSource(name, ignored)
    else:
        def setSource(self, name):
            return self.myWrappedSource(name)

class Line(qt.QFrame):
    sigLineDoubleClickEvent = qt.pyqtSignal(object)
    def mouseDoubleClickEvent(self,event):
        _logger.debug("Double Click Event")
        ddict={}
        ddict['event']="DoubleClick"
        ddict['data'] = event
        self.sigLineDoubleClickEvent.emit(ddict)

class PixmapLabel(qt.QLabel):
    sigPixmapLabelMousePressEvent = qt.pyqtSignal(object)
    def mousePressEvent(self,event):
        _logger.debug("Mouse Press Event")
        ddict={}
        ddict['event']="MousePress"
        ddict['data'] = event
        self.sigPixmapLabelMousePressEvent.emit(ddict)

class PanelHeader(Line):
    """Title bar of a dockable panel, styled from the current palette."""
    def __init__(self, parent=None):
        Line.__init__(self, parent)
        self.setToolTip("Double-click to detach or re-attach the panel")
        self._styling = False
        self._applyStyle()

    def _applyStyle(self):
        if self._styling:
            return
        self._styling = True
        try:
            sheet = PyMcaTheme.panelHeaderStyleSheet(qt.QApplication.palette())
            if self.styleSheet() != sheet:
                self.setStyleSheet(sheet)
        finally:
            self._styling = False

    def changeEvent(self, event):
        if event.type() == qt.QEvent.PaletteChange:
            self._applyStyle()
        Line.changeEvent(self, event)


def run_tests():
    """Run PyMca unit tests."""
    try:
        from PyMca5.tests import TestAll
        print("Running PyMca Unit Tests...")
        result = TestAll.main()
        exit_code = 0 if result.wasSuccessful() else 1
        print("exit code:", exit_code)
        return exit_code
    except Exception as e:
        print("Failed to run tests:", e)
        traceback.print_exc()
        return 1


def _splash_screen():
    mpath = PyMcaDataDir.PYMCA_DATA_DIR
    if mpath[-3:] == "exe":
        mpath = os.path.dirname(mpath)

    fname = os.path.join(mpath, 'PyMcaSplashImage.png')
    if not os.path.exists(fname):
       while len(mpath) > 3:
         fname = os.path.join(mpath, 'PyMcaSplashImage.png')
         if not os.path.exists(fname):
             mpath = os.path.dirname(mpath)
         else:
             break

    if os.path.exists(fname):
        pixmap = qt.QPixmap(QString(fname))
        splash  = qt.QSplashScreen(pixmap)
    else:
        splash = qt.QSplashScreen()

    splash.show()
    splash.raise_()

    # Add PyMca version to splash screen
    font = splash.font()
    font.setBold(1)
    splash.setFont(font)
    try:
        # there is a deprecation warning in Python 3.8 when
        # dealing with the alignment flags.
        splash.showMessage(f'PyMca {__version__}',
                int(qt.Qt.AlignLeft|qt.Qt.AlignBottom),
                qt.Qt.white)
    except Exception:
        # fall back to original implementation in case of troubles
        splash.showMessage(f'PyMca {__version__}',
                qt.Qt.AlignLeft|qt.Qt.AlignBottom,
                qt.Qt.white)

    # Ensure the splash screen is rendered
    if sys.platform == "darwin":
        qApp = qt.QApplication.instance()
        qApp.processEvents()

    return splash


def main(args):
    # Handle test mode immediately
    if args.test:
        return run_tests()

    # Remove the default settings file (PyMca.ini) and exit
    if args.clean_ini:
        filename = PyMca5.getDefaultSettingsFile()
        if os.path.exists(filename):
            try:
                os.remove(filename)
                print("Removed PyMca settings file: %s" % filename)
            except Exception as e:
                print("Error removing PyMca settings file: %s" % e)
        else:
            print("No PyMca settings file to remove: %s" % filename)
        return 0

    # Initialize Qt application
    app = qt.QApplication([])
    app.setDesktopFileName("pymca")
    PyMcaAppInit.init_before_app_start(qt_app=app, cli_args=args)

    # Splash screen
    splash = _splash_screen()

    # Launch main PyMca GUI
    if not args.fresh:
        print("If PyMca hangs on start, run 'pymca --fresh' to skip the saved "
              "default settings. If that helps, run 'pymca --clean_ini' to "
              "remove the corrupted settings file for good.")
    main_widget = PyMcaMain(spec=args.spec, shm=args.shm, fresh=args.fresh, backend=args.backend)
    if args.debug:
        main_widget.onDebug()

    # Close splash screen and show main window
    splash.finish(main_widget)
    main_widget.show()
    main_widget.raise_()
    main_widget.mcaWindow.replot()

    # Attempt to open files
    for source in args.files:
        main_widget.openDataFile(source)

    # If running in test mode, quit immediately
    if args.cli_test:
        qt.QTimer.singleShot(0, app.quit)

    if args.profiling:
        profile.runctx('app.exec()', globals=dict(), locals=dict(app=app), filename='profile_output')
        p = pstats.Stats('profile_output')
        p.strip_dirs().sort_stats(-1).print_stats()
    else:
        return app.exec()


def build_parser():
    parser = CliUtils.create_parser(description="Main PyMca GUI", add_qt_options=True, add_backend_options=True)

    parser.add_argument("--spec", type=str, default=None, help="Spec file")
    parser.add_argument("--shm", type=str, default=None, help="Shared memory spec")

    parser.add_argument("--fresh", "-f", action="store_true", help="Clear configuration")
    parser.add_argument("--clean_ini", action="store_true",
                        help="Remove the PyMca default settings file (PyMca.ini) and exit")
    parser.add_argument("--profiling", action="store_true", help="Run main loop under profiler")
    parser.add_argument("--test", action="store_true", help="Run unit tests")

    parser.add_argument("files", nargs="*", help="Optional list of data files to open")

    return parser


if __name__ == "__main__":
    PyMcaAppInit.init_before_app_create()
    exit_code = CliUtils.cli_main(main, build_parser(), loggers=(_logger,))
    sys.exit(exit_code)
