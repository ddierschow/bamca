from bamcatests import base_test
import nontoy


class TestNonToy(base_test.BasePifTest):

    def test_biblio(self):
        self.assertOut(nontoy.cgi_biblio('bib', 'page', 'biblio', args="verbose=1 simple=1"))
        self.assertOut(nontoy.cgi_biblio('bib', 'page', 'biblio', args="page=bayarea sort=city"))

    def test_calendar(self):
        self.assertOut(nontoy.cgi_calendar('calendar', args="verbose=1"))

    def test_glossary(self):
        self.assertOut(nontoy.cgi_glossary_main('glossary', args="verbose=1"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
