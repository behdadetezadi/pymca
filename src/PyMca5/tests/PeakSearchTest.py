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
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"
import unittest
import numpy

from PyMca5.PyMcaMath.fitting import SpecfitFuns


class testPeakSearch(unittest.TestCase):
    def testPeaksAreFound(self):
        x = numpy.arange(1000.)
        y = 10. + sum(1000. * numpy.exp(-0.5 * ((x - center) / 4.) ** 2)
                      for center in (200., 500., 800.))
        for data in (y, y.reshape(1, -1)):
            peaks = SpecfitFuns.seek(data, 0, 1000, 9.4, 3.5)
            numpy.testing.assert_allclose(peaks, [200., 500., 800.], atol=1.0)

    def testManyPeaks(self):
        # more than 150 peaks used to raise a SystemError
        x = numpy.arange(8000.)
        y = 1.0e4 * numpy.cos(x * numpy.pi / 20.) ** 8 + 10.
        self.assertGreater(len(SpecfitFuns.seek(y, 0, 7999, 8., 3.5)), 390)

    def testNothingToSearch(self):
        # these used to read outside the data
        for data, begin, end in ((numpy.zeros(2048), 0, 2047),
                                 (numpy.ones(100), 5000000, 6000000),
                                 (numpy.ones(1), 0, 1),
                                 (numpy.ones(0), 0, 0)):
            self.assertEqual(len(SpecfitFuns.seek(data, begin, end, 10., 3.5)), 0)


def getSuite(auto=True):
    testSuite = unittest.TestSuite()
    if auto:
        testSuite.addTest(unittest.TestLoader().loadTestsFromTestCase(testPeakSearch))
    else:
        # use a predefined order
        testSuite.addTest(testPeakSearch("testPeaksAreFound"))
        testSuite.addTest(testPeakSearch("testManyPeaks"))
        testSuite.addTest(testPeakSearch("testNothingToSearch"))
    return testSuite

def test(auto=False):
    unittest.TextTestRunner(verbosity=2).run(getSuite(auto=auto))

if __name__ == '__main__':
    test()
