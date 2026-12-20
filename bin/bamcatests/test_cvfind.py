from bamcatests import base_test
import cvfind
import pifile


class TestCVFind(base_test.BasePifTest):

    def test_read_super_search_form(self):
        self.pif.form = pifile.BaseForm(args=["cname=austin", "body=green"])
        ret = cvfind.read_super_search_form(self.pif.form)
        self.assertEqual(ret['start'], 0)
        self.assertEqual(ret['varsq']['text_body'], ['green'])
        self.assertEqual(ret['mod_name'], ['austin'])


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
