import sys
import unittest
from unittest import mock
from unittests import wtc
import wx

import wx.lib.agw.piectrl as PC

#---------------------------------------------------------------------------

class lib_agw_piectrl_Tests(wtc.WidgetTestCase):

    def test_lib_agw_piectrlCtor(self):
        pie = PC.PieCtrl(self.frame)


    def test_lib_agw_piectrlEmpty(self):
        # Exceptions in paint handlers are printed with sys.excepthook
        with mock.patch.object(sys, 'excepthook') as excepthook:
            pie = PC.PieCtrl(self.frame, size=(200, 200))
            for _ in range(2):
                self.myUpdate(pie)
                self.myUpdate(pie.GetLegend())
            pie.GetLegend().RecreateBackground(wx.ClientDC(pie))
        self.assertFalse(excepthook.called)


    def test_lib_agw_piectrlMethods(self):
        # create a simple PieCtrl with 2 sectors
        mypie = PC.PieCtrl(self.frame)

        part1 = PC.PiePart()

        part1.SetLabel("Label 1")
        part1.SetValue(300)
        part1.SetColour(wx.Colour(200, 50, 50))
        mypie._series.append(part1)

        part2 = PC.PiePart()

        part2.SetLabel("Label 2")
        part2.SetValue(200)
        part2.SetColour(wx.Colour(50, 200, 50))
        mypie._series.append(part2)

        self.assertEqual(part1.GetLabel(), 'Label 1')
        self.assertEqual(part2.GetLabel(), 'Label 2')
        self.assertEqual(part1.GetValue(), 300)
        self.assertEqual(part2.GetValue(), 200)

        self.assertEqual(mypie.GetRotationAngle(), 0)


    def test_lib_agw_piectrlLegendRefresh(self):
        # With GTK refreshing the legend also paints its parent, so painting
        # the parent must not refresh the legend if it hasn't changed.
        dc = wx.MemoryDC(wx.Bitmap(200, 200))
        # In the smaller size the legend doesn't fit in the PieCtrl
        for size in ((200, 200), (60, 60)):
            for transparent in (False, True):
                with self.subTest(size=size, transparent=transparent):
                    pie = PC.PieCtrl(self.frame, size=size)
                    legend = pie.GetLegend()
                    legend.SetTransparent(transparent)
                    for label, value in (('Label 1', 300), ('Label 2', 200)):
                        part = PC.PiePart(value, wx.Colour(200, 50, 50), label)
                        pie._series.append(part)

                    with mock.patch.object(legend, 'Refresh') as refresh:
                        pie.Draw(dc)
                        self.assertEqual(refresh.call_count, 1)
                        pie.Draw(dc)
                        self.assertEqual(refresh.call_count, 1)

                        pie._series[0].SetLabel('Another label')
                        pie.Draw(dc)
                        self.assertEqual(refresh.call_count, 2)
                        pie._series[0].SetColour(wx.Colour(50, 50, 200))
                        pie.Draw(dc)
                        self.assertEqual(refresh.call_count, 3)

                        # The background is only visible if it's transparent
                        pie.SetBackColour(wx.Colour(150, 200, 255))
                        pie.Draw(dc)
                        self.assertEqual(refresh.call_count,
                                         4 if transparent else 3)


#---------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
