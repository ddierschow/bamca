from bamcatests import base_test
import single


class TestSingle(base_test.BaseTest):

    def test_single(self):
        self.assertOut(single.cgi_show_single('single', args="verbose=1"))
        self.assertOut(single.cgi_show_single('single', args="id=MB001"))
        self.assertOut(single.cgi_show_single('single', args="id=RW01d"))
        self.assertOut(single.cgi_show_single('single', args="id=MB366 dir=pic/series pic=00l002 ref=matrix.mb2000 sub="))
        self.assertOut(single.cgi_show_single('single', args="id=SF02b"))
        self.assertOut(single.cgi_show_single('single', args="id=MB700 dir=pic/elseg pic=2006u57 ref=year.2006 sub="))
        self.assertOut(single.cgi_show_single('single', args="id=MB109"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
