#---------------------------------------------------------------------------
# Name:        etg/sizer.py
# Author:      Kevin Ollivier
#              Robin Dunn
#
# Created:     26-Aug-2011
# Copyright:   (c) 2011 by Wide Open Technologies
# Copyright:   (c) 2011-2020 by Total Control Software
# License:     wxWindows License
#---------------------------------------------------------------------------

import etgtools
import etgtools.tweaker_tools as tools

from textwrap import dedent

PACKAGE   = "wx"
MODULE    = "_core"
NAME      = "sizer"   # Base name of the file to generate to for this script
DOCSTRING = ""

# The classes and/or the basename of the Doxygen XML files to be processed by
# this script.
ITEMS  = [
            'wxSizerItem',
            'wxSizerFlags',

            'wxSizer',
            'wxBoxSizer',
            'wxStaticBoxSizer',
            'wxGridSizer',
            'wxFlexGridSizer',
            'wxStdDialogButtonSizer',
        ]

#---------------------------------------------------------------------------

def _hasParam(func, name):
    return any(p.name == name for p in func.items)

def _itemCall(func, item='newItem'):
    # The overload taking a wxSizerItem* that a method's item is passed to
    name = func.name.replace('StretchSpacer', '').replace('Spacer', '')
    index = 'index, ' if _hasParam(func, 'index') else ''
    return f'sipCpp->{name}({index}{item})'

def newSizerItemCode(func, ctorArgs=None):
    if ctorArgs is None:
        ctorArgs = [p.name for p in func.items if p.name not in ['index', 'userData']]
    return tools.cppOwnedItemCode(func, 'wxSizerItem', ctorArgs, _itemCall(func),
                                  userData=_hasParam(func, 'userData'))

def addSpacerCode(func):
    # AddSpacer() is virtual, and wxBoxSizer's version only uses the size in
    # the sizer's orientation
    return dedent("""\
        int w = size, h = size;
        if (wxBoxSizer* box = dynamic_cast<wxBoxSizer*>(sipCpp))
            (box->IsVertical() ? w : h) = 0;
        """) + newSizerItemCode(func, [('ii', 'w, h')])


