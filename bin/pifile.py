#!/usr/local/bin/python

import cgi
import datetime
import html
import itertools
import os
import sys
import time
import uuid

import config
import crawls
import dbhand
import logger
import mbdata
import render
import secure
import useful

if os.getenv('REQUEST_METHOD'):  # is this apache?  # pragma: no cover
    import cgitb
    cgitb.enable()

# The file environ.py modifies the environment upon first import.
# It sets PYTHON_EGG_CACHE; it adds /usr/local/bin to PATH;
# and it sets DOCUMENT_ROOT and SERVER_NAME if this is being run
# from the command line.  Since those change based on environment,
# environ.py has not been checked into github.
import enviro  # noqa


class BaseForm(object):
    def __init__(self, cgi_form=None, args=None, initform=None):
        '''Reads the cgi form and puts it into this object.'''
        if initform:
            self.form = initform
            return
        form = dict()
        if 'REQUEST_METHOD' in os.environ:  # is this apache?
            for key in cgi_form:
                field = cgi_form[key]
                if isinstance(field, list):
                    form.setdefault(key, list())
                    form[key].extend([elem.value for elem in field])
                elif key.endswith('.x'):
                    key_root = key[:-2]
                    if key_root + '.y' in cgi_form:
                        form[key_root] = (field.value, cgi_form[key_root + '.y'].value)
                    else:
                        form[key] = field.value
                elif key.endswith('.y'):
                    if key[:-2] + '.x' not in cgi_form:
                        form[key] = field.value
                elif hasattr(field, 'filename') and field.filename:
                    form[key + '.name'] = field.filename
                    form[key] = field.file.read() if field.file else None
                else:
                    form[key] = field.value

        else:
            for fl in args:
                if '=' in fl:
                    spl = fl.split('=')
                    form[spl[0]] = spl[1]
                else:
                    form[fl] = True
        self.form = form

    def __repr__(self):
        return self.form.__repr__()

    def __str__(self):
        return self.form.__str__()

    def __len__(self):
        return self.form.__len__()

    def __iter__(self):
        return self.form.__iter__()

    def __contains__(self, x):
        return self.form.__contains__(x)

    def items(self):
        return self.form.items()

    def set_val(self, key, val):
        self.form[key] = val

    def default(self, key, val):
        self.form.setdefault(key, val)

    def delete(self, key):
        if key in self.form:
            del self.form[key]

    def change_key(self, oldkey, newkey):
        if oldkey in self.form:
            self.form[newkey] = self.form[oldkey]
            self.delete(oldkey)

    def has(self, key):
        return key in self.form

    def has_any(self, keys):
        return any([key in self.form for key in keys])

    def get_form(self):
        return self.form

    @staticmethod
    def clean(val, other=None):
        other = ';|' if other is None else other
        return ''.join([x for x in str(val) if x >= ' ' and x <= '~' and x not in other])

    def get(self, key, defval=None):
        return self.form.get(key, defval)

    def get_int(self, key, defval=0):
        try:
            return int(self.form[key])
        except Exception:
            return int(defval)

    def get_bool(self, key, defval=False):
        try:
            return bool(int(self.form[key]))
        except Exception:
            return bool(defval)

    def get_exists(self, key):
        return key in self.form

    def get_raw(self, key, defval=''):
        # only use this for trusted inputs
        try:
            return self.form[key]
        except Exception:
            return str(defval)

    def get_str(self, key, defval='', other=None, raw=False):
        try:
            if raw:
                return self.form[key]
            return self.clean(self.form[key], other=other)
        except Exception:
            return str(defval)

    def get_dir(self, key, defval=''):
        val = self.get_str(key, defval)
        return config.ImgDir.get_by_short(val, val)

    def get_alnum(self, key, defval=''):
        return mbdata.illegal_form_re.sub('', self.get_str(key, defval))

    def get_stru(self, key, defval=''):
        return self.get_str(key, defval).upper()

    def get_strl(self, key, defval=''):
        return self.get_str(key, defval).lower()

    def get_radio(self, key, value):
        return self.get_str(key) == value

    def get_id(self, key, limit=99, defval=''):
        try:
            return useful.clean_id(self.form[key], limit)
        except Exception:
            return useful.clean_id(defval, limit)

    def get_list(self, key=None, start=None, defval=None):
        ret = list()
        if key:
            val = self.form.get(key, defval)
            if isinstance(val, list):
                ret.extend(val)
            elif val is not None:
                ret.append(val)
        if start:
            ret.extend([(x[len(start):], self.get_str(x)) for x in self.keys(start=start)])
        return ret

    def get_list_by_value(self, start, values):
        # there is a super special carveout for the redirect.
        if any([(start + x) in self.form for x in values]):
            dest = {x: list(self.form.get(start + x, '')) for x in values}
        else:
            dest = {x: list() for x in values}
            for key in self.keys(start=start + '_'):
                val = self.get_str(key)
                dest[val] += key[-1]
        return dest

    def get_bits(self, key, start=None, base=16, defval=0):
        val = self.get_list(key, start, '0')
        return sum([int(x, base) for x in val]) if val else defval

    def get_flags(self, root):
        retval = {}
        for k, v in self.form.items():
            if k.startswith(root):
                if isinstance(v, list):  # NOT MY PROBLEM but ok
                    v = v[0]
                retval.setdefault(v, '')
                retval[v] += k[len(root):]
        return retval

    def keys(self, keylist=None, start='', end='', has='', prune='', sort=None):
        keylist = [(x[len(prune):] if prune and x.startswith(prune) else x)
                   for x in (keylist or self.form.keys())
                   if (x.startswith(start) and x.endswith(end) and has in x)]
        if sort is True:
            keylist.sort()
        elif sort:
            keylist.sort(key=sort)
        return keylist

    def roots(self, start='', end='', has=''):
        if end:
            return [x[len(start):-len(end)] for x in self.keys(start=start, end=end, has=has)]
        return [x[len(start):] for x in self.keys(start=start, end=end, has=has)]

    def get_dict(self, keylist=None, start='', end='', raw=False):
        lstart = len(start) if start else None
        lend = -len(end) if end else None
        return {key[lstart:lend]: self.get_str(key, raw=raw) for key in self.keys(keylist, start=start, end=end)}

    def find(self, field):
        return [key for key in self.form if key == field or key.startswith(field + '.')]

    def reformat(self, fields, blanks=True):
        if blanks:
            return '&'.join([f'{x}={self.get_str(x)}' for x in fields])
        return '&'.join([f'{x}={self.get_str(x)}' for x in fields if self.form.get(x)])

    def where(self, cols=None, prefix=""):
        wheres = list()
        for col in cols if cols else self.form.keys():
            if prefix + col in self.form:
                wheres.append(col + "='" + str(self.get_str(prefix + col)) + "'")
        return ' and '.join(wheres)

    def search(self, key):
        obj = self.get_alnum(key, "").split()
        nob = []
        col = ''
        for w in obj:
            if col:
                col = f'{col} {w}'
                if col[-1] == '"':
                    nob.append(col[1:-1])
                    col = ''
            elif w[0] == '"' and w[-1] != '"':
                col = w
            else:
                nob.append(w)
        if col:
            nob.append(col[1:])
        return nob

    def checks(self, *args):
        return [self.get_bool(x) for x in args]

    # -- make them forms

    def put_form_start(self, action=None, name=None, method=None, enctype=None, also={}, token=None):
        args = f' action="{action}"' if action else ''
        args += f' name="{name}"' if name else ''
        args += f' method="{method}"' if method else ''
        args += f' enctype="{enctype}"' if enctype else ''
        args += useful.fmt.also(also)
        return f'<form{args}>\n' + (self.put_form_token(token) if token else '')

    @staticmethod
    def put_form_end():
        return '</form>\n'

    @staticmethod
    def put_form_token(token, name="token"):
        return f'<input type="hidden" name="{name}" value="{token}">\n'

    @staticmethod
    def put_checkbox(name, options, checked=[], sep='\n', id=''):
        id = id or name
        return sep.join([(
            '<nobr><input type="checkbox" '
            f'name="{name}" value="{x[0]}" id="{id}{x[0]}"{" CHECKED" if x[0] in checked else ""}> '
            f'<label for="{id}{x[0]}">{x[1]}</label></nobr>') for x in options])

    @staticmethod
    def put_radio(name, options, checked='', sep='\n', id=None):
        return ''.join([(
            f'<input type="radio" id="{id}{x[0]}" name="{name}" value="{x[0]}"{" CHECKED" if x[0] == checked else ""}> '
            f'<label for="{id}{x[0]}">{x[1]}</label>{sep}')
            if x else sep for x in options])

    def put_select_country(self, name, selected='', id=None):
        return self.put_select(name, mbdata.Country.select(), selected='', id=None, blank='')

    @staticmethod
    def put_select(name, options, selected='', blank=None, also={}, id=None):
        id = f' id={id}' if id else ''
        ostr = f'<select name="{name}"{useful.fmt.also(also)}{id}>'
        if blank is not None:
            ostr += f'<option value=""{' SELECTED' if selected == '' else ''}>{blank}\n'
        for option in options:
            k, v = (option, option) if isinstance(option, str) else option
            ostr += f'<option value="{k}"{" SELECTED" if k == selected else ""}>{v}\n'
        ostr += '</select>'
        return ostr

    def put_select_year(self, name, fid, defval, mn, mx):
        return (
            f"{self.put_select(name, [(x, x) for x in range(mx, mn - 1, -1)], selected=defval, blank=None, id=fid)}"
            f"{self.put_button_up_down_select(fid)}"
        )

    def put_select_up_down(self, name, options, selected='', blank=None, also={}, id=None, udjs=''):
        return (
            f"{self.put_select(name, options, selected=selected, blank=blank, also=also, id=id)}"
            f"{self.put_button_up_down_select(id, js=udjs)}"
        )

    def put_number_input(self, name, id, width, minval, maxval, defval='', js="", cl=""):
        return (
            f'<input type="text" name="{name}" size="{width}" id="{id}"' +
            (f' value="{defval}"' if defval else '') + (f' {js}' if js else '') + '>\n' +
            self.put_button_up_down_limit(id, minval, maxval, cl=cl)
        )

    @staticmethod
    def put_text_input(name, maxlength, showlength=24, value='', id=None, also={}, sep='\n'):
        value = value or ''
        id = f' id={id}' if id else ''
        # showlengh = min(maxlength, showlength)
        return (
            f'<input name="{name}" type="text" size="{min(showlength, maxlength)}" maxlength="{maxlength}" '
            f'value="{html.escape(str(value), True)}"{useful.fmt.also(also)}{id}>{sep}')

    @staticmethod
    def put_textarea_input(name, showlength=128, showheight=4, value=''):
        value = '' or html.escape(str(value), True)
        return f'<textarea name="{name}" cols="{showlength}" rows="{showheight}">{value}</textarea>\n'

    @staticmethod
    def put_password_input(name, maxlength=80, showlength=24, value=''):
        return (
            f'<input name="{name}" type="text" '
            f'size="{min(showlength, maxlength)}" maxlength="{maxlength}" value="{value}">\n')

    @staticmethod
    def put_hidden_input(*values, **kvalues):
        ret = [f'<input type="hidden" name="{k}" value="{v}">\n' for k, v in kvalues.items()]
        for value in values:
            ret += [f'<input type="hidden" name="{k}" value="{v}">\n' for k, v in value.items()]
        return ''.join(ret)

    @staticmethod
    def put_file_input(name, maxlength, showlength=24, also={}):
        return f'<input name="{name}" type="file" size={showlength} maxlength={maxlength}>\n'

    # -- buttons

    def put_button_up_down(self, field):
        return (
            f'<a onclick="incrfield({field}, 1);">{self.put_fa("UP")}</a>'
            f'<a onclick="incrfield({field},-1);">{self.put_fa("DOWN")}</a>')

    def put_button_up_down_limit(self, field, mn, mx, cl=''):
        return ''.join([f'<a onclick="{cl};{x}</a>\n' for x in [
            f"settnum('{field}', {mx});\">{self.put_fa('TOP')}",
            f"\" onmousedown=\"toggleOnNum('{field}', 1,{mn},{mx});\" onmouseup=\"toggleOff();\">{self.put_fa('UP')}",
            f"\" onmousedown=\"toggleOnNum('{field}',-1,{mn},{mx});\" onmouseup=\"toggleOff();\">{self.put_fa('DOWN')}",
            f"settnum('{field}', {mn});\">{self.put_fa('BOTTOM')}"]])

    @staticmethod
    def put_fa(title):
        fas = {
            "TOP": useful.sym.angle(up=True, double=True),
            "UP": useful.sym.angle(up=True, double=False),
            "DOWN": useful.sym.angle(up=False, double=False),
            "BOTTOM": useful.sym.angle(up=False, double=True),
        }
        return f'  <div class="textbutton textupdown">{fas[title]}</div>'

    def put_button_up_down_select(self, id, vl=1, js=''):

        def tog_on_sel(vl):
            return f"toggleOnSel('{id}',{-1 if vl > 0 else 1})"

        return (
            f'''<a onclick="setbsel('{id}');{js}">{self.put_fa("TOP")}</a>\n'''
            f'''<a onmousedown="{tog_on_sel(vl)};{js}" onmouseup="toggleOff();">{self.put_fa("UP")}</a>\n'''
            f'''<a onmousedown="{tog_on_sel(-vl)};{js}" onmouseup="toggleOff();">{self.put_fa("DOWN")}</a>\n'''
            f'''<a onclick="settsel('{id}');{js}">{self.put_fa("BOTTOM")}</a>\n'''
        )

    @staticmethod
    def put_button_input_visibility(id, collapsed=False, expand='expand', collapse='collapse'):
        fname = expand if collapsed else collapse
        bname = useful.fmt.button_label(fname)
        also = {
            'id': id + '_l',
            'name': bname,
            'value': bname,
            'onclick': f"toggle_visibility('{id}','{id}_l'); return false;",
            'class': 'textbutton',
        }
        return f'<button type="submit"{useful.fmt.also(also)}>{bname}</button>\n'

    @staticmethod
    def put_button_input(bname="submit", name=None, also=None):
        bname = useful.fmt.button_label(bname)
        name = name if name else bname
        altname = useful.fmt.button_label(bname)
        also = also or {}
        imalso = useful.fmt.also({'class': 'textbutton', 'alt': altname}, also)
        # also['onsubmit'] = 'this.disabled=true;'
        inputname = useful.fmt.button_name(name)
        # also['onclick'] = 'this.disabled=true; var e=document.createElement("input"); e.type="text"; e.name="%s";
        # e.value="1"; this.form.appendChild(e); this.form.submit();' % inputname
        # return '<input type="submit" name="%s" value="%s"%s>\n' % (inputname, value, useful.fmt.also(imalso, also))
        return f'<button type="submit" name="{inputname}" value="{altname}"{imalso}>{altname}</button>\n'

    @staticmethod
    def put_text_button(name, also={}):
        bname = useful.fmt.button_label(name)
        imalso = dict({'class': 'textbutton'})
        imalso['onsubmit'] = 'this.disabled=true;'
        imalso.update(also)
        btn = f'<div{useful.fmt.also(imalso)}>{bname}</div>'
        return btn

    def put_button_input_paste(self, id):
        return self.put_text_button('paste', also={
            'onclick': f"paste_from_clippy('{id}'); return false;"})

    def put_button_reset(self, name):
        return self.put_text_button('reset', also={'onClick': f'ResetForm(document.{name});'})

    # want weird?  we can do weird.
    def put_ynm_table(self, name, cols=2, id='ynm'):

        def ynm_cell(tag, name):
            ynm = [("y", "yes"), ("n", "no"), ("m", "maybe")]
            return (
                f'  <td class="tdleft"><b>{name}</b></td>\n'
                f'  <td class="tdright">{self.put_radio(tag, ynm, "m", id=tag)}</td>')

        iters = (
            [(f'type_{x}', y) for x, y in mbdata.VehicleType.select()[:14]],
            [(f'type_{x}', y) for x, y in mbdata.VehicleType.select()[14:]])
        headers = (
            f'<table class="types" id="{id}">\n <tr>\n'
            '  <td class="tdboth" colspan="2">Every vehicle has one of these.</td>\n'
            '  <td class="tdboth" colspan="2">Vehicle may have up to two of these.</td>\n')
        if cols == 3:
            iters += ([(f'add_{x}', y) for x, y in mbdata.ImgAdd.select()] + [('pic_s', 'small')],)
            headers += '  <td class="tdboth" colspan="2"><i>Filter by picture type.</i></td>\n'
        vtl = itertools.chain(*zip(*iters))
        return f"{headers}" + (
            ''.join([(' </tr>\n<tr>\n' if not num % cols else '') + ynm_cell(*vt)
                     for num, vt in enumerate(vtl)])) + ' </tr>\n</table>\n'

    def put_model_field(self, table_data, field, length=None, value=None, fid=None, also=None, bit_digits=4):
        also = also or {}
        field_data = table_data.fields[field]
        length = length or field_data['length']
        if field in table_data.selects:
            return self.put_select(field, table_data.selects[field], selected=value, blank=None, id=fid)
        if field in table_data.bits:
            return self.put_checkbox(field, table_data.bits[field], useful.bit_list(value, digits=bit_digits))
        match field_data['type']:
            case 'char' | 'int':
                return self.put_text_input(field, field_data['length'], length, value=value, id=fid, also=also)
            case 'text':
                return self.put_textarea_input(field, showlength=length, showheight=4, value=value)
            case _:
                return f"<!-- unrecognized field type: {field_data['type']} -->"


