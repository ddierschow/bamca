#!/usr/local/bin/python

import sys
sys.path.append("../bin")

import cgi
import os
import basics
import useful

if __name__ == '__main__':
    pwd = os.getcwd()
    pif = basics.get_page_info('editor')
    content = useful.dump_dict("Globals", globals()) + '<p>\n'
    content += useful.dump_dict("Basics", basics.__dict__) + '<p>\n'
    content += useful.dump_dict("PIF", pif.__dict__) + '<p>\n'
    content += useful.dump_dict("Render", pif.ren.__dict__) + '<p>\n'
    '''
FieldStorage/MiniFieldStorage has no direct replacement, but can typically be replaced by using
multipart (for POST and PUT requests) or

# import sys, os, multipart
#
# environ = dict(os.environ.items())
# environ['wsgi.input'] = sys.stdin.buffer
# forms, files = multipart.parse_form_data(environ)

urllib.parse.parse_qsl (for GET and HEAD requests)
    '''
    if os.environ.get('REQUEST_METHOD') == 'POST':
        cgi_form = cgi.FieldStorage()
        post = '\n'.join([f'{key}: {str(cgi_form[key].field)}' for key in cgi_form])
        content += f'POST {post}<p>\n'
    content += '<hr><form method="post">\n'
    content += pif.form.put_button_input('reset') + '\n'
    content += pif.form.put_button_input('submit') + '\n'
    content += pif.form.put_button_input('yodel') + '\n'
    content += pif.form.put_text_input('thing', 24) + '\n'
    content += '</form>\n'
    print(pif.ren.format_template('blank.html', content=content))
