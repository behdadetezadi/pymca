#/*##########################################################################
#
# The PyMca X-Ray Fluorescence Toolkit
#
# Copyright (c) 2004-2023 European Synchrotron Radiation Facility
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
__author__ = "V. Armando Sole - ESRF"
__contact__ = "sole@esrf.fr"
__license__ = "MIT"
__copyright__ = "European Synchrotron Radiation Facility, Grenoble, France"
import unittest
import os
import numpy

class testGefit(unittest.TestCase):
    def setUp(self):
        """
        import the module
        """
        try:
            from PyMca5.PyMcaMath.fitting import Gefit
            self.gefit = Gefit
        except Exception:
            self.gefit = None

    def gaussianPlusLinearBackground(self, param, t):
        dummy = 2.3548200450309493 * (t - param[3])/ param[4]
        return param[0] + param[1] * t +\
               param[2] * numpy.exp(-0.5 * dummy * dummy)

    def testGefitImport(self):
        self.assertTrue(self.gefit is not None)

    def testGefitLeastSquares(self):
        self.testGefitImport()
        x = numpy.arange(500.)
        originalParameters = numpy.array([10.5, 2, 1000.0, 200., 100],
                                         numpy.float64)
        fitFunction = self.gaussianPlusLinearBackground
        y = fitFunction(originalParameters, x)

        startingParameters = [0.0 ,1.0,900.0, 150., 90]
        fittedpar, chisq, sigmapar =self.gefit.LeastSquaresFit(fitFunction,
                                                     startingParameters,
                                                     xdata=x,
                                                     ydata=y,
                                                     sigmadata=None)
        for i in range(len(originalParameters)):
            self.assertTrue(abs(fittedpar[i] - originalParameters[i]) < 0.01)

    def _fitGaussian(self, start, constrains=None, deltachi=0.001):
        x = numpy.arange(500.)
        y = self.gaussianPlusLinearBackground([50., 0.1, 1000., 200., 30.], x)
        return self.gefit.LeastSquaresFit(self.gaussianPlusLinearBackground,
                                          start,
                                          xdata=x,
                                          ydata=y,
                                          sigmadata=numpy.sqrt(y),
                                          constrains=constrains,
                                          weightflag=1,
                                          deltachi=deltachi,
                                          fulloutput=1)

    def testUncertaintiesOfLimitedParameters(self):
        """Limits that play no role must not change the uncertainties"""
        start = [45., 0.12, 900., 198., 32.]
        free = self._fitGaussian(start)
        limits = [["FREE", "FREE", "FREE", "QUOTED", "QUOTED"],
                  [0, 0, 0, 150., 5.],
                  [0, 0, 0, 260., 80.]]
        limited = self._fitGaussian(start, constrains=limits)
        for i in range(5):
            self.assertAlmostEqual(limited[0][i] / free[0][i], 1.0, 3)
            self.assertAlmostEqual(limited[2][i] / free[2][i], 1.0, 2)

    def testUncertaintiesWithAParameterAtItsLimit(self):
        """Each parameter gets its own uncertainty"""
        sigma0 = numpy.array([1., 2., 3.])
        constrains = [[self.gefit.CFREE, self.gefit.CQUOTED, self.gefit.CFREE],
                      [0, 10., 0],
                      [0, 20., 0]]
        for value in (10., 15., 20.):
            sigma = self.gefit.getsigmaparameters(
                numpy.array([5., value, 7.]), sigma0, constrains)
            self.assertEqual(sigma[0], 1.)
            self.assertEqual(sigma[2], 3.)
        # the middle of the interval: d(parameter)/du is half of its width
        sigma = self.gefit.getsigmaparameters(
            numpy.array([5., 15., 7.]), sigma0, constrains)
        self.assertAlmostEqual(sigma[1], 10.)

    def testFitDoesNotFinishWithHalfOfTheData(self):
        """A good starting point must not give larger uncertainties"""
        expected = self._fitGaussian([45., 0.12, 900., 198., 32.])
        # the starting parameters are the solution
        result = self._fitGaussian([50., 0.1, 1000., 200., 30.], deltachi=0.01)
        self.assertGreater(result[3], 1)
        for i in range(5):
            self.assertAlmostEqual(result[2][i] / expected[2][i], 1.0, 2)

def getSuite(auto=True):
    testSuite = unittest.TestSuite()
    if auto:
        testSuite.addTest(\
            unittest.TestLoader().loadTestsFromTestCase(testGefit))
    else:
        # use a predefined order
        testSuite.addTest(testGefit("testGefitImport"))
        testSuite.addTest(testGefit("testGefitLeastSquares"))
        testSuite.addTest(testGefit("testUncertaintiesOfLimitedParameters"))
        testSuite.addTest(testGefit("testUncertaintiesWithAParameterAtItsLimit"))
        testSuite.addTest(testGefit("testFitDoesNotFinishWithHalfOfTheData"))
    return testSuite

def test(auto=False):
    unittest.TextTestRunner(verbosity=2).run(getSuite(auto=auto))

if __name__ == '__main__':
    test()