class PageInfoFile(object):
    def __init__(self, page_id, form_key='', defval='', args='', dbedit=None):
        self.start_seconds = time.time()
        self.ren = self.dbh = self.log = None
        self.secure = secure.Security()
        self.htdocs = self.secure.docroot
        config.IS_ALPHA = self.secure.is_alpha
        config.IS_BETA = self.secure.is_beta
        self.rawcookies = self.secure.get_cookies()
        self.unittest = bool(args)  # args comes from unittest only!
        self.argv = args.split() if args else sys.argv[1:]  # argv comes from command line only!
        self.form = BaseForm(cgi.FieldStorage(), self.argv)
        self.page_id = self.get_page_id(page_id, form_key, defval)
        self.page_name = self.page_id[self.page_id.rfind('.') + 1:]
        self.time_start = datetime.datetime.now().strftime('%Y%m%d.%H%M%S')
        self.request_uri = os.environ.get('REQUEST_URI', 'unknown')
        self.remote_host = os.environ.get('REMOTE_HOST', 'host_unset')
        self.remote_addr = os.environ.get('REMOTE_ADDR', '127.0.0.1')
        self.secure_host = 'https://' + self.secure.host
        self.secure_prod = self.secure_host.replace('beta', 'www')
        self.secure_prod = self.secure_host.replace('alpha', 'www')
        self.is_web = 'REQUEST_METHOD' in os.environ  # is apache!
        self.method = os.environ.get('REQUEST_METHOD', 'GET')
        self.set_server_env()
        self.log = logger.Logger()
        self.format_type = 'python'
        self.ren = render.Presentation(self.page_id, self.form.get_int('verbose'))
        self.ren.secure = self.secure
        self.ren.unittest = self.unittest
        # self.ren.comment('form', self.form.get_form())
        self.secure.cookies = self.rawcookies.get('co')
        self.privs = set()
        self.user = None

        os.chdir(self.secure.docroot)
        self.ren.is_beta = self.secure.is_beta
        self.ren.is_alpha = self.secure.is_alpha
        self.ren.diff_run = self.form.get_bool('xdiffx')

        self.dbh = dbhand.DBHandler(
            self.secure.config, 0, self.log.devnull if self.unittest else self.log.dbq, self.ren.verbose, self.unittest)
        user_id = self.rawcookies.get('id', 0)
        if user_id:
            cookie = self.dbh.fetch_cookie(ckey=user_id)
            if cookie:
                user_id = cookie['user.id']
                self.privs = set(cookie['user.privs']) & set(self.form.get_str('tprivs', 'bvuma'))
            else:
                user_id = 0
        config.USER_ID = self.user_id = user_id
        if self.is_allowed(dbedit):
            self.secure.set_config('edit')
            self.dbh.set_config(self.secure.config)
        self.ren.is_admin = self.is_allowed('a')
        self.ren.is_moderator = self.is_allowed('m')
        self.ren.is_uploader = self.is_allowed('u')
        self.ren.is_viewer = self.is_allowed('v')
        self.ren.is_basic = self.is_allowed('b')
        self.ren.tails = [
            (x['entry_key'], x['entry_value'])
            for x in self.dbh.fetch_key_values(page_id='index', section_id='tail')]
        self.flago = FlagList()

    def start(self):
        # self.log_start()
        self.set_user_info(self.user_id)
        self.set_page_info(self.page_id)
        if not self.is_web:
            useful.msg.header_done(is_web=False)
        self.duplicate_form = self.form.has('token') and not self.dbh.insert_token(self.form.get_str('token'))

    def set_page_info(self, page_id):
        self.page_id = page_id
        page_info = self.dbh.fetch_page(page_id)
        if not page_info:
            raise useful.SimpleError(f'Your request is incorrect (bad page id, {self.page_id}).  Please try something else.',
                                     status=404)
        self.ren.set_page_info(page_info)
        if self.ren.flags & config.Flag.PAGE_INFO_ADMIN_ONLY:
            self.restrict('a')
        if config.LOCKDOWN and not (self.ren.flags & config.Flag.PAGE_INFO_PUBLIC):
            self.restrict('b')
        self.ren.token = self.create_token()

    def set_user_info(self, user_id):
        self.ren.user = self.user = None
        if user_id:
            self.ren.user = self.user = self.dbh.make_user_item(self.dbh.fetch_user(id=user_id))

    def set_server_env(self):
        self.server_name = os.environ.get('SERVER_NAME', 'unset.server.name')
        parts = self.server_name.split('.')
        config.ENV = parts[-3] if len(parts) > 2 else 'www'

    @staticmethod
    def is_external_referrer():
        refer = os.environ.get('HTTP_REFERER', '')
        return refer and mbdata.referral_re.match(refer)

    def log_start(self):
        if not self.argv and not self.is_allowed('m'):
            if os.getenv('HTTP_USER_AGENT', '') in crawls.crawlers:
                self.log.bot.info(f'{self.remote_addr} {self.request_uri}')
            else:
                self.dbh.increment_counter(self.page_id)
                self.log.count.info(self.page_id)
                if os.getenv('HTTP_USER_AGENT'):
                    self.log.debug.info(os.getenv('HTTP_USER_AGENT'))
                refer = os.environ.get('HTTP_REFERER', '')
                if self.is_external_referrer():
                    self.log.refer.info(refer)

    def get_page_id(self, page_id, form_key, defval):
        return useful.clean_id(self.calc_page_id(page_id, form_key, defval), 20)

    def calc_page_id(self, page_id, form_key, defval):
        if form_key:
            if form_page := self.form.get_str(form_key):
                if form_page.startswith(f'{page_id}.'):
                    return form_page
                else:
                    return f'{page_id}.{form_page}'
            elif defval:
                return f'{page_id}.{defval}'
        elif not form_key and self.form.has('page'):
            return self.form.get_str('page')
        return page_id

    def get_vehicle_types(self):
        if not mbdata.VehicleType:
            mbdata.VehicleType = mbdata.VehicleTypeEnum(
                'VehicleType', {x['ch']: x for x in self.dbh.fetch_vehicle_types()})
        return mbdata.VehicleType

    # -- advanced forms -------------------------------------------------

    def create_token(self, name="token"):
        token = self.dbh.create_token() if not self.ren.diff_run else '0123456789'
        return self.form.put_form_token(token, name)

    def create_model_form(self, table, fields=None, length=None, values=None):
        table_data = self.dbh.get_table_data(table)
        fields = fields or table_data.columns
        values = ({x: getattr(values, x, None) for x in fields} if isinstance(values, object) else
                  {} if values is None else self.dbh.depref(table, values))
        return [(x, self.form.put_model_field(table_data, x, length, value=values.get(x))) for x in fields]

    # -- access control -------------------------------------------------

    def is_allowed(self, priv, and_bool=True):
        if priv is None:  # None = never allowed
            return False
        if priv == '':  # '' = always allowed
            return and_bool
        if set(priv) & self.privs:
            # self.ren.comment('is_allowed', priv, ''.join(self.privs), 'YES')
            return and_bool
        return False

    def restrict(self, priv, sendto=None):  # pragma: no cover
        if not self.is_allowed(priv):
            if sendto:
                raise useful.Redirect(sendto)
            raise useful.SimpleError('Not authorized.', status=401)
        if priv and self.user and not (self.user.verified):
            raise useful.Redirect('/validate/')

    def create_cookie(self, user=None):
        user = user or self.user
        expire = (15 * 12 * 60 * 60) if ('a' in user['privs']) else (60 * 365 * 24 * 60 * 60)
        ckey = str(uuid.uuid4())
        self.dbh.delete_cookie(user['id'], ip=os.environ.get('REMOTE_ADDR', 'unset'))
        self.dbh.insert_cookie(user['id'], ckey=ckey, ip=os.environ.get('REMOTE_ADDR', 'unset'),
                               expires=datetime.datetime.now() + datetime.timedelta(seconds=expire))
        self.ren.set_cookie(self.ren.secure.make_cookie(ckey, user['privs'], expires=expire))

    # -- debugging and error handling -----------------------------------

    def error_report(self):
        import pprint
        return (
            f'pifile = {pprint.pformat(self.__dict__, indent=2, width=132)}\n'
            f'ren = {self.ren.error_report()}\n'
            f'dbh = {self.dbh.error_report()}\n')


# this version doesn't do subdivisions
class FlagList(object):

    def format(self, code2, hspace=0, also={}):
        if code2 not in self:
            return ''
        also = {**also, 'hspace': hspace}
        return f'<img alt="[{self[code2]}]" src="{config.ImgDir.FLAG.top}/{code2}"{useful.fmt.also(also)}>'
        # useful.fmt.img_src(os.path.join(config.ImgDir.FLAG.top, code2), alt=self[code2], also={'hspace': hspace})

    def has_key(self, code):
        return mbdata.Country.has(code)

    def __contains__(self, code):
        return mbdata.Country.has(code)

    def __getitem__(self, code):
        return mbdata.Country[code].value if mbdata.Country.has(code) else ''
