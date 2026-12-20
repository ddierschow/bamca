import os
import unittest
from unittest import main  # noqa: F401

import basics


class BaseTest(unittest.TestCase):

    def setUp(self):
        os.putenv('SERVER_NAME', 'www.bamca.org')
        os.putenv('LOG_LEVEL', 'CRITICAL')

    def assertOut(self, result):
        self.assertNotEqual(result, '')


class BasePifTest(BaseTest):

    def setUp(self):
        super().setUp()
        self.pif = basics.get_page_info('editor', args="verbose=0")
        self.pif.privs = set(list('vum'))

    def set_privs(self, privs):
        self.pif.privs = set(list(privs))
