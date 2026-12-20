from bamcatests import base_test
import pifile
import prints


class TestOther(base_test.BasePifTest):

    def test_cgi_blister(self):
        ret = prints.cgi_blister('package', 'page', 'blister')
        self.assertOut(ret)

    def test_blister_region(self):
        ret = prints.blister_region(self.pif, 'R')
        self.assertOut(ret)

    def test_blister_region_year(self):
        self.pif.form = pifile.BaseForm(args=["region=U", "year=1983"])
        ret = prints.blister_region(self.pif, 'U')
        self.assertOut(ret)


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
