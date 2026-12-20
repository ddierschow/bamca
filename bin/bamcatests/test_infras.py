from bamcatests import base_test
import infras


class TestInfras(base_test.BasePifTest):

    def test_index(self):
        self.pif.page_id = 'index'
        ret = infras.cgi_index(self.pif)
        self.assertOut(ret)

    def test_club(self):
        ret = infras.cgi_club_main(self.pif)
        self.assertOut(ret)

    def test_contact(self):
        ret = infras.cgi_contact_main(self.pif)
        self.assertOut(ret)

    def test_counts(self):
        ret = infras.cgi_counts_main(self.pif)
        self.assertOut(ret)

    def test_status(self):
        ret = infras.cgi_status_main(self.pif)
        self.assertOut(ret)

    def test_faq(self):
        self.pif.page_id = 'faq'
        ret = infras.cgi_faq_main(self.pif)
        self.assertOut(ret)

    def test_database(self):
        ret = infras.cgi_database(self.pif)
        self.assertOut(ret)

    def test_panel(self):
        self.set_privs('vuma')
        ret = infras.cgi_panel(self.pif)
        self.assertOut(ret)


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
