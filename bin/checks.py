#!/usr/local/bin/python


if __name__ == '__main__':
    # import updcommits
    # updcommits.write_php_config_file()
    # updcommits.write_jinja2_config_file()

    import glob
    f = glob.glob('*.py')
    imports = ''.join([f'''    def testImport{x[:-3].capitalize()}(self):\n        import {x[:-3]}  # noqa\n\n'''
                       for x in sorted(f)])
    open('bamcatests/test_import.py', 'w').write(
        "import unittest\n\n# this file is auto generated.  do not modify.\n\n\n"
        "class TestImports(unittest.TestCase):\n    def setUp(self):\n        pass\n\n"
        f"{imports}"
        "\nif __name__ == '__main__':  # pragma: no cover\n    unittest.main()\n"
    )

    import unittest
    print("Running unittests.")
    ret = unittest.TextTestRunner(verbosity=1, buffer=1).run(unittest.TestLoader().discover('.'))
