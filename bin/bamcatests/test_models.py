from bamcatests import base_test
import models


class TestModels(base_test.BasePifTest):

    def test_make_man_item(self):
        ret = self.pif.dbh.make_man_item(self.pif.dbh.fetch_casting('MB001'))
        self.assertEqual(ret.id, 'MB001')
        self.assertIn('Challenger', ret.name)
        self.assertEqual(ret.model_type, 'SF')

    def test_make_var_item(self):
        pass  # ret = self.pif.dbh.make_var_item(var, dets=None, vs=None)

    def test_make_pack_item(self):
        pass  # ret = self.pif.dbh.make_pack_item(pack)

    def test_make_pack_model_item(self):
        pass  # ret = self.pif.dbh.make_pack_model_item(mod)

    def test_make_line_item(self):
        pass  # ret = self.pif.dbh.make_line_item(mod)

    def test_make_mat_item(self):
        pass  # ret = self.pif.dbh.make_mat_item(mod, sec=None)

    def test_make_vs_item(self):
        pass  # ret = self.pif.dbh.make_vs_item(vs)

    def test_make_pub_item(self):
        pass  # ret = self.pif.dbh.make_pub_item(mod)

    def test_make_page_item(self):
        pass  # ret = self.pif.dbh.make_page_item(page)

    def test_make_sec_item(self):
        pass  # ret = self.pif.dbh.make_sec_item(sec)

    def test_make_link_line_item(self):
        pass  # ret = self.pif.dbh.make_link_line_item(mod)

    def test_make_box_type_item(self):
        pass  # ret = self.pif.dbh.make_box_type_item(bt)

    def test_user_item(self):
        user = self.pif.dbh.fetch_user(id=7)
        user = models.UserItem(user)
        self.assertIsInstance(user, models.UserItem)
        self.assertEqual(user.name, 'mrtwister')


if __name__ == '__main__':  # pragma: no cover
    base_test.main()
