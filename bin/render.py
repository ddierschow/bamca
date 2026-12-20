#!/usr/local/bin/python

import glob
import http.client
import os

import config
import javasc
import mbdata
import useful


class Presentation(object):
    modal_js = javasc.def_modal_js
    incrsel_js = javasc.def_increment_select_js
    toggle_display_js = javasc.def_toggle_display_text_js
    reset_button_js = javasc.def_reset_button_js
    increment_js = javasc.def_increment_js
    increment_select_js = javasc.def_increment_select_js
    google_analytics_js = javasc.def_google_analytics_js
    image_selector_js = javasc.def_image_selector_js
    paste_from_clippy_js = javasc.def_paste_from_clippy_js
    font_awesome_js = javasc.def_font_awesome_js

    comment_name = {
        'd': 'nonspecific',
        'm': 'no_casting',
        'i': 'no_picture',
        'v': 'no_variation',
        'c': 'product_pic',
        'n': 'not_released',
    }

    comment_designation = {
        'd': 'specific model not determined',
        'm': 'casting information not available',
        'i': 'actual picture not available',
        'v': 'variation information not available',
        'c': 'product example picture available',
        'n': 'never released',
    }

    def __init__(self, page_id, verbose):
        self.is_html = False
        self.page_id = page_id
        self.content_type = 'text/html'
        self.is_beta = False
        self.is_alpha = False
        self.diff_run = False
        self.title = 'BAMCA'
        self.unittest = False
        self.user = None
        self.description = ''
        self.note = ''
        self.tail = set()
        self.tails = []
        self.stat = ''
        self.foot_icons = set()
        self.large = False
        self.verbose = verbose
        self.dump_file = None
        self.not_released = False
        self.hide_title = False
        self.flags = 0
        self.table_count = 0  # for making tables go away upon error
        self.hierarchy = list()
        self.secure = None
        self.styles = ['main', 'fonts']
        self.extra = self.font_awesome_js
        self.comment_button = ''
        self.is_admin = False
        self.is_moderator = False
        self.is_uploader = False
        self.new_cookie = None
        self.footer = ''
        self.bamcamark = mbdata.bamcamark()
        self.filename = 'matchbox.csv'
        self.status_printed = 'unset'
        self.body_style = ''
        self.token = ''
        self.img = Image(verbose=verbose)

    def __repr__(self):
        return "'<render.Presentation instance>'"

    def __str__(self):
        return "'<render.Presentation instance>'"

    def error_report(self):
        import pprint
        return pprint.pformat(self.__dict__, indent=2, width=132)

    def set_page_info(self, row):
        self.page_id = row['id']
        self.flags = row['flags'] or 0
        self.format_type = row['format_type']
        self.title = row['title']
        self.img.pic_dir = row['pic_dir']
        self.description = row['description']
        self.note = row['note']
        self.tail = set(row['tail'].split(','))
        self.styles = []
        if self.format_type:
            self.styles.append(self.format_type)
        if self.page_id not in self.styles:
            self.styles.append(self.page_id)
        self.not_released = (self.flags & config.Flag.PAGE_INFO_HIDDEN) != 0
        self.hide_title = (self.flags & config.Flag.PAGE_INFO_HIDE_TITLE) != 0
        self.body_style = "body_" + (
            self.page_id[:self.page_id.find('.')] if '.' in self.page_id else self.page_id) + (
            ('_' + row['style_id']) if row['style_id'] else '')

    def set_page_extra(self, extra):
        self.extra += extra

    def set_content_type(self, content):
        self.content_type = content

    def hierarchy_append(self, link, txt):
        self.hierarchy.append({'link': link, 'name': txt})

    def set_pic_dir(self, new_dir):
        self.img.set_pic_dir(new_dir)

    def add_tail(self, setting):
        self.tail.add(setting)

    def add_foot_icon(self, setting):
        self.foot_icons.add(setting)

    def set_cookie(self, cookie):
        self.new_cookie = cookie

    def message(self, *args):
        if self.dump_file:  # pragma: no cover
            self.dump_file.write(' '.join([str(x) for x in args]) + '\n')
        useful.msg.write(*args)

    def comment(self, *args):
        if self.dump_file:  # pragma: no cover
            self.dump_file.write(' '.join([str(x) for x in args]) + '\n')
        elif self.verbose:
            useful.msg.comment(*args)

    def format_html(self, content=None, status=200):
        ostr = ''
        self.content_type = content or self.content_type
        if not useful.msg.is_header_done():
            ostr += f'Content-Type: {self.content_type}\n'
            if self.content_type != 'text/html':
                self.verbose = False
                useful.msg.reset()
            if self.content_type == 'text/csv':
                ostr += ("Content-Description: File Transfer\nContent-Disposition: attachment; "
                         f"filename={self.filename}\nExpires: 0\n")
            ostr += f'Status: {status} {http.client.responses.get(status, '')}\n'
            self.status_printed = status
            ostr += self.print_cookie()
            ostr += '\n'
            if self.content_type == 'text/html':
                self.is_html = True
                ostr += '<!DOCTYPE html>\n'
            useful.msg.header_done()
        return ostr

    def print_cookie(self):  # pragma: no cover
        if self.new_cookie:
            os.environ['HTTP_COOKIE'] = self.new_cookie.output()
            return self.new_cookie.output() + '\n'
        incookie = self.secure.cookies if self.secure.cookies else self.secure.get_cookies()
        if incookie and 'id' in incookie:
            incookie['id']['expires'] = -1
            if 'HTTP_COOKIE' in os.environ:
                del os.environ['HTTP_COOKIE']
            return incookie.output() + '\n'
        return ''

    def set_button_comment(self, pif, args=None, keys=None):
        args = {k: v for k, v in args.items()} if args else {}
        args.update({k: pif.form.get_str(v) for k, v in keys.items()} if keys else {})
        args['page'] = pif.page_id
        ostr = useful.fmt.button("comment on<br>this page", '/comment/', args=args,
                                 also={'class': 'textbutton comment'}, lalso={})
        if pif.is_allowed('a'):  # pragma: no cover
            ostr += useful.fmt.button(
                "pictures", f"/traverse/?d={self.img.pic_dir}", also={'class': 'textbutton comment'})
            ostr += useful.fmt.button("edit_this_page", useful.fmt.editor_link(
                'page_info', id=pif.page_id), also={'class': 'textbutton comment'})
        self.comment_button = f'<div class="comment_box">{ostr}</div>'

    def set_footer(self, new_footer):
        if new_footer:
            if self.footer:
                self.footer += '<br>'
            if isinstance(new_footer, list):
                new_footer = '<br>'.join(new_footer)
            self.footer += new_footer

    def format_template(self, template, **kwargs):
        tails = [y for x, y in self.tails if x in self.tail]
        if 'icons' in self.tail:
            tails.insert(0, '<br>'.join([
                f'{useful.sym.comment_icon[x]} - {self.comment_designation[x]}' for x in self.foot_icons]) + '<p>')
        if 'flags' in self.tail:
            tails.append(f'<center>\n{self.img.format_flag_list(self.img.shown_flags)}\n</center><p>')
        if 'stat' in self.tail:
            tails.append(f'<span class="stat">{self.stat}</span><p>')
        titleimage = self.img.find_path(self.page_id.split('.'))
        if titleimage:
            titleimage = '/' + titleimage

        page_info = {
            'bamcamark': self.bamcamark,
            'body_style': self.body_style,
            'comment_button': self.comment_button,
            'description': self.description,
            'diff_run': self.diff_run,
            'extra': self.extra,
            'footer': self.footer,
            'hide_title': self.hide_title,
            'hierarchy': self.hierarchy,
            'is_admin': self.is_admin,
            'is_alpha': self.is_alpha,
            'is_beta': self.is_beta,
            'is_moderator': self.is_moderator,
            'is_uploader': self.is_uploader,
            'messages': useful.msg.tap_comments(),
            'note': self.note,
            'page_id': self.page_id,
            'styles': ['main', 'fonts'] + [x for x in self.styles if useful.fil.exists(f"{config.CSS_DIR}/{x}.css")],
            'tails': tails,
            'title': self.title,
            'titleimage': titleimage,
            'token': self.token,
            'user': self.user,
        }
        output = useful.fmt.template(template, page=page_info, config_context=config, **kwargs)
        return "[redacted]" if self.unittest else output


