from bamcatests import base_test
import matrix


class TestMatrix(base_test.BaseTest):

    def test_matrix1(self):
        self.assertOut(matrix.cgi_series_main('matrix', 'page', args='page=character verbose=1'))

    def test_matrix2(self):
        self.assertOut(matrix.cgi_series_main('matrix', 'page', args='page=coll64'))

    def test_matrix3(self):
        self.assertOut(matrix.cgi_series_main('matrix', 'page', args='page=mbhc verbose=1'))

    def test_matrix4(self):
        self.assertOut(matrix.cgi_series_main('matrix', 'page', args='page=premiere'))

    def test_matrix5(self):
        self.assertOut(matrix.cgi_series_main('matrix', 'page', args='verbose=1'))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
