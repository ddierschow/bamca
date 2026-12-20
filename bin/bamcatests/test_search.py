from bamcatests import base_test
import search


class TestSearch(base_test.BaseTest):

    def test_search(self):
        self.assertOut(search.cgi_run_search('search', args="query=austin submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=MB700 submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=MW800 submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=MI705 submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=MI205 submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=801 submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=SF01f submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=LR02c submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id=LS03c submit=1"))
        self.assertOut(search.cgi_run_search('search', args="id= submit=1"))
        self.assertOut(search.cgi_run_search('search', args="submit=1"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