# ---- the ixes


class Defix(object):
    def __init__(self, id=None, name='', header='', note='', tail=None, range=None, container='divix'):
        self.id = id
        self.name = name
        self.header = header
        self.note = note
        self.tail = tail or []
        self.range = range or []
        self.container = container

    def dump(self):
        useful.msg.comment('Defix', 'id', self.id, 'name', self.name, 'note', self.note, 'tail', self.tail)
        for ran in self.range:
            ran.dump()

    def prep(self):
        return self


class Divix(object):
    def __init__(self, id=None, name='', note='', tail=None, entry=None, container='divix'):
        self.id = id
        self.name = name
        self.note = note
        self.tail = tail or []
        self.entry = entry or []
        self.container = container

    def dump(self):
        useful.msg.comment('Divix', 'id', self.id, 'name', self.name, 'note', self.note, 'tail', self.tail,
                           'container', self.container)
        for entry in self.entry:
            if isinstance(entry, Entry):
                entry.dump()
            else:
                useful.msg.comment('   ', type(entry), entry)

    def prep(self):
        return self


class Listix(object):
    # a listix consists of a header (outside of the tables) plus a list of sections, each in its own table.
    #     id, name, note, graphics, tail | section

    def __init__(self, id=None, name='', note='', graphics='', header='', footer='', tail=None, section=None,
                 container='listix'):
        self.id = id
        self.name = name
        self.note = note
        self.graphics = None
        self.header = header
        self.footer = footer
        self.tail = tail or []
        self.section = section or []
        self.container = container

    def dump(self):
        useful.msg.comment('Listix', 'id', self.id, 'name', self.name, 'note', self.note,
                           'graphics', self.graphics, 'tail', self.tail)
        for section in self.section:
            section.dump()

    def prep(self):
        return self


