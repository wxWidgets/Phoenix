import unittest
from unittests import wtc
import wx
import wx.lib.checkbox as cb

#---------------------------------------------------------------------------

def _composite(bmp, colour):
    w, h = bmp.GetSize()
    target = wx.Bitmap(w, h, 24)
    dc = wx.MemoryDC(target)
    dc.SetBackground(wx.Brush(colour))
    dc.Clear()
    dc.DrawBitmap(bmp, 0, 0, True)
    dc.SelectObject(wx.NullBitmap)
    img = target.ConvertToImage()
    return [(img.GetRed(x, y), img.GetGreen(x, y), img.GetBlue(x, y))
            for y in range(h) for x in range(w)]


class lib_checkbox_Tests(wtc.WidgetTestCase):

    def checkBitmap(self, bmp):
        # The background must show through wherever the native renderer left
        # pixels unpainted, while the checkbox itself must still be drawn.
        # Not necessarily opaquely: macOS draws disabled checkboxes translucent.
        onRed = _composite(bmp, wx.RED)
        onBlue = _composite(bmp, wx.BLUE)
        self.assertTrue(any(r != b for r, b in zip(onRed, onBlue)))
        self.assertTrue(any(r != (255, 0, 0) for r in onRed))

    def test_lib_checkboxBitmapsTransparent(self):
        c = cb.GenCheckBox(self.frame, label="checkbox")
        for bmp in c._bitmaps.values():
            self.checkBitmap(bmp)

    def test_lib_checkboxMixinBitmapsTransparent(self):
        class Panel(wx.Panel, cb.DefineNativeCheckBoxBitmapsMixin):
            pass
        pnl = Panel(self.frame)
        self.assertTrue(pnl.DefineNativeCheckBoxBitmaps())
        for bmp in pnl.GetNativeCheckBoxBitmaps():
            self.checkBitmap(bmp)

#---------------------------------------------------------------------------


if __name__ == '__main__':
    unittest.main()
