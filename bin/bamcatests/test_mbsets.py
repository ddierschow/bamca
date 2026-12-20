from bamcatests import base_test
import mbsets


class TestSets(base_test.BaseTest):

    def test_sets(self):
        self.assertOut(mbsets.cgi_sets_main('sets', 'page', args="verbose=1"))
        self.assertOut(mbsets.cgi_sets_main('sets', 'page', args="page=coll18"))
        self.assertOut(mbsets.cgi_sets_main('sets', 'page', args="page=coll43 set=1993"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
