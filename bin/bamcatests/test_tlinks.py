from bamcatests import base_test
import tlinks


class TestLinks(base_test.BaseTest):

    def test_links(self):
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="verbose=1"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="page=clubs"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="page=dealers"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="page=mailorder"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="page=manuf"))
        # self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="page=other"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="page=rejects"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="id=3"))
        self.assertOut(tlinks.cgi_links('links', 'page', 'toylinks', args="id=517"))
        self.assertOut(tlinks.cgi_add_page('addlink', args="verbose=0"))
#    tlinks.edit_links('editor')


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
