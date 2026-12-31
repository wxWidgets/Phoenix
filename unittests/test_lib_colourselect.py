import unittest
from unittests import wtc
import wx
import wx.lib.colourselect

#---------------------------------------------------------------------------

class lib_colourselect_Tests(wtc.WidgetTestCase):

    def test_lib_colourselect1(self):

        btn = wx.lib.colourselect.ColourSelect(self.frame, -1, "Choose...", wx.WHITE)

        self.assertEqual(btn.GetColour(), wx.Colour('white'))

        btn.SetValue(wx.RED)
        self.assertEqual(btn.GetColour(), wx.Colour('red'))

        btn.SetValue('black')
        self.assertEqual(btn.GetColour(), wx.BLACK)

    def test_lib_colourselect2(self):
        # the label is white on a dark colour
        btn = wx.lib.colourselect.ColourSelect(self.frame, -1, "Choose...", wx.Colour(0, 0, 160))

        reds = btn.MakeBitmap().ConvertToImage().GetData()[::3]
        self.assertGreater(max(reds), 128)


#---------------------------------------------------------------------------


if __name__ == '__main__':
    unittest.main()
