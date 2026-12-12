import gc
import unittest
import weakref
from unittests import wtc
import wx
import os

toolImgFiles = [os.path.join(os.path.dirname(__file__), 'LB01.png'),
                os.path.join(os.path.dirname(__file__), 'LB02.png'),
                os.path.join(os.path.dirname(__file__), 'LB03.png'),
                os.path.join(os.path.dirname(__file__), 'LB04.png'),
                ]

#---------------------------------------------------------------------------

class toolbar_Tests(wtc.WidgetTestCase):

    def test_toolbarStyles(self):
        wx.TOOL_STYLE_BUTTON
        wx.TOOL_STYLE_SEPARATOR
        wx.TOOL_STYLE_CONTROL

        wx.TB_HORIZONTAL
        wx.TB_VERTICAL
        wx.TB_TOP
        wx.TB_LEFT
        wx.TB_BOTTOM
        wx.TB_RIGHT

        wx.TB_FLAT
        wx.TB_DOCKABLE
        wx.TB_NOICONS
        wx.TB_TEXT
        wx.TB_NODIVIDER
        wx.TB_NOALIGN
        wx.TB_HORZ_LAYOUT
        wx.TB_HORZ_TEXT
        wx.TB_NO_TOOLTIPS


    def _populateToolBar(self, tb):
        bmps = [wx.Bitmap(name) for name in toolImgFiles]
        size = bmps[0].GetSize()
        tb.SetToolBitmapSize(size)

        tools = []
        for bmp in bmps:
            tool = tb.AddTool(-1, 'label', wx.BitmapBundle(bmp))
            self.assertTrue(isinstance(tool, wx.ToolBarToolBase))
            tools.append(tool)
        tb.Realize()
        return tools


    def test_toolbar1(self):
        tb = wx.ToolBar(self.frame)
        self._populateToolBar(tb)
        self.frame.SetToolBar(tb)

    def test_toolbar2(self):
        tb = self.frame.CreateToolBar()
        self._populateToolBar(tb)


    def test_toolbarClientData1(self):
        tb = self.frame.CreateToolBar()
        tools = self._populateToolBar(tb)
        # testing client data via the tool object
        tool = tools[0]
        data = "Hobo Joe Is Cool"
        tool.SetClientData(data)
        self.assertEqual(tool.GetClientData(), data)
        self.assertTrue(tool.GetClientData() is data)
        self.assertTrue(tool.ClientData is data)  # property getter
        data = "Hello Phoenix"
        tool.ClientData = data  # testing property setter
        self.assertEqual(tool.GetClientData(), data)


    def test_toolbarClientData2(self):
        tb = self.frame.CreateToolBar()
        assert isinstance(tb, wx.ToolBar)
        tools = self._populateToolBar(tb)
        # testing client data via the toolbar
        toolId = tools[0].GetId()
        data = "Hobo Joe Is Cool"
        tb.SetToolClientData(toolId, data)
        self.assertEqual(tb.GetToolClientData(toolId), data)
        self.assertTrue(tb.GetToolClientData(toolId) is data)


    def test_toolbarTools1(self):
        tb = self.frame.CreateToolBar()
        tools = self._populateToolBar(tb)
        tool = tools[0]

        # Tool properties
        tool.Bitmap
        tool.ClientData
        #tool.Control
        tool.DisabledBitmap
        tool.DropdownMenu
        tool.Id
        tool.Kind
        tool.Label
        tool.LongHelp
        tool.NormalBitmap
        tool.ShortHelp
        tool.Style
        tool.ToolBar


    def test_toolbarTools2(self):
        tb = self.frame.CreateToolBar()
        tools = self._populateToolBar(tb)
        tool = tools[0]
        self.assertEqual(tool.GetToolBar(), tb)

        tool = tb.FindById(tools[1].GetId())
        self.assertEqual(tool.GetToolBar(), tb)


    # Toolbar tools are deleted by wx, and their wrappers must know about it.
    # See https://github.com/wxWidgets/Phoenix/issues/2931

    def _bitmap(self):
        return wx.BitmapBundle(wx.Bitmap(toolImgFiles[0]))

    def test_toolbarToolsDeleted(self):
        tb = wx.ToolBar(self.frame)
        bmp = self._bitmap()
        choice1 = wx.Choice(tb)
        choice2 = wx.Choice(tb)
        tools = [
            tb.AddTool(-1, 'normal', bmp, 'short'),
            tb.AddTool(-1, 'check', bmp, wx.NullBitmap, wx.ITEM_CHECK, 'short', 'long', 'data'),
            tb.AddCheckTool(-1, 'check', bmp),
            tb.AddRadioTool(-1, 'radio', bmp),
            tb.AddControl(choice1, 'control'),
            tb.AddSeparator(),
            tb.AddStretchableSpace(),
            tb.AddTool(wx.ToolBarTool(tb, -1, 'tool', bmp)),
            tb.InsertTool(0, -1, 'insert', bmp, kind=wx.ITEM_RADIO, clientData='data'),
            tb.InsertControl(0, choice2),
            tb.InsertSeparator(0),
            tb.InsertStretchableSpace(0),
            tb.InsertTool(0, wx.ToolBarTool(tb, -1, 'tool', bmp)),
            ]
        tb.Realize()
        self.assertEqual(tb.GetToolsCount(), len(tools))
        for tool in tools:
            self.assertIsInstance(tool, wx.ToolBarTool)
            self.assertIs(tool.GetToolBar(), tb)
        self.assertEqual(tools[0].GetShortHelp(), 'short')
        self.assertEqual(tools[0].GetKind(), wx.ITEM_NORMAL)
        self.assertEqual(tools[1].GetKind(), wx.ITEM_CHECK)
        self.assertEqual(tools[1].GetLongHelp(), 'long')
        self.assertEqual(tools[1].GetClientData(), 'data')
        self.assertEqual(tools[2].GetKind(), wx.ITEM_CHECK)
        self.assertEqual(tools[3].GetKind(), wx.ITEM_RADIO)
        self.assertIs(tools[4].GetControl(), choice1)
        self.assertEqual(tools[4].GetLabel(), 'control')
        self.assertTrue(tools[5].IsSeparator())
        self.assertFalse(tools[5].IsStretchableSpace())
        self.assertTrue(tools[6].IsStretchableSpace())
        self.assertEqual(tools[8].GetKind(), wx.ITEM_RADIO)
        self.assertEqual(tools[8].GetClientData(), 'data')
        self.assertIs(tools[9].GetControl(), choice2)
        self.assertTrue(tools[11].IsStretchableSpace())
        tb.ClearTools()
        for tool in tools:
            self.assertTrue(wx.siplib.isdeleted(tool))
        self.assertTrue(wx.siplib.isdeleted(choice1))

    def test_toolbarToolDeleteTool(self):
        tb = wx.ToolBar(self.frame)
        tool1 = tb.AddTool(-1, 'tool', self._bitmap())
        tool2 = tb.AddTool(-1, 'tool', self._bitmap())
        tb.Realize()
        self.assertTrue(tb.DeleteTool(tool1.GetId()))
        self.assertTrue(wx.siplib.isdeleted(tool1))
        self.assertTrue(tb.DeleteToolByPos(0))
        self.assertTrue(wx.siplib.isdeleted(tool2))

    def test_toolbarToolSameWrapper(self):
        tb = wx.ToolBar(self.frame)
        toolId = tb.AddTool(-1, 'tool', self._bitmap()).GetId()
        tb.Realize()
        gc.collect()
        tool = tb.FindById(toolId)
        self.assertIs(tool, tb.GetToolByPos(0))
        tb.DeleteTool(toolId)
        self.assertTrue(wx.siplib.isdeleted(tool))

    def test_toolbarToolRemove(self):
        tb = wx.ToolBar(self.frame)
        tool = tb.AddTool(-1, 'tool', self._bitmap())
        tb.Realize()
        self.assertIs(tb.RemoveTool(tool.GetId()), tool)
        self.assertTrue(wx.siplib.ispyowned(tool))
        tb.AddTool(tool)
        ref = weakref.ref(tool)
        del tool
        gc.collect()
        self.assertIsNotNone(ref())
        tb.Destroy()
        gc.collect()
        self.assertIsNone(ref())

    def test_toolbarToolsDeletedWithToolBar(self):
        frame = wx.Frame(self.frame)
        tb = frame.CreateToolBar()
        tool = tb.AddTool(-1, 'tool', self._bitmap())
        tb.Realize()
        frame.Destroy()
        self.myYield()
        self.assertTrue(wx.siplib.isdeleted(tool))

    def test_toolbarToolInsertFails(self):
        tb = wx.ToolBar(self.frame)
        with self.assertRaises(wx.wxAssertionError):
            tb.InsertTool(1, -1, 'tool', self._bitmap())
        with self.assertRaises(wx.wxAssertionError):
            tb.AddControl(wx.Choice(self.frame))
        self.assertEqual(tb.GetToolsCount(), 0)


#---------------------------------------------------------------------------


if __name__ == '__main__':
    unittest.main()
