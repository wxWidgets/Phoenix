import sys
import unittest

import wx.py.introspect as inrspct

#---------------------------------------------------------------------------

class py_introspect_Tests(unittest.TestCase):

    def test_getAutoCompleteList(self):
        attributes = inrspct.getAutoCompleteList("wx.")
        self.assertTrue(len(attributes) > 100)

    def test_getAutoCompleteListGetattrRaises(self):
        # Like ctypes.windll before Python 3.12
        class Loader:
            value = 1
            def __getattr__(self, name):
                raise OSError('Could not find module ' + name)

        attributes = inrspct.getAutoCompleteList('loader.', {'loader': Loader()})
        self.assertIn('value', attributes)

    def test_getRootWithoutPs2(self):
        if hasattr(sys, 'ps2'):
            self.addCleanup(setattr, sys, 'ps2', sys.ps2)
            del sys.ps2
        self.assertEqual(inrspct.getRoot('spam.', '.'), 'spam')
        self.assertEqual(inrspct.getRoot('... spam.', '.'), 'spam')


#---------------------------------------------------------------------------


if __name__ == '__main__':
    unittest.main()
