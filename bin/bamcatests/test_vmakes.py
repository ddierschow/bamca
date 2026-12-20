from bamcatests import base_test
import vmakes


class TestVehicleMakes(base_test.BaseTest):

    def test_vmakes(self):
        self.assertIsNone(vmakes.cgi_makes_main('makes', args='verbose=1'))
        self.assertIsNone(vmakes.cgi_makes_main('makes', args='make=text text=austin submit=1'))
        self.assertIsNone(vmakes.cgi_makes_main('makes', args='make=unk text=austin submit=1'))
        self.assertIsNone(vmakes.cgi_makes_main('makes', args='make=unl text=austin submit=1'))
        self.assertIsNone(vmakes.cgi_makes_main('makes', args='make=isu see_the_models=1'))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
