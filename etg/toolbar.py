#---------------------------------------------------------------------------
# Name:        etg/toolbar.py
# Author:      Robin Dunn
#
# Created:     07-Mar-2012
# Copyright:   (c) 2012-2020 by Total Control Software
# License:     wxWindows License
#---------------------------------------------------------------------------

import etgtools
import etgtools.tweaker_tools as tools
from etgtools.extractors import ExtractorError
from textwrap import dedent, indent

PACKAGE   = "wx"
MODULE    = "_core"
NAME      = "toolbar"   # Base name of the file to generate to for this script
DOCSTRING = ""

# The classes and/or the basename of the Doxygen XML files to be processed by
# this script.
ITEMS  = [ "wxToolBarToolBase",
           "wxToolBarTool",
           "wxToolBar",
           ]

#---------------------------------------------------------------------------

def toolCode(func):
    """
    Code for a wxToolBar method that adds a tool, which has the tool created
    through wx.ToolBarTool rather than by wx and then adds it with the
    AddTool() or InsertTool() overload taking a tool.
    """
    params = {p.name: p for p in func.items}
    item = 'tool' if 'tool' in params else 'newItem'
    if func.name.startswith('Insert'):
        call = f'sipCpp->InsertTool(pos, {item})'
    else:
        call = f'sipCpp->AddTool({item})'
    if 'tool' in params:
        return tools.cppOwnedArgCode(func, 'tool', call)

    def param(*names, default):
        for n in names:
            if n in params:
                return n
        return default

    tbar = ('D', 'sipCpp, sipType_wxToolBar, NULL')
    if 'control' in params:
        # The same checks as wxToolBarBase::InsertControl()
        code = tools.cppOwnedItemCode(func, 'wxToolBarTool', [tbar, 'control', 'label'], call)
        code = code.replace('if (PyErr_Occurred()) sipIsErr = 1;\n', '')
        return dedent("""\
            if (!control)
                wxFAIL_MSG("toolbar: can't insert null control");
            else if (control->GetParent() != sipCpp)
                wxFAIL_MSG("control must have toolbar as parent");
            else {
            """) + indent(code, '    ') + '}\nif (PyErr_Occurred()) sipIsErr = 1;\n'

    noBitmap = ('D', '&noBitmap, sipType_wxBitmapBundle, NULL')
    init = ''
    if func.name.endswith(('Separator', 'StretchableSpace')):
        toolId = ('i', 'wxID_SEPARATOR')
        kind = 'wxITEM_SEPARATOR'
        if func.name.endswith('StretchableSpace'):
            init = 'newItem->MakeStretchable();'
    else:
        toolId = 'toolId'
        kind = 'kind' if 'kind' in params else 'wxITEM_NORMAL'
        if func.name.endswith('CheckTool'):
            kind = 'wxITEM_CHECK'
        elif func.name.endswith('RadioTool'):
            kind = 'wxITEM_RADIO'
        if not func.name.startswith('Insert'):
            # wxToolBarBase::DoAddTool() does this too
            init = 'sipCpp->InvalidateBestSize();'
    # The args for wxToolBarTool(tbar, toolId, label, bmpNormal, bmpDisabled,
    # kind, clientData, shortHelp, longHelp), with clientData set afterwards
    ctorArgs = [
        tbar,
        toolId,
        param('label', default=('s', '""')),
        param('bitmap', 'bitmap1', default=noBitmap),
        param('bmpDisabled', default=noBitmap),
        ('F', f'{kind}, sipType_wxItemKind'),
        ('S', 'Py_None'),
        param('shortHelp', default=('s', '""')),
        param('longHelp', default=('s', '""')),
    ]
    userData = ('clientData', 'SetClientData') if 'clientData' in params else False
    return ('wxBitmapBundle noBitmap;\n' +
            tools.cppOwnedItemCode(func, 'wxToolBarTool', ctorArgs, call, userData, init))


