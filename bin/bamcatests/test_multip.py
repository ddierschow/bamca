from bamcatests import base_test
import multip


class TestMultipack(base_test.BaseTest):

    def test_multipack(self):
        self.assertOut(multip.cgi_packs_main('packs', 'page', args="verbose=1"))
        self.assertOut(multip.cgi_packs_main('packs', 'page', args="page=5packs id=2000p55alu"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