class Matrix(object):
    # a matrix consists of a header (outside of the tables) plus a list of sections, each in its own table.
    #    id, name, note, graphics, columns, tail | section

    def __init__(self, id=None, name='', note='', graphics='', columns=4, tail=None, header='', footer='',
                 widthauto=False, section=None, container='matrix'):
        self.id = id
        self.name = name
        self.note = note
        self.graphics = graphics
        self.columns = columns
        self.header = header
        self.footer = footer
        self.tail = tail or []
        self.widthauto = widthauto
        self.section = section or []
        self.container = container
        if isinstance(columns, list):
            raise ValueError('columns is list')

    def dump(self):
        useful.msg.comment('Matrix', 'id', self.id, 'name', self.name, 'note', self.note,
                           'graphics', self.graphics, 'columns', self.columns, 'tail', self.tail,
                           'header', self.header, 'footer', self.footer)
        for section in self.section:
            section.dump()

    def prep(self, flip=False):
        maxes = {'s': 0, 'r': 0, 'e': 0}
        rows = sc = 0
        for sec in self.section:
            sc += 1
            sec.columns = ncols = sec.columns or self.columns
            rc = 0
            for ran in sec.range:
                rc += 1
                icol = ec = 0
                spans = [[0, 0]] * ncols
                if flip:
                    ran.entry = useful.reflect(ran.entry, ncols, {})
                for ent in ran.entry:
                    also = dict()
                    if ent.class_name:
                        also['class'] = ent.class_name
                    if ent.style:
                        also['style'] = ent.style
                    ec += 1

                    if icol == 0:
                        ent.firstent = True
                        rows += 1
                    thisspan = spans[icol]
                    if thisspan[1]:
                        spans[icol] = [thisspan[0], thisspan[1] - 1]
                        icol += thisspan[0]
                        if icol >= ncols:
                            ent.firstent = True
                            icol = 0
                    else:
                        spans[icol] = [0, 0]
                    if ent.rowspan > 1:
                        spans[icol] = [ent.colspan, ent.rowspan - 1]
                        also['rowspan'] = ent.rowspan
                    if ent.colspan > 1:
                        also['colspan'] = ent.colspan
                    icol += ent.colspan
                    if icol >= ncols:
                        icol = 0
                        ent.lastent = True

                    also['width'] = f'{ent.colspan * 100 // ncols}%'
                    if rc == 1:
                        ent.width = also['width']
                    also.update(ent.also)
                    ent.also = also
                    maxes['e'] = max(maxes['e'], ec)
                maxes['r'] = max(maxes['r'], rc)
            maxes['s'] = max(maxes['s'], sc)
        self.rowcount = rows
        self.maxes = maxes
        return self


