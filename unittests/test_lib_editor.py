import unittest
from unittests import wtc
import wx

import wx.lib.editor as editor

#---------------------------------------------------------------------------

class lib_editor_Tests(wtc.WidgetTestCase):

    def test_lib_editorCtor(self):
        ed = editor.Editor(self.frame, -1)
        ed.SetText(['one', 'two'])
        self.assertEqual(ed.GetText(), ['one', 'two'])

    def test_lib_editorLineSplitter(self):
        self.assertEqual(editor.editor.LineSplitter('one\r\ntwo'), ['one', 'two'])

    def test_lib_editorPaste(self):
        ed = editor.Editor(self.frame, -1)
        ed.SetText(['ab'])
        ed.cx = 1
        if not wx.TheClipboard.Open():
            self.skipTest('The clipboard is not available')
        wx.TheClipboard.SetData(wx.TextDataObject('1\n2'))
        wx.TheClipboard.Close()
        ed.OnPaste(None)
        self.assertEqual(ed.GetText(), ['a1', '2b'])

    def test_lib_editorDrawCursor(self):
        ed = editor.Editor(self.frame, -1, size=(300, 200))
        ed.SetText(['abc'])
        ed.cx = 1
        ed.SetCharDimensions()
        bmp = wx.Bitmap(300, 200)
        dc = wx.MemoryDC(bmp)
        ed.Draw(dc)
        dc.SelectObject(wx.NullBitmap)
        img = bmp.ConvertToImage()

        def mostlyColour(col, colour):
            # The glyph covers part of the cell, and where depends on the font
            rgb = colour.Get(includeAlpha=False)
            pixels = [(x, y) for x in range(col * ed.fw, (col + 1) * ed.fw)
                      for y in range(ed.fh)]
            matching = sum(1 for x, y in pixels
                           if (img.GetRed(x, y), img.GetGreen(x, y), img.GetBlue(x, y)) == rgb)
            return matching > len(pixels) // 2

        # The cursor's cell is filled with the text colour.
        self.assertTrue(mostlyColour(1, ed.fgColor))
        self.assertTrue(mostlyColour(0, ed.bgColor))

    def test_lib_editorScrollToBottom(self):
        ed = editor.Editor(self.frame, -1, size=(300, 200))
        bmp = wx.Bitmap(300, 200)
        for lines in ([], ['one'], ['line %d' % i for i in range(5)]):
            ed.SetText(lines)
            ed.SetCharDimensions()
            ed.OnScroll(wx.ScrollWinEvent(wx.wxEVT_SCROLLWIN_BOTTOM, 0, wx.VERTICAL))
            self.assertEqual(ed.cy, max(0, len(lines) - 1))
            dc = wx.MemoryDC(bmp)
            ed.Draw(dc)
            dc.SelectObject(wx.NullBitmap)

    def test_lib_editorSetScrollTimer(self):
        ed = editor.Editor(self.frame, -1)
        ed.SetScrollTimer()
        self.assertTrue(ed.scrollTimer.IsRunning())
        ed.scrollTimer.Stop()

#---------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
