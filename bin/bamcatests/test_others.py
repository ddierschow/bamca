from bamcatests import base_test
import others


class TestOther(base_test.BasePifTest):

    def test_compare(self):
        ret = others.cgi_compare_main('compare', args='verbose=1')
        self.assertOut(ret)

    def test_errors(self):
        self.pif.page_id = 'errors'
        ret = others.errors(self.pif)
        self.assertOut(ret)

    def test_prepro(self):
        self.pif.page_id = 'prepro'
        ret = others.prepro(self.pif)
        self.assertOut(ret)

    def test_code2(self):
        self.pif.page_id = 'code2'
        ret = others.code2(self.pif)
        self.assertOut(ret)

    def test_plant(self):
        self.pif.page_id = 'plant'
        ret = others.plants(self.pif)
        self.assertOut(ret)

    def test_custom(self):
        self.pif.page_id = 'custom'
        ret = others.custom(self.pif)
        self.assertOut(ret)


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
