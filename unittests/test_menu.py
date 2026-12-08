import gc
import unittest
import weakref
from unittests import wtc
import wx
import os

pngFile = os.path.join(os.path.dirname(__file__), 'pointy.png')

#---------------------------------------------------------------------------

class menu_Tests(wtc.WidgetTestCase):

    def makeMenu(self):
        m = wx.Menu()
        for label in "one two three four".split():
            m.Append(-1, label)
        return m

    def makeMenuWithSubmenu(self):
        m = self.makeMenu()
        m.AppendSeparator()
        m2 = self.makeMenu()
        m.AppendSubMenu(m2, 'submenu')
        return m


    def test_menu1(self):
        m = self.makeMenu()
        items = m.GetMenuItems()
        self.assertTrue(len(items) == 4)
        self.assertTrue(isinstance(items[0], wx.MenuItem))

    def test_menu2(self):
        m = self.makeMenuWithSubmenu()
        items = m.GetMenuItems()
        self.assertTrue(len(items) == 6)

    def test_menu3(self):
        m = self.makeMenuWithSubmenu()
        items = []
        for i in m.GetMenuItems():
            self.assertTrue(isinstance(i, wx.MenuItem))
            items.append(i)
        self.assertTrue(len(items) == 6)


    def test_menuBar1(self):
        mb = wx.MenuBar()
        for label in "one two three four".split():
            m = self.makeMenu()
            mb.Append(m, label)
        self.frame.SetMenuBar(mb)

    def test_menuBar2(self):
        mb = wx.MenuBar()
        for label in "one two three four".split():
            m = self.makeMenu()
            mb.Append(m, label)
        menus = mb.GetMenus()
        self.assertTrue(len(menus) == 4)
        menu, label = menus[0]
        self.assertTrue(isinstance(menu, wx.Menu))
        self.assertTrue(label == 'one')


    def test_menuBar3(self):
        mb = wx.MenuBar()
        for label in "one two three four".split():
            m = self.makeMenu()
            mb.Append(m, label)
        menu = m
        item = menu.FindItemByPosition(0)

        i, m = mb.FindItem(item.GetId())
        self.assertTrue(i is item)
        self.assertTrue(m is menu)
        i = mb.FindItemById(item.GetId())
        self.assertTrue(i is item)

        i, m = menu.FindItem(item.GetId())
        self.assertTrue(i is item)
        self.assertTrue(m is menu)
        i = menu.FindItemById(item.GetId())
        self.assertTrue(i is item)


    # Menu items are deleted by wx, and their wrappers must know about it.
    # See https://github.com/wxWidgets/Phoenix/issues/2931

    def test_menuItemsDeleted(self):
        m = wx.Menu()
        sub = wx.Menu()
        items = [
            m.Append(-1, 'normal', 'help'),
            m.Append(-1, 'check', kind=wx.ITEM_CHECK),
            m.AppendCheckItem(-1, 'check'),
            m.AppendRadioItem(-1, 'radio'),
            m.AppendSeparator(),
            m.AppendSubMenu(sub, 'submenu', 'help'),
            m.Append(wx.MenuItem(None, -1, 'item')),
            m.Insert(0, -1, 'normal'),
            m.Insert(0, -1, 'submenu', wx.Menu()),
            m.InsertCheckItem(0, -1, 'check'),
            m.InsertRadioItem(0, -1, 'radio'),
            m.InsertSeparator(0),
            m.Insert(0, wx.MenuItem(None, -1, 'item')),
            m.Prepend(-1, 'normal'),
            m.Prepend(-1, 'submenu', wx.Menu()),
            m.PrependCheckItem(-1, 'check'),
            m.PrependRadioItem(-1, 'radio'),
            m.PrependSeparator(),
            m.Prepend(wx.MenuItem(None, -1, 'item')),
            ]
        self.assertEqual(set(map(id, m.GetMenuItems())), set(map(id, items)))
        self.assertEqual(items[0].GetHelp(), 'help')
        self.assertEqual(items[1].GetKind(), wx.ITEM_CHECK)
        self.assertEqual(items[2].GetKind(), wx.ITEM_CHECK)
        self.assertEqual(items[3].GetKind(), wx.ITEM_RADIO)
        self.assertTrue(items[4].IsSeparator())
        self.assertIs(items[5].GetSubMenu(), sub)
        self.assertIs(items[5].GetMenu(), m)
        del m
        for item in items:
            self.assertTrue(wx.siplib.isdeleted(item))
        self.assertTrue(wx.siplib.isdeleted(sub))

    def test_menuItemDestroyItem(self):
        m = self.makeMenu()
        item = m.Append(-1, 'item')
        m.DestroyItem(item)
        self.assertTrue(wx.siplib.isdeleted(item))

    def test_menuItemSameWrapper(self):
        m = wx.Menu()
        itemId = m.Append(-1, 'item').GetId()
        gc.collect()
        item = m.FindItemById(itemId)
        self.assertIs(item, m.FindItemByPosition(0))
        m.Delete(itemId)
        self.assertTrue(wx.siplib.isdeleted(item))

    def test_menuItemRemove(self):
        m = wx.Menu()
        item = m.Append(-1, 'item')
        self.assertIs(m.Remove(item), item)
        self.assertTrue(wx.siplib.ispyowned(item))
        m.Append(item)
        ref = weakref.ref(item)
        del item
        gc.collect()
        self.assertIsNotNone(ref())
        del m
        gc.collect()
        self.assertIsNone(ref())

    def test_menuItemsDeletedWithMenuBar(self):
        frame = wx.Frame(self.frame)
        mb = wx.MenuBar()
        m = wx.Menu()
        item = m.Append(-1, 'item')
        mb.Append(m, 'menu')
        frame.SetMenuBar(mb)
        frame.Destroy()
        self.myYield()
        self.assertTrue(wx.siplib.isdeleted(item))


#---------------------------------------------------------------------------


if __name__ == '__main__':
    unittest.main()
