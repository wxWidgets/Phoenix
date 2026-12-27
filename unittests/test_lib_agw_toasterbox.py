import unittest
from unittest import mock
from unittests import wtc
import wx

import wx.lib.agw.toasterbox as TB

#---------------------------------------------------------------------------

class lib_agw_toasterbox_Tests(wtc.WidgetTestCase):

    def test_lib_agw_toasterboxCtor(self):
        windowstyle = TB.TB_CAPTION
        tbstyle = TB.TB_COMPLEX
        closingstyle = TB.TB_ONCLICK

        tb = TB.ToasterBox(self.frame, tbstyle, windowstyle, closingstyle,
                           scrollType=TB.TB_SCR_TYPE_FADE)
        tb.Play()


    def test_lib_agw_thumbnailctrlStyles(self):
        TB.TB_SIMPLE
        TB.TB_COMPLEX
        TB.TB_ONTIME
        TB.TB_ONCLICK
        TB.TB_DEFAULT_STYLE
        TB.TB_CAPTION
        TB.TB_SCR_TYPE_UD
        TB.TB_SCR_TYPE_DU
        TB.TB_SCR_TYPE_FADE



    def _playToasterBox(self, parent, windowstyle=TB.TB_DEFAULT_STYLE,
                        closingstyle=TB.TB_ONTIME, pausetime=100):
        tb = TB.ToasterBox(parent, TB.TB_SIMPLE, windowstyle, closingstyle)
        tb.SetPopupSize((60, 60))
        tb.SetPopupPauseTime(pausetime)
        tb.Play()
        window = tb.GetToasterBoxWindow()
        self.assertIn(window, TB.winlist)
        return tb, window

    def _runMainLoop(self, milliseconds):
        # Destroyed top level windows are only deleted by a real event loop
        wx.CallLater(milliseconds, self.app.ExitMainLoop)
        self.app.MainLoop()

    def _waitForDestroy(self, window):
        for _ in range(50):
            if not window:
                break
            self._runMainLoop(100)
        self.assertFalse(window)
        self.assertNotIn(window, TB.winlist)
        # Give any timer that is still running a chance to fire
        self._runMainLoop(100)

    def test_lib_agw_toasterboxExpires(self):
        for parent in (self.frame, None):
            for style in (TB.TB_DEFAULT_STYLE, TB.TB_CAPTION):
                with self.subTest(parent=parent, style=style):
                    tb, window = self._playToasterBox(parent, style)
                    self._waitForDestroy(window)

    def test_lib_agw_toasterboxClosed(self):
        tb, window = self._playToasterBox(self.frame, TB.TB_CAPTION, pausetime=5000)
        self.waitFor(50)
        window.Close()
        self._waitForDestroy(window)

    def test_lib_agw_toasterboxParentDestroyed(self):
        parent = wx.Frame(self.frame)
        tb, window = self._playToasterBox(parent)
        parent.Destroy()
        self._waitForDestroy(window)

    def test_lib_agw_toasterboxClickedTwice(self):
        tb, window = self._playToasterBox(self.frame, closingstyle=TB.TB_ONCLICK,
                                          pausetime=5000)
        self.waitFor(50)
        for _ in range(2):
            window.OnMouseDown(wx.MouseEvent(wx.wxEVT_LEFT_DOWN))
        self._waitForDestroy(window)

    def test_lib_agw_toasterboxIsTimer(self):
        tb = TB.ToasterBox(self.frame)
        self.assertFalse(tb.IsRunning())

    def test_lib_agw_toasterboxCentering(self):
        for direction in (wx.VERTICAL, wx.HORIZONTAL, wx.BOTH):
            box = mock.Mock(_parent=self.frame, _popupsize=(101, 51))
            TB.ToasterBox.CenterOnParent(box, direction)
            TB.ToasterBox.CenterOnScreen(box, direction)
            self.assertEqual(box.SetPopupPosition.call_count, 2)

#---------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
