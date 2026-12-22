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
"""Checks of the linear least squares solver and of the peak search."""
__author__ = "PyMca developers"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"
import unittest
from unittest import mock

import numpy

from PyMca5.PyMcaMath import linalg
from PyMca5.PyMcaMath.fitting import SpecfitFuns


class testLstsq(unittest.TestCase):
    def setUp(self):
        random = numpy.random.RandomState(0)
        x = numpy.arange(300.)
        self.model = numpy.stack(
            [numpy.exp(-0.5 * ((x - center) / 8.) ** 2)
             for center in (50., 70., 150., 220.)] + [numpy.ones(x.size)], axis=1)
        areas = random.uniform(100., 2000., (5, 12))
        self.data = random.poisson(self.model.dot(areas)).astype(numpy.float64)

    def testDuplicatedColumnsShareTheResult(self):
        """The solution does not depend on the units of the model"""
        peak = self.model[:, 2]
        for scale in (1.0e-6, 1.0, 1000., 1.0e6):
            model = scale * numpy.stack([peak, peak, numpy.ones(peak.size)], axis=1)
            data = model.dot([1.5, 1.5, 2.0])
            for weight in (False, True):
                result = linalg.lstsq(model, data, weight=weight)[0]
                numpy.testing.assert_allclose(result, [1.5, 1.5, 2.0], rtol=1e-6)

    def testNullModel(self):
        result = linalg.lstsq(numpy.zeros((10, 2)), numpy.ones(10))[0]
        numpy.testing.assert_array_equal(result, [0.0, 0.0])

    def testManySpectraAtOnce(self):
        """Solving all the spectra together or one by one is the same"""
        sigma = numpy.sqrt(self.data) + 1.0
        for sigma_b in (None, sigma):
            together = linalg.lstsq(self.model, self.data, sigma_b=sigma_b,
                                    weight=True, svd=False, covariances=True)
            for k in range(self.data.shape[1]):
                single = linalg.lstsq(self.model, self.data[:, k:k + 1],
                                      sigma_b=None if sigma_b is None else sigma_b[:, k:k + 1],
                                      weight=True, svd=True, covariances=True)
                numpy.testing.assert_allclose(together[0][:, k], single[0][:, 0], rtol=1e-9)
                numpy.testing.assert_allclose(together[1][:, k], single[1][:, 0], rtol=1e-9)
                numpy.testing.assert_allclose(together[2][k], single[2][0], rtol=1e-7)

    def testFallbackGivesTheSame(self):
        together = linalg.lstsq(self.model, self.data, weight=True, svd=False,
                                covariances=True)
        with mock.patch.object(linalg, "_solveNormalEquations",
                               lambda *args: None):
            loop = linalg.lstsq(self.model, self.data, weight=True, svd=False,
                                covariances=True)
        for first, second in zip(together, loop):
            numpy.testing.assert_allclose(first, second, rtol=1e-9)

    def testSizeLimit(self):
        w = numpy.ones(self.data.shape)
        self.assertIsNotNone(
            linalg._solveNormalEquations(self.model, self.data, w))
        self.assertIsNone(
            linalg._solveNormalEquations(self.model, self.data, w, maximumSize=1000))

    def testDigestedOutput(self):
        ddict = linalg.lstsq(self.model, self.data, covariances=True,
                             digested_output=True)
        self.assertEqual(ddict["covariances"].shape, (12, 5, 5))
        self.assertEqual(ddict["uncertainties"].shape, (5, 12))
        self.assertNotIn("covariances", linalg.lstsq(self.model, self.data,
                                                     digested_output=True))


class testPeakSearch(unittest.TestCase):
    def testPeaksAreFound(self):
        x = numpy.arange(1000.)
        y = 10. + sum(1000. * numpy.exp(-0.5 * ((x - center) / 4.) ** 2)
                      for center in (200., 500., 800.))
        for data in (y, y.reshape(1, -1)):
            peaks = SpecfitFuns.seek(data, 0, 1000, 9.4, 3.5)
            numpy.testing.assert_allclose(peaks, [200., 500., 800.], atol=1.0)

    def testManyPeaks(self):
        """There was a limit of 150 peaks reported as a SystemError"""
        x = numpy.arange(8000.)
        y = 1.0e4 * numpy.cos(x * numpy.pi / 20.) ** 8 + 10.
        self.assertGreater(len(SpecfitFuns.seek(y, 0, 7999, 8., 3.5)), 390)

    def testNothingToSearch(self):
        for data, begin, end in ((numpy.zeros(2048), 0, 2047),
                                 (numpy.ones(100), 5000000, 6000000),
                                 (numpy.ones(1), 0, 1),
                                 (numpy.ones(0), 0, 0)):
            self.assertEqual(len(SpecfitFuns.seek(data, begin, end, 10., 3.5)), 0)


def getSuite(auto=True):
    testSuite = unittest.TestSuite()
    for case in (testLstsq, testPeakSearch):
        testSuite.addTest(unittest.TestLoader().loadTestsFromTestCase(case))
    return testSuite


def test(auto=False):
    return unittest.TextTestRunner(verbosity=2).run(getSuite(auto=auto))


if __name__ == '__main__':
    test()