def run():
    # Parse the XML file(s) building a collection of Extractor objects
    module = etgtools.ModuleDef(PACKAGE, MODULE, NAME, DOCSTRING)
    etgtools.parseDoxyXML(module, ITEMS)

    #-----------------------------------------------------------------
    # Tweak the parsed meta objects in the module object as needed for
    # customizing the generated code and docstrings.


    # Use wxPyUserData for the clientData values instead of a plain wxObject
    def _fixClientData(c):
        for item in c.allItems():
            if isinstance(item, etgtools.ParamDef) and item.name == 'clientData':
                item.type = 'wxPyUserData*'
                item.transfer = True


    #---------------------------------------------
    c = module.find('wxToolBarToolBase')
    assert isinstance(c, etgtools.ClassDef)
    c.abstract = True
    tools.removeVirtuals(c)
    _fixClientData(c)

    # Switch all wxToolBarBase to wxToolBar
    for item in c.allItems():
        if isinstance(item, etgtools.ParamDef) and item.name == 'tbar':
            item.type = 'wxToolBar*'

    c.find('GetToolBar').ignore()
    c.addCppMethod('wxToolBar*', 'GetToolBar', '()',
        doc="Return the toolbar this tool is a member of.",
        body="""\
            return (wxToolBar*)self->GetToolBar();
            """)

    gcd = c.find('GetClientData')
    gcd.type = 'wxPyUserData*'
    gcd.setCppCode('return dynamic_cast<wxPyUserData*>(self->GetClientData());')

    c.find('SetDropdownMenu.menu').transfer = True


    #---------------------------------------------
    c = module.find('wxToolBarTool')
    assert isinstance(c, etgtools.ClassDef)
    c.addPrivateCopyCtor()
    _fixClientData(c)
    # So that SIP's derived class is notified when wx deletes the tool, see
    # src/cppowned_ex.cpp
    c.addDtor('public', isVirtual=True)

    ctor = c.find('wxToolBarTool').findOverload('bmpNormal')
    for name, default in [('bmpDisabled', 'wxNullBitmap'), ('kind', 'wxITEM_NORMAL'),
                          ('clientData', 'NULL'), ('shortHelp', 'wxEmptyString'),
                          ('longHelp', 'wxEmptyString')]:
        ctor.find(name).default = default


    #---------------------------------------------
    c = module.find('wxToolBar')
    tools.fixWindowClass(c)
    tools.ignoreConstOverloads(c)
    _fixClientData(c)
    module.addGlobalStr('wxToolBarNameStr', c)

    gcd = c.find('GetToolClientData')
    gcd.type = 'wxPyUserData*'
    gcd.setCppCode('return dynamic_cast<wxPyUserData*>(self->GetToolClientData(toolId));')

    # Conform the help text parameters.
    m = c.find('AddTool')
    for method in m.all():
        for helper in ('shortHelp', 'longHelp'):
            try:
                param = method.find("{}String".format(helper))
                param.name = helper
            except ExtractorError:
                pass

    # Have the tools created through wx.ToolBarTool rather than by wx, see
    # src/cppowned_ex.cpp
    for name in ['Tool', 'CheckTool', 'RadioTool', 'Control', 'Separator',
                 'StretchableSpace']:
        for func in c.findAll('Add' + name) + c.findAll('Insert' + name):
            func.setCppCode_sip(toolCode(func))
    c.find('RemoveTool').transferBack = True

    c.find('OnLeftClick').ignore()
    c.find('OnMouseEnter').ignore()
    c.find('OnRightClick').ignore()
    c.find('OnLeftClick').ignore()

    c.find('SetDropdownMenu.menu').transfer = True


    # Add some deprecated methods to aid with Classic compatibility.
    # TODO: Which others are commonly enough used that they should be here too?
    c.addPyMethod('AddSimpleTool', '(self, toolId, bitmap, shortHelpString="", longHelpString="", isToggle=0)',
        doc='Old style method to add a tool to the toolbar.',
        deprecated='Use :meth:`AddTool` instead.',
        body="""\
            kind = wx.ITEM_NORMAL
            if isToggle: kind = wx.ITEM_CHECK
            return self.AddTool(toolId, '', bitmap, wx.NullBitmap, kind,
                                shortHelpString, longHelpString)
            """)
    c.addPyMethod('AddLabelTool',
                  '(self, id, label, bitmap, bmpDisabled=wx.NullBitmap, kind=wx.ITEM_NORMAL,'
                  ' shortHelp="", longHelp="", clientData=None)',
        doc='Old style method to add a tool in the toolbar.',
        deprecated='Use :meth:`AddTool` instead.',
        body="""\
            return self.AddTool(id, label, bitmap, bmpDisabled, kind,
                                shortHelp, longHelp, clientData)
            """)

    c.addPyMethod('InsertSimpleTool', '(self, pos, toolId, bitmap, shortHelpString="", longHelpString="", isToggle=0)',
        doc='Old style method to insert a tool in the toolbar.',
        deprecated='Use :meth:`InsertTool` instead.',
        body="""\
            kind = wx.ITEM_NORMAL
            if isToggle: kind = wx.ITEM_CHECK
            return self.InsertTool(pos, toolId, '', bitmap, wx.NullBitmap, kind,
                                   shortHelpString, longHelpString)
            """)
    c.addPyMethod('InsertLabelTool',
                  '(self, pos, id, label, bitmap, bmpDisabled=wx.NullBitmap, kind=wx.ITEM_NORMAL,'
                  ' shortHelp="", longHelp="", clientData=None)',
        doc='Old style method to insert a tool in the toolbar.',
        deprecated='Use :meth:`InsertTool` instead.',
        body="""\
            return self.InsertTool(pos, id, label, bitmap, bmpDisabled, kind,
                                   shortHelp, longHelp, clientData)
            """)




    #-----------------------------------------------------------------
    tools.doCommonTweaks(module)
    tools.runGenerators(module)


#---------------------------------------------------------------------------
if __name__ == '__main__':
    run()

