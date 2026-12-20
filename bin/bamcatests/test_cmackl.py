from bamcatests import base_test
import cmackl


class TestMack(base_test.BasePifTest):

    def test_mack(self):
        self.assertIsNone(cmackl.cgi_mack_lineup('mack', args='see_the_models=1 verbose=1'))

    def test_mack_models(self):
        ret = cmackl.mack_models(self.pif, 55, 57, 'RW')
        self.assertEqual(ret[0][0], ('', 55, 'a'))
        self.assertEqual(len(ret), 9)


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
