import unittest
from unittests import wtc
import wx
import wx.html


#---------------------------------------------------------------------------

class htmlcell_Tests(wtc.WidgetTestCase):

    def test_htmlcell1(self):
        c = wx.html.HtmlCell()

    def test_htmlcell2(self):
        obj = wx.html.HtmlSelection()

    def test_htmlcell3(self):
        obj = wx.html.HtmlRenderingState()

    def test_htmlcell4(self):
        obj = wx.html.HtmlRenderingInfo()

    def test_htmlcell5(self):
        obj = wx.html.HtmlContainerCell(None)

    def test_htmlcell6(self):
        obj = wx.html.HtmlLinkInfo()

    def test_htmlcell7(self):
        obj = wx.html.HtmlColourCell(wx.BLACK)

    def test_htmlcell8(self):
        hw = wx.html.HtmlWindow(self.frame)
        obj = wx.html.HtmlWidgetCell(hw)

    def test_htmlcell9(self):
        c = wx.html.HtmlCell()
        c.FindCellByPos

    def test_htmlcellAbsPosAndRoot(self):
        root = wx.html.HtmlContainerCell(None)
        cell = wx.html.HtmlColourCell(wx.BLACK)
        root.InsertCell(cell)
        root.SetPos(10, 20)
        cell.SetPos(3, 4)
        assert cell.GetAbsPos() == (13, 24)
        assert cell.GetAbsPos(root) == (3, 4)
        assert cell.GetRootCell() is root


#---------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
