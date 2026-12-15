import io
import unittest
import xml.etree.ElementTree as ET


# Doxygen 1.9.1 keeps constexpr in <type>, newer versions only set the
# constexpr attribute.
MEMBERDEF = """\
<memberdef kind="variable" prot="public" static="{static}" constexpr="yes" mutable="no">
  <type>{type}</type>
  <definition>{type} {name}</definition>
  <argsstring></argsstring>
  <name>{name}</name>
  <initializer>= 1</initializer>
  <briefdescription></briefdescription>
  <detaileddescription></detaileddescription>
</memberdef>
"""


class etgtools_extractors_Tests(unittest.TestCase):

    def setUp(self):
        from etgtools import extractors, sip_generator
        self.extractors = extractors
        self.sip_generator = sip_generator

    def element(self, type, name, static='no'):
        return ET.fromstring(MEMBERDEF.format(type=type, name=name, static=static))

    def test_constexprMemberVar(self):
        for type in ['constexpr int', 'int']:
            with self.subTest(type=type):
                var = self.extractors.MemberVarDef(self.element(type, 'Value', 'yes'))
                self.assertEqual(var.type, 'constexpr int')
                stream = io.StringIO()
                self.sip_generator.SipWrapperGenerator().generateMemberVar(var, stream, '')
                self.assertEqual(stream.getvalue().strip(), 'static const int Value;')

    def test_constexprGlobalVar(self):
        for type in ['constexpr long', 'long']:
            with self.subTest(type=type):
                var = self.extractors.GlobalVarDef(self.element(type, 'wxVALUE'))
                self.assertEqual(var.type, 'constexpr long')
                stream = io.StringIO()
                self.sip_generator.SipWrapperGenerator().generateGlobalVar(var, stream)
                self.assertEqual(stream.getvalue().strip(), 'const long wxVALUE;')


if __name__ == '__main__':
    unittest.main()
