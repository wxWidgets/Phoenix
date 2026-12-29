import unittest
from unittests import wtc
import wx
import wx.html

import functools
import http.server
import os
import threading
from unittest import mock
helpPath = os.path.join(os.path.dirname(__file__), 'helpfiles')

#---------------------------------------------------------------------------

class QuietHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class htmlwin_Tests(wtc.WidgetTestCase):

    def test_htmlwin1(self):
        obj = wx.html.HtmlWindow(self.frame)

    def test_htmlwin2(self):
        obj = wx.html.HtmlWindow()
        obj.Create(self.frame)

    def test_htmlwin3(self):
        obj = wx.html.HtmlWindow(self.frame)
        obj.LoadFile(os.path.join(helpPath, 'main.htm'))
        self.frame.SendSizeEvent()
        self.myYield()


    def test_htmlwin4(self):
        handler = functools.partial(QuietHTTPRequestHandler, directory=helpPath)
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)

        obj = wx.html.HtmlWindow(self.frame)
        with mock.patch.dict(os.environ):
            # wx would use this proxy even for localhost
            os.environ.pop('HTTP_PROXY', None)
            self.assertTrue(obj.LoadPage('http://127.0.0.1:%d/main.htm' % server.server_port))
        self.assertIn('This is main page.', obj.ToText())
        self.frame.SendSizeEvent()
        self.myYield()


    def test_htmlwin5(self):
        obj = wx.html.HtmlWindow(self.frame)
        obj.SetPage("<html><body>Hello, world!</body></html>")
        self.frame.SendSizeEvent()
        self.myYield()

    def test_htmlwin6(self):
        obj = wx.html.HtmlWindow(self.frame)
        self.frame.SendSizeEvent()
        self.myYield()


#---------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
