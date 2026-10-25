#/*##########################################################################
#
# The PyMca X-Ray Fluorescence Toolkit
#
# Copyright (c) 2004-2014 European Synchrotron Radiation Facility
#
# This file is part of the PyMca X-ray Fluorescence Toolkit developed at
# the ESRF by the Software group.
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
__author__ = "V.A. Sole - ESRF Data Analysis"
__contact__ = "sole@esrf.fr"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"
__doc__ = """
Dictionary of common colors.
"""

COLORDICT = {}
COLORDICT['b'] = COLORDICT['blue']   = '#0000ff'
COLORDICT['r'] = COLORDICT['red']    = '#ff0000'
COLORDICT['g'] = COLORDICT['green']  = '#00ff00'
COLORDICT['k'] = COLORDICT['black']  = '#000000'
COLORDICT['white']  = '#ffffff'
COLORDICT['pink']   = '#ff66ff'
COLORDICT['brown']  = '#a52a2a'
COLORDICT['orange'] = '#ff9900'
COLORDICT['violet'] = '#6600ff'
COLORDICT['gray'] = COLORDICT['grey']   = '#a0a0a4'
#COLORDICT['darkGray'] = COLORDICT['darkGrey']   = '#808080'
#COLORDICT['lightGray'] = COLORDICT['lightGrey']   = '#c0c0c0'
COLORDICT['y'] = COLORDICT['yellow'] = '#ffff00'
COLORDICT['m'] = COLORDICT['magenta'] = '#ff00ff'
COLORDICT['c'] = COLORDICT['cyan'] = '#00ffff'
COLORDICT['darkBlue'] = '#000080'
COLORDICT['darkRed'] = '#800000'
COLORDICT['darkGreen'] = '#008000'
COLORDICT['darkBrown'] = '#660000'
COLORDICT['darkCyan'] = '#008080'
COLORDICT['darkYellow'] = '#808000'
COLORDICT['darkMagenta'] = '#800080'

# Colours for automatically coloured curves: easy to tell apart (also for
# people with a colour vision deficiency) and at least 3:1 contrast on white.
# Black comes first: it is the colour of the active curve and the plot
# backends draw it as "ink" on dark themes.
CURVE_COLORS = ['#000000',
                '#0072b2',  # blue
                '#d55e00',  # vermilion
                '#009e73',  # bluish green
                '#aa3377',  # purple
                '#8c6d00',  # olive
                '#00838f',  # teal
                '#c2185b',  # crimson
                '#7a4fbf',  # violet
                '#6d4c41',  # brown
                '#7f7f7f']  # grey
