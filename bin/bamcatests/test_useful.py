from bamcatests import base_test
import useful


class TestUseful(base_test.BaseTest):

    def test_plural(self):
        pass  # self.assertEqual(useful.plural(thing), '')

    def test_bit_list(self):
        pass  # self.assertEqual(useful.bit_list(val, format="{:02x}"), '')

    def test_search_match(self):
        pass  # self.assertEqual(useful.search_match(sobj, targ), '')


class TestFormatter(base_test.BaseTest):

    def test_img_src(self):
        pass  # self.assertEqual(useful.fmt.img_src(pth, alt=None, also={}), '')

    def test_format_link(self):
        self.assertNotEqual(useful.fmt.link(
            '.?z=1', '.', args={'a': '1'}, nstyle={'class': 'foo'}, also={}), '')
        self.assertOut(useful.fmt.link('.', '.', args={'a': '1'}, nstyle={'class': 'foo'}, also={}))
        self.assertOut(useful.fmt.link('.', '', args={'a': '1'}, nstyle={'class': 'foo'}, also={}))
        self.assertOut(useful.fmt.link('', '.', args={'a': '1'}, nstyle={'class': 'foo'}, also={}))
        self.assertOut(useful.fmt.link('', '.', args={'a': '1'}, nstyle={'class': 'foo'}, also={'a': '1'}))

    def test_format_button(self):
        self.assertOut(useful.fmt.button('pictures', '', args={}, also={}, lalso={}))

    def test_also(self):
        pass  # self.assertEqual(useful.fmt.also(also={}, style={}), '')


class TestFile(base_test.BaseTest):

    def test_read_dir(self):
        pass  # self.assertEqual(useful.fil.read_dir(patt, tdir), '')

    def test_root_ext(self):
        self.assertEqual(useful.fil.root_ext('foo'), ('foo', ''))
        self.assertEqual(useful.fil.root_ext('foo.bar'), ('foo', 'bar'))

    def test_clean_name(self):
        pass  # self.assertEqual(useful.fil.clean_name(f, morebad=''), '')

    def test_is_good(self):
        pass  # self.assertEqual(useful.fil.is_good(fname, v=Equal), '')

    def test_file_mover(self):
        pass  # self.assertEqual(useful.fil.mover(src, dst, mv=False, ov=False, inc=False, trash=False), '')

    def test_file_move(self):
        pass  # self.assertEqual(useful.fil.move(src, dst, ov=False, trash=False), '')

    def test_file_delete(self):
        pass  # self.assertEqual(useful.fil.delete(src, trash=False), '')

    def test_file_copy(self):
        pass  # self.assertEqual(useful.fil.copy(src, dst, trash=False), '')


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
