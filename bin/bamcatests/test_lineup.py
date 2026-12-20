from bamcatests import base_test
import lineup


class TestYear(base_test.BasePifTest):

    def test_lineup(self):
        self.assertIsNone(lineup.cgi_main('year', 'year', args='verbose=0'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1960 region=U hidden=1 submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1971 region=U nyears=2 submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1984 region=B submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1988 region=D submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1991 region=A submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1997 region=L unroll=1 submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=1999 region=D large=1 submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=2000 region=A submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=2006 region=A unroll=1 hidden=1 submit=1'))
        self.assertIsNone(lineup.cgi_main('year', 'year', args='year=2013 region=U submit=1 verbose=1'))
        self.assertIsNotNone(self.pif)
        # self.assertOut(lineup.text_main(pif))
        # self.assertTrue(lineup.picture_count(pif, 'U', 2012) != None)
        self.assertIsNone(lineup.cgi_main('year', 'year', args='n=1 num=5 syear=1971 region=U enum= eyear=1980 submit=1'))
        self.assertIsNone(lineup.cgi_main(
            'year', 'year', args='n=1 num=5 syear=1971 region=U prodpic=1 enum=15 eyear=1980 submit=1'))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
