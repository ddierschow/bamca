from bamcatests import base_test
import editor
import masses


class TestEditor(base_test.BasePifTest):

    def test_editor_ask(self):
        self.assertOut(editor.cgi_editor_main('editor', args="verbose=1"))

    def test_mass_ask(self):
        self.assertOut(masses.cgi_mass('editor', args="verbose=1"))


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
