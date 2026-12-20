#!/usr/local/bin/python
import cgihook  # noqa: F401
import busers
busers.cgi_register_main('user', dbedit='')