class Section(object):
    # listix: id, name, note, anchor, columns, headers | range
    # matrix: id, name, note, anchor, columns, switch, count | range
    # section table: 'id', 'page_id', 'display_order', 'category', 'flags', 'name', 'columns', 'start', 'pic_dir',
    # 'disp_format', 'link_format', 'img_format', 'note'

    def __init__(self, id=None, name='', note='', anchor='', count='', columns=4, colist=None, headers=None,
                 switch=None, header='', footer='', noheaders=False, section=None, range=None):
        self.id = id
        self.name = name
        self.note = note
        self.anchor = anchor
        self.columns = columns  # matrix
        self.colist = colist or []  # listix
        self.headers = headers or {}  # listix
        self.switch = switch
        self.count = count
        self.header = header
        self.footer = footer
        self.noheaders = noheaders
        self.range = range or []
        if isinstance(columns, list):
            raise ValueError('columns is list')
        if colist:
            if not headers:
                self.headers = {x: x for x in colist}
            elif isinstance(headers, list):
                self.headers = dict(zip(colist, headers))
        if section:
            if isinstance(section, dict):
                self.id = section['id'] or self.id
                self.name = section['name'] or self.name
                self.note = section['note'] or self.note
                self.columns = section['columns'] or self.columns
            else:
                self.id = section.id or self.id
                self.name = section.name or self.name
                self.note = section.note or self.note
                self.columns = section.columns or self.columns

    def dump(self):
        useful.msg.comment(' Section', 'id', self.id, 'name', self.name, 'note', self.note,
                           'anchor', self.anchor, 'columns', self.columns,
                           'colist', self.colist, 'headers', self.headers, 'noheaders', self.noheaders,
                           'switch', self.switch, 'count', self.count, 'header', self.header, 'footer', self.footer)
        for range in self.range:
            range.dump()


class Range(object):
    # listix: id, name, note, anchor, graphics, styles | entry
    # matrix: id, name, note, anchor, graphics | entry

    def __init__(self, id=None, name='', note='', anchor='', graphics='', styles=None, entry=None,
                 empty=None, class_name=None):
        self.id = id
        self.name = name
        self.note = note
        self.anchor = anchor
        self.graphics = graphics
        self.styles = styles or {}  # listix
        self.entry = entry or []
        self.class_name = class_name
        self.empty = empty or '&nbsp;'

    def dump(self):
        useful.msg.comment('  Range', 'id', self.id, 'name', self.name, 'note', self.note, 'empty', self.empty,
                           'anchor', self.anchor, 'graphics', self.graphics, 'styles', self.styles)
        for entry in self.entry:
            if isinstance(entry, Entry):
                entry.dump()
            else:
                useful.msg.comment('   ', type(entry), entry)


