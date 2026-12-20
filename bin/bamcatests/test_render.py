from bamcatests import base_test
import basics
import config
import useful


class TestRender(base_test.BasePifTest):

    def setUp(self):
        super().setUp()
        self.pif = basics.get_page_info('matrix.matchcaps', args="verbose=0")
        self.pif.ren.verbose = True
        self.pif.ren.verbose = False

    def test_format_html(self):
        useful.msg._header_done_flag = False
        self.pif.ren.verbose = True
        self.assertIsNone(self.pif.ren.comment('foo'))
        self.pif.ren.verbose = False
        self.assertOut(self.pif.ren.format_html())

    def test_str(self):
        self.assertOut(str(self.pif.ren))

    def test_error_report(self):
        self.assertOut(self.pif.ren.error_report())

    def test_get_flags(self):
        self.assertTrue(isinstance(self.pif.ren.img.get_flags(), dict))

    def test_show_flag(self):
        self.assertOut(self.pif.ren.img.show_flag('US'))

    def test_find_image_file01(self):
        self.assertEqual(self.pif.ren.img.find_file(
            '', vars=None, prefix='', largest='l', pdir=config.ImgDir.MAN.rel), ('', ''))

    def test_find_image_file02(self):
        self.assertNotEqual(self.pif.ren.img.find_file(
            'mb001', vars=None, prefix='', largest='l', pdir=config.ImgDir.MAN.rel), ('', ''))

    def test_find_image_file03(self):
        self.assertNotEqual(self.pif.ren.img.find_file('bamca', vars=None, prefix='', art=True), ('', ''))

    def test_find_image_file04(self):
        self.assertNotEqual(self.pif.ren.img.find_file('BAMCA', vars=None, prefix='', art=True), ('', ''))

    def test_find_image_file05(self):
        self.assertEqual(self.pif.ren.img.find_file('bamca', vars=None, prefix=''), ('', ''))

    def test_find_image_file06(self):
        self.assertEqual(self.pif.ren.img.find_file('bamca.gif', vars=None, prefix=''), ('', ''))

    def test_find_image_file07(self):
        self.assertNotEqual(self.pif.ren.img.find_file(
            'MB001', vars='03', prefix='s', pdir=config.ImgDir.MAN.rel), ('', ''))

    def test_find_image_file08(self):
        self.assertNotEqual(self.pif.ren.img.find_file(
            'mb001', vars='03', nobase=True, prefix='s', pdir=config.ImgDir.MAN.rel), ('', ''))

    def test_find_image_file09(self):
        self.assertNotEqual(self.pif.ren.img.find_file(
            'mb001', vars=['03'], prefix='s', pdir=config.ImgDir.MAN.rel), ('', ''))

    def test_find_image_file10(self):
        self.assertNotEqual(self.pif.ren.img.find_file(
            'mb001', vars=['03'], nobase=True, prefix='s', pdir=config.ImgDir.MAN.rel), ('', ''))

    def test_comment(self):
        self.assertIsNone(self.pif.ren.comment('unittest'))
        self.pif.ren.verbose = True
        self.assertIsNone(self.pif.ren.comment('unittest'))
        self.pif.ren.verbose = False

    def test_format_checkbox(self):
        self.assertOut(self.pif.form.put_checkbox('foo', options=[('1', '1')], checked=[]))

    def test_format_radio(self):
        self.assertOut(self.pif.form.put_radio('bar', options=[('2', '2')], checked='', sep=''))

    def test_format_select(self):
        self.assertOut(self.pif.form.put_select('baz', options=['3'], selected='3', id='a'))

    def test_format_text_input(self):
        self.assertOut(self.pif.form.put_text_input('asdf', 10))
        self.assertOut(self.pif.form.put_text_input('asdf', maxlength=80, showlength=24, value='val'))

    def test_format_password_input(self):
        self.assertOut(self.pif.form.put_password_input('pass', maxlength=80, showlength=24, value=''))

    def test_format_hidden_input(self):
        self.assertOut(self.pif.form.put_hidden_input({'1': '2', '3': '4'}))
        self.assertOut(self.pif.form.put_hidden_input(a='2', c='4'))

    def test_format_button_up_down(self):
        self.assertOut(self.pif.form.put_button_up_down('updn'))

    def test_format_button_up_down_select(self):
        self.assertOut(self.pif.form.put_button_up_down_select('updn', vl=1))
        self.assertOut(self.pif.form.put_button_up_down_select('updn', vl=-1))

    def test_format_button_input_visibility(self):
        self.assertOut(self.pif.form.put_button_input_visibility('updn', collapsed=False))
        self.assertOut(self.pif.form.put_button_input_visibility('updn', collapsed=True))

    def test_format_button_input(self):
        self.assertOut(self.pif.form.put_button_input(bname="submit", also={}))
        self.assertOut(self.pif.form.put_button_input(bname="see the models", also={}))
        self.assertOut(self.pif.form.put_button_input(bname="unittest", name="no really", also={}))

    def test_format_text_button(self):
        self.assertOut(self.pif.form.put_text_button('see the models', also={}))
        self.assertOut(self.pif.form.put_text_button("submit", also={}))
        self.assertOut(self.pif.form.put_text_button("unittest", also={}))
        self.assertOut(self.pif.form.put_text_button("yodel", also={}))

    def test_format_button_reset(self):
        self.assertOut(self.pif.form.put_button_reset('thing'))

    # def test_set_button_comment(self):
    #     self.pif.ren.set_button_comment(self.pif, args=None)
    #     self.assertTrue(self.pif.ren.footer != '')
    #     self.pif.ren.set_button_comment(self.pif, args={'a': 1})
    #     self.assertTrue(self.pif.ren.footer != '')

    def test_format_image_art(self):
        pass  # self.assertOut(self.pif.ren.img.format_art('bamca', desc='', hspace=0, also={}))

    def test_format_image_flag(self):
        pass  # self.assertOut(self.pif.ren.img.format_flag('SE', name='', hspace=0, also={}))

    def test_format_image_optional(self):
        self.assertNotEqual(self.pif.ren.img.format_optional(
            'cs-13', alt=None, prefix='', suffix=None, pdir=None, also={}, vars=None, nopad=False), '')

    def test_format_image_required(self):
        self.assertNotEqual(self.pif.ren.img.format_required(
            'foo', alt=None, vars=None, prefix='', suffix=None, pdir=None, also={}, made=True), '')

    def test_format_image_sized(self):
        self.assertNotEqual(self.pif.ren.img.format_sized(
            'mb002', vars=None, largest='g', suffix=None, pdir=config.ImgDir.MAN.rel, required=False), '')

    def test_fmt_img_src(self):
        self.assertOut(self.pif.ren.img.format_src('pic/gfx/bamca.gif', alt=None, also={}))

    def test_fmt_img_check(self):
        pass  # self.assertOut(self.pif.ren.img.format_check('foo'))

    def test_fmt_img(self):
        self.pif.ren.verbose = True
        self.pif.ren.verbose = False
        self.assertNotEqual(self.pif.ren.img.format(
            'mb003', alt=None, vars=None, prefix='s', suffix=None, pdir=config.ImgDir.MAN.rel, largest=None, also={},
            made=True, required=False, pad=False), '')

    def test_fmt_no_pic(self):
        self.assertOut(self.pif.ren.img.format_no_pic(made=True, prefix=''))

    def test_fmt_opt_img(self):
        self.assertNotEqual(self.pif.ren.img.format_optional(
            'mb004', alt=None, prefix='s', suffix=None, pdir=config.ImgDir.MAN.rel, also={}, vars=None, nopad=False), '')

    def test_clear_cookie(self):
        self.assertOut(self.pif.ren.secure.clear_cookie(keys=[]))

    def test_cookie_domain(self):
        pass  # self.assertOut(self.pif.ren.secure.cookie_domain())

    def test_make_cookie(self):
        pass  # self.assertOut(self.pif.ren.secure.make_cookie(id, privs, expires=6000))

    def test_get_cookies(self):
        self.assertOut(self.pif.ren.secure.get_cookies())


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
