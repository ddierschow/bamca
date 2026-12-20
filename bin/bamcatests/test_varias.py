from bamcatests import base_test
import varias


class TestVars(base_test.BaseTest):

    def test_vars(self):
        self.assertOut(varias.cgi_main('vars', args="mod=MB786"))
        self.assertOut(varias.cgi_main('vars', args="mod=MB001 var=08"))
        self.assertOut(varias.cgi_main('vars', args="mod=MB320 var=06a"))
        self.assertOut(varias.cgi_main('vars', args="mod=SF75a list=1"))
        self.assertOut(varias.cgi_main('vars', args="mod=MB741 var=01"))
        self.assertOut(varias.cgi_run_var_search(
            'search', args="casting=austin codes=1 base= codes=2 body=green interior= wheels= windows= cat= submit=1"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