class Entry(object):
    # listix: <dict> (so, like, not this.)
    # matrix: display_id, text, rowspan, colspan, class_name, style, also,

    def __init__(self, display_id=None, text='', rowspan=1, colspan=1, class_name=None,
                 style=None, also=None, wrapper=None, data=None):
        self.display_id = display_id
        self.text = text
        self.rowspan = rowspan
        self.colspan = colspan
        self.class_name = class_name
        self.style = style
        self.also = also or {}
        self.firstent = False
        self.lastent = False
        self.wrapper = wrapper
        self.data = data or {}

    def dump(self):
        useful.msg.comment('   Entry', 'display_id', self.display_id, 'rowspan', self.rowspan,
                           'colspan', self.colspan, 'class_name', self.class_name,
                           'style', self.style, 'also', self.also, 'firstent', self.firstent,
                           'lastent', self.lastent, 'wrapper', self.wrapper, 'data', self.data)
        useful.msg.comment('   ', self.text)


class Image(object):

    def __init__(self, pic_dir=config.ImgDir.PICS.rel, verbose=False):
        self.verbose = verbose
        self.pic_dir = pic_dir
        self.shown_flags = set()
        self.flag_info = None

    def set_pic_dir(self, new_dir):
        self.pic_dir = new_dir

    def get_flags(self):
        if not self.flag_info:
            self.flag_info = {x.name: (x.value, x.image) for x in mbdata.Country.all()}
        return self.flag_info

    def show_flag(self, country):
        if flag := self.get_flags().get(country):
            self.shown_flags.add(country)
        return flag

    def find_files(self, fnames, suffix=None, pdir=None, art=False):
        if isinstance(fnames, str):
            fnames = [fnames]
        suffix = mbdata.ImgType.otypes() if suffix is None else [suffix] if isinstance(suffix, str) else suffix
        pdir = useful.fil.relpath(pdir if pdir else config.ImgDir.ART.rel if art else self.pic_dir)
        retfiles = []
        for fname in fnames:
            for sfx in suffix:
                retfiles.extend(glob.glob(useful.relpath('.', pdir, f'{fname}.{sfx}')))
        return retfiles

    def find_file(self, fnames, vars=None, nobase=False, prefix='', suffix=None, largest=None, preferred=None,
                  pdir=None, art=False):
        # self.comment('START find_file', fnames, 'vars', vars, 'nobase', nobase, 'prefix', prefix,
        #              'suffix', suffix, 'largest', largest, 'preferred', preferred, 'pdir', pdir, 'art', art)
        if not fnames:
            # self.comment('find_file ret', '')
            return ('', '')
        elif isinstance(fnames, str):
            fnames = [fnames]

        suffix = mbdata.ImgType.otypes() if suffix is None else [suffix] if isinstance(suffix, str) else suffix

        if largest:  # overrides previous setting of prefixes.
            prefix = list(reversed(mbdata.ImgSiz.sizes()))
            if largest in prefix:
                prefix = prefix[prefix.index(largest):]
        elif isinstance(prefix, str):
            prefix = [prefix]
        elif isinstance(prefix, mbdata.ImgSiz):
            prefix = [prefix.value]

        pdir = useful.fil.relpath(pdir if pdir else config.ImgDir.ART.rel if art else self.pic_dir)
        pdirvar = useful.fil.relpath(pdir, 'var')

        base = [] if nobase else ['']
        vars = base if not vars else [vars] + base if isinstance(vars, str) else vars + base

        # self.comment("find_file", 'f:', fnames, 'v:', vars, 'p:', prefix, 's:', suffix, 'd:', pdir)
        fimg = fdir = ''
        for var in vars:
            for fname in fnames:
                fname = useful.fil.clean_name(fname)
                # if not fname:
                #     continue
                if fname.find('.') >= 0:
                    csuffix = [fname[fname.rfind('.') + 1:]]
                    fname = fname[:fname.rfind('.')]
                else:
                    csuffix = suffix

                for pfx in prefix + ['']:
                    rdir, rimg = self.find_prefixed(fname, pdir, pdirvar, pfx, csuffix, var)
                    if rimg:
                        if not preferred or preferred == pfx:
                            return rdir, rimg
                        fdir, fimg = rdir, rimg
        # self.comment('find_file ret', fdir, fimg)
        return fdir, fimg

    def find_prefixed(self, fname, pdir, pdirvar, pfx, csuffix, var):
        if isinstance(pfx, mbdata.ImgSiz):
            pfx = pfx.value
        if pfx and not pfx.endswith('_'):
            pfx += '_'
        for suf in csuffix:
            suf = '.' + suf
            # self.comment('find_prefixed trying', pdir, pfx + fname + suf)
            if var:
                img = self.format_file_check(pdirvar, f'{pfx}{fname}-{var}{suf}')
                if img:
                    # self.comment('find_prefixed ret', img)
                    return pdirvar, img
                img = self.format_file_check(pdirvar, f'{pfx}{fname}-{var}{suf}'.lower())
                if img:
                    # self.comment('find_prefixed ret', img)
                    return pdirvar, img
            else:
                img = self.format_file_check(pdir, f'{pfx}{fname}{suf}')
                if img:
                    # self.comment('find_prefixed ret', img)
                    return pdir, img
                img = self.format_file_check(pdir, f'{pfx}{fname}{suf}'.lower())
                if img:
                    # self.comment('find_prefixed ret', img)
                    return pdir, img
        return ('', '')

    def find_path(self, fnames, vars=None, nobase=False, prefix='', suffix=None, largest=None, preferred=None,
                  pdir=None, art=False):
        if not fnames:
            return ''
        return os.path.join(*self.find_file(fnames, vars=vars, nobase=nobase, prefix=prefix, suffix=suffix,
                            largest=largest, preferred=preferred, pdir=pdir, art=art))

    def find_list(self, fn, alt='', wc='', prefix='', suffix='jpg', pdir=None):
        # self.comment('find_list', fn, alt, wc, prefix, suffix, pdir)
        pdir = useful.fil.relpath(pdir if pdir else self.pic_dir)

        def flist(pref, fn, wc, suf):
            return useful.fil.read_dir(f'{pref}{fn}.{suf}', pdir) + useful.fil.read_dir(f'{pref}{fn}{wc}.{suf}', pdir)

        if isinstance(suffix, str):
            suffix = [suffix]
        if isinstance(prefix, str):
            prefix = [prefix]

        return [fname for suf in suffix for pref in prefix for fname in flist(pref, fn, wc, suf)
                if self.format_file_check(pdir, fname)]

    def format_icon(self, fname, desc='', also={}):
        if fname.endswith('-sm'):  # TEMPORARY
            fname = fname[:-3]
        return self.format(fname, alt=desc, pdir=config.ImgDir.ICON.rel, also=also)

    def format_art(self, fname, desc='', also={}, prefix='', largest=None):
        return self.format(fname, alt=desc, pdir=config.ImgDir.ART.rel, also=also, prefix=prefix, largest=largest)

    def format_flag(self, code2, name='', also={}):
        return self.format_optional(code2, alt=name, pdir=config.ImgDir.FLAG.rel, also=also)

    def format_flag_list(self, flags):
        return f'{useful.sym.ball} '.join(
            [f'<nobr>{self.format_flag(x)} {self.flag_info[x][0]}</nobr> ' for x in
             sorted(list(flags), key=lambda x: self.flag_info[x][0])])

    def format_optional(self, fnames, alt='', prefix='', suffix=None, pdir=None, also={}, vars=None, nopad=False,
                        nobase=False, largest=None, tail=''):
        return self.format(fnames, alt=alt, vars=vars, nobase=nobase, prefix=prefix, suffix=suffix, pdir=pdir,
                           also=also, pad=not nopad, largest=largest, tail=tail)

    def format_required(self, fnames, **kwargs):
        if 'nopad' in kwargs:
            kwargs['pad'] = not kwargs['nopad']
            del kwargs['nopad']
        return self.format(fnames, required=True, **kwargs)

    def format_sized(self, fnames, vars=None, nobase=False, largest='g', suffix=None, pdir=None,
                     required=False, also={}):
        return self.format(fnames, alt='', vars=vars, nobase=nobase, suffix=suffix, largest=largest, pdir=pdir,
                           required=required, also=also)

    def format_selector(self, pics, select_id):
        if len(pics) < 2:
            return ''
        select_id = select_id.replace('-', '_')
        ostr = f'''<script>var sel_{select_id} = new imageselector("{select_id}", {pics});</script>\n'''
        for num in range(len(pics)):
            ostr += (f'<a onclick="sel_{select_id}.select({num});" id="{select_id}_{num}">'
                     f"{useful.sym.circle('green', hollow=num)}</a>")
        return ostr

    def format_selectable(self, pics, select_id):
        if not pics:
            return self.format_no_pic()
        if len(pics) == 1:
            return self.format_src(pics[0])
        select_id = select_id.replace('-', '_')
        return '\n'.join([self.format_src(pics[0], also={'id': select_id, 'class': 'shown'})] +
                         [self.format_src(pics[n], also={'class': 'hidden'})
                          for n in range(1, len(pics))])

    def format_link(self, img, link_largest=mbdata.ImgSiz.SMALL, image_largest=mbdata.ImgSiz.GIGANTIC):
        txt = self.format_sized(img, largest=link_largest)
        if txt:
            lnk = self.find_path(img, largest=image_largest)
            return useful.fmt.link(os.path.join('..', lnk), txt)
        return ''

    # ---- lower level rendering blocks

    def format_src(self, pth, alt='', also={}):
        pth = '/'.join(pth) if isinstance(pth, tuple) else pth
        if useful.fil.is_good(pth, v=self.verbose):
            return useful.fmt.img_src(pth if pth.startswith('/') else f'/{pth}', alt, also)
        return ''

    def format_file_check(self, pdir, fn):
        # self.comment("format_file_check", pdir, fn)
        return fn if useful.fil.is_good(useful.fil.relpath('.', pdir, fn), v=self.verbose) else ''

    def format(self, fnames, alt='', vars=None, nobase=False, prefix='', suffix=None, pdir=None, largest=None,
               preferred=None, also={}, made=True, required=False, blank=False, pad=False, art=False, tail=''):
        img = self.find_path(fnames, vars=vars, nobase=nobase, prefix=prefix, suffix=suffix, largest=largest,
                             preferred=preferred, pdir=pdir, art=art)
        return self.format_file(img, alt=alt, prefix=prefix, largest=largest, also=also, made=made, required=required,
                                blank=blank, unknown=fnames and 'unknown' in fnames, pad=pad, tail=tail)

    def format_file(self, img, alt='', prefix='', largest=None, also={}, made=True, required=False, blank=False,
                    unknown=False, pad=False, tail=''):
        if img:
            return self.format_src(img, alt=alt, also=also) + tail
        if unknown:
            return self.format_art('nomod.gif', prefix=prefix, largest=largest, also=also) + tail
        if required:
            return self.format_no_pic(made, prefix, largest=largest, blank=blank, also=also) + tail
        if alt:
            return alt + tail
        if pad:
            return '&nbsp;'
        return ''

    def format_no_pic(self, made=True, prefix='', blank=False, largest=None, also={}):
        img = self.format_art('notmade.gif' if not made else 'blank.gif' if blank else 'nopic.gif', prefix=prefix,
                              largest=largest, also=also)
        if img:
            return img
        return self.format_art('notmade.gif' if not made else
                               'blank.gif' if blank else 'nopic.gif', largest='s', also=also)

    @property
    def lib_dir(self):
        return self.pic_dir.replace('pic', 'lib')
