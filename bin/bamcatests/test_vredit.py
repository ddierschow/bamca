from bamcatests import base_test
import vredit


class TestVarEdit(base_test.BaseTest):

    def test_vedit(self):
        self.assertOut(vredit.cgi_handle_form('vars', args="d=src/mbxf s=MW990 n=100"))
        self.assertOut(vredit.cgi_handle_form('vars', args="d=src/mbxf f=MW713"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
