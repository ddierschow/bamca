#!/usr/local/bin/python
import cgihook  # noqa: F401
import busers
busers.cgi_change_password_main('user', dbedit='')