def run():
    # Parse the XML file(s) building a collection of Extractor objects
    module = etgtools.ModuleDef(PACKAGE, MODULE, NAME, DOCSTRING)
    etgtools.parseDoxyXML(module, ITEMS)

    #-----------------------------------------------------------------
    # Tweak the parsed meta objects in the module object as needed for
    # customizing the generated code and docstrings.


    c = module.find('wxSizerItem')
    assert isinstance(c, etgtools.ClassDef)
    tools.removeVirtuals(c)
    # So that SIP's derived class is notified when wx deletes the item, see
    # src/cppowned_ex.cpp
    c.find('~wxSizerItem').isVirtual = True

    # This ctor is missing from the interface headers, but is needed by
    # wxSizer::Add(width, height, flags)
    P = etgtools.ParamDef
    c.find('wxSizerItem').overloads.append(etgtools.MethodDef(
        name='wxSizerItem', isCtor=True, klass=c, protection='public',
        items=[P(type='int', name='width'),
               P(type='int', name='height'),
               P(type='const wxSizerFlags&', name='flags')]))

    # ctors taking a sizer transfer ownership
    for m in c.find('wxSizerItem').all():
        if m.findItem('sizer'):
            m.find('sizer').transfer = True

    c.find('AssignSizer.sizer').transfer = True

    # userData args transfer ownership too, and we'll use wxPyUserData
    # instead of any wxObject
    for m in c.allItems():
        if isinstance(m, etgtools.MethodDef) and m.findItem('userData'):
            m.find('userData').transfer = True
            m.find('userData').type = 'wxPyUserData*'

    good = c.find('GetUserData')
    good.type = 'wxPyUserData*'
    good.setCppCode('return dynamic_cast<wxPyUserData*>(self->GetUserData());')

    # this has been deprecated for a while so go ahead and get rid of it
    c.find('SetSizer').ignore()

    c.addPrivateCopyCtor()

    #---------------------------------------------
    c = module.find('wxSizer')
    assert isinstance(c, etgtools.ClassDef)
    tools.fixSizerClass(c)
    c.addPrivateCopyCtor()
    c.addPrivateAssignOp()

    for func in c.findAll('Add') + c.findAll('Insert') + c.findAll('Prepend'):
        if func.findItem('sizer'):
            func.find('sizer').transfer = True
        if func.findItem('userData'):
            func.find('userData').transfer = True
            func.find('userData').type = 'wxPyUserData*'

    # Have the items created through wx.SizerItem rather than by wx
    for name in ['Add', 'Insert', 'Prepend']:
        for func in c.findAll(name):
            if _hasParam(func, 'item'):
                func.setCppCode_sip(tools.cppOwnedArgCode(
                    func, 'item', _itemCall(func, 'item')))
            else:
                func.setCppCode_sip(newSizerItemCode(func))
    c.find('AddSpacer').setCppCode_sip(addSpacerCode(c.find('AddSpacer')))
    for name in ['PrependSpacer', 'InsertSpacer']:
        func = c.find(name)
        func.setCppCode_sip(newSizerItemCode(func, [('ii', 'size, size')]))
    for name in ['AddStretchSpacer', 'PrependStretchSpacer', 'InsertStretchSpacer']:
        func = c.find(name)
        func.setCppCode_sip(newSizerItemCode(func, [('iii', '0, 0, prop')]))

    func = c.find('Replace').findOverload('newitem')
    func.setCppCode_sip(tools.cppOwnedArgCode(
        func, 'newitem', 'sipCpp->Replace(index, newitem)'))

    c.find('GetChildren').overloads = []
    c.find('GetChildren').noCopy = True

    # Needs wxWin 2.6 compatibility
    c.find('Remove').findOverload('(wxWindow *window)').ignore()

    # deprecated and removed
    c.find('SetVirtualSizeHints').ignore()

    c.addPyMethod('AddMany', '(self, items)',
        doc="""\
        :meth:`AddMany` is a convenience method for adding several items to a sizer
        at one time. Simply pass it a list of tuples, where each tuple
        consists of the parameters that you would normally pass to the :meth:`Add`
        method.
        """,
        body="""\
        for item in items:
            if not isinstance(item, (tuple, list)):
                item = (item, )
            self.Add(*item)
        """)

    # Overloads taking a wx.Size. These are MethodDefs rather than
    # addCppMethod_sip ones, since those release the GIL around the code.
    for name in ['Add', 'Prepend', 'Insert']:
        index = [P(type='size_t', name='index')] if name == 'Insert' else []
        size = P(type='const wxSize&', name='size')
        for params in [[P(type='int', name='proportion', default='0'),
                        P(type='int', name='flag', default='0'),
                        P(type='int', name='border', default='0'),
                        P(type='wxPyUserData*', name='userData', default='NULL',
                          transfer=True)],
                       [P(type='const wxSizerFlags&', name='flags')]]:
            m = etgtools.MethodDef(type='wxSizerItem*', name=name, klass=c,
                                   items=index + [size] + params,
                                   briefDoc=f"{name} a spacer using a :class:`Size` object.")
            m.setCppCode_sip(newSizerItemCode(
                m, [('ii', 'size->x, size->y')] +
                   [p.name for p in params if p.name != 'userData']))
            c.find(name).overloads.append(m)

    c.addPyMethod('__nonzero__', '(self)',
        doc="Can be used to test if the C++ part of the sizer still exists, with \n"
            "code like this::\n\n"
            "    if theSizer:\n"
            "        doSomething()",
        body="""\
        import wx.siplib
        return not wx.siplib.isdeleted(self)
        """)

    c.addPyMethod('__iter__', '(self)',
        doc = "A Python convenience method that allows Sizers to act as iterables that will yield their wx.SizerItems.",
        body = "for item in self.GetChildren(): yield item")

    c.addPyCode('Sizer.__bool__ = Sizer.__nonzero__') # For Python 3

    m = etgtools.MethodDef(type='void', name='RecalcSizes', argsString='()', isVirtual=True,
        briefDoc="This is a deprecated version of RepositionChildren()",
        detailedDoc=[dedent("""\
            This is a deprecated version of RepositionChildren() which doesn't take
            the minimal size parameter which is not needed for very simple sizers
            but typically is for anything more complicated, so prefer to override
            RepositionChildren() in new code.

            If RepositionChildren() is not overridden, this method must be
            overridden, calling the base class version results in an assertion
            failure.
            """)],
        )
    c.insertItemAfter(c.find('RepositionChildren'), m)


    #---------------------------------------------
    c = module.find('wxBoxSizer')
    tools.fixSizerClass(c)
    c.find('wxBoxSizer.orient').default = 'wxHORIZONTAL'
    c.find('AddSpacer').setCppCode_sip(addSpacerCode(c.find('AddSpacer')))


    #---------------------------------------------
    c = module.find('wxStaticBoxSizer')
    tools.fixSizerClass(c)
    c.find('wxStaticBoxSizer.orient').default = 'wxHORIZONTAL'


    #---------------------------------------------
    c = module.find('wxGridSizer')
    tools.fixSizerClass(c)

    c.addPyMethod('CalcRowsCols', '(self)',
        doc="""\
        CalcRowsCols() -> (rows, cols)

        Calculates how many rows and columns will be in the sizer based
        on the current number of items and also the rows, cols specified
        in the constructor.
        """,
        body="""\
        nitems = len(self.GetChildren())
        rows = self.GetRows()
        cols = self.GetCols()
        assert rows != 0 or cols != 0, "Grid sizer must have either rows or columns fixed"
        if cols != 0:
            rows = (nitems + cols - 1) / cols
        elif rows != 0:
            cols = (nitems + rows - 1) / rows
        return (rows, cols)
        """)

    #---------------------------------------------
    c = module.find('wxFlexGridSizer')
    tools.fixSizerClass(c)


    #---------------------------------------------
    c = module.find('wxStdDialogButtonSizer')
    tools.fixSizerClass(c)



    module.addPyCode("PySizer = wx.deprecated(Sizer, 'Use Sizer instead.')")

    module.addItem(tools.wxListWrapperTemplate('wxSizerItemList', 'wxSizerItem', module))


    #-----------------------------------------------------------------
    tools.doCommonTweaks(module)
    tools.runGenerators(module)


#---------------------------------------------------------------------------
if __name__ == '__main__':
    run()

