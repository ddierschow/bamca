#!/usr/local/bin/python

import glob
from io import open
import logging
import os
import re
import requests
import sys
import time
import traceback

import basics
import config
import imglib
import javasc
import mbdata
import render
import tumblr
import useful

# os.environ['PATH'] += ':/usr/local/bin'

# This is the last file that uses the old-style table formatter.


''' Just so ya know

Image names and base IDs for prducts are YYYYCSSNNN...
YYYY = year
C = category [abcdejklmprsuwxy]

    w = Worldwide
    u = United States
    r = Rest of World
    b = Britain
    d = Germany
    a = Australia
    j = Japan
    l = Latin America
    rw = Working Rigs
    sb = Skybusters
    c = code 2
    m = matrix
    s = special (premium) series
    p = pack
        2-9 = number of vehicles in pack
        t = 10
        w = 20
        m = ....many?
    pl = launcher
    ps = playset
    pr = promo
    lp = licensed pack (differentiate carefully from Latin America above)
    e = ephemera (paper)
        a = advertisement
        b = book
        c = consumer catalog
        d = dealer catalog
        g = game
        p = packaging
        r = roadway
        z = puzzle
    x = box
    k = king / superking / speedking
    y = yesteryear / collectibles / dinky
SS = subcategory
NNN = number or name
'''

'''  API
images.EditForm
images.grab_url_file
images.cgi_image_main
images.cgi_imawidget_main
images.cgi_library_main
images.cgi_photographers
images.cgi_pictures_main
images.cgi_stitch_main
images.cgi_thumber_main
images.cgi_upload_main
images.cgi_bits_main
'''

descriptions_file = os.path.join(config.LOG_ROOT, 'descr.log')

auto_credits = [
    ('mbx-u.com', 'MBXU'),
    ('publicsafetydiecast.com', 'PSDC'),
    ('chezbois.com', 'LW'),
    ('cfalkensteiner.com', 'CF'),
    ('vintagediecasttoys.com', 'AT'),
]


# -- common


def file_log(fn, tdir):
    # open(os.path.join(config.LOG_ROOT, "file.log"), "a").write('|'.join([fn, tdir, str(config.USER_ID)]) + '\n')
    logging.getLogger('file').info(f'{tdir} {fn}')


def upload_log(url, pdir):
    logging.getLogger('upload').info('{pdir} {url}')


def get_next_upload_filename():
    descrips = open(descriptions_file).readlines()
    fn = 1
    if descrips:
        fn = len(descrips) + 1
        # ln = descrips[-1].split()[0]
        # for iln in range(0, len(ln)):
        #     if not ln[iln].isdigit():
        #         ln = ln[:iln]
        #         break
        # fn = int(ln) + 1
    return f'{fn:09}'


# for things out of http space:
# f'<img src="/image/?d={pif.ren.img.pic_dir}&f={fn}">'
def show_picture(pif, fn, pdir=None):
    pif.ren.set_pic_dir(pdir or pif.ren.img.pic_dir)
    pdir = pif.ren.img.pic_dir
    picker(pif, fn)
    root, ext = useful.fil.root_ext(fn.strip())
    useful.msg.comment(root, ext)
    return (
        f'<table><tr><td></td><td>{pif.ren.img.format_art("hruler.gif")}</td></tr>\n'
        f'<tr><td valign="top">{pif.ren.img.format_art("vruler.gif")}</td><td valign="top">\n'
        f'<a href="/image/?d={pdir}&f={fn}">\n<img src="/{pdir}/{fn}"></a>\n</td></tr></table>\n')


def picker(pif, fn):
    # cycle = pif.form.get_int('cy')
    root, ext = useful.fil.root_ext(fn.strip())
    af = imglib.ActionForm(pif)
    af.read(pif.form)
    return (
        f'<a href="?d={pif.ren.img.pic_dir}">{pif.ren.img.pic_dir}</a> / <a href="/{pif.ren.img.pic_dir}/{fn}">{fn}</a>\n'
        f'<hr>\n<form action="/upload/">{pif.create_token()}\n'
        f'{af.write(pif, fn)}</form>\n<hr>\n')


def show_var_info(pif, mod_id, var_id):
    if mod_id and var_id:
        var = pif.dbh.fetch_variation(mod_id, var_id)
        if var:
            var = pif.dbh.depref('variation', var)
            img = pif.ren.img.format_sized(f'{mod_id}-{var_id}', pdir=config.ImgDir.VAR.rel,
                                           largest=mbdata.ImgSiz.MEDIUM, also={'class': 'righty'})
            return (
                f"{img}\n<br>\n{var_id}:<ul>\n"
                f"<li>description: {var['text_description']}"
                f"<li>base: {var['text_base']}"
                f"<li>body: {var['text_body']}"
                f"<li>interior: {var['text_interior']}"
                f"<li>wheels: {var['text_wheels']}"
                f"<li>windows: {var['text_windows']}"
                f"<li>with: {var['text_with']}"
                f"<li>note: {var['note']} {var['date']}\n"
                "</ul><hr>\n"
            )
    return '\n'


# -- promote


@basics.cgi_page
def cgi_promote_main(pif):
    pif.restrict('a')
    return imglib.promote_picture(pif, pif.form.get_id('mod'), pif.form.get_id('var'))


# -- upload


ebay_starts = [
    'http://thumbs.ebaystatic.com/images/g/',
    'https://i.ebayimg.com/thumbs/images/g/',
    'https://i.ebayimg.com/images/g/',
    'http://i.ebayimg.com/images/g/',
]
ebay_ends = [
    '/s-l960.webp',
    '/s-l500.webp',
    '/s-l300.webp',
    '/s-l225.webp',
    '/s-l64.webp',
    '/s-l960.jpg',
    '/s-l500.jpg',
    '/s-l300.jpg',
    '/s-l225.jpg',
    '/s-l140.jpg',
    '/s-l64.jpg',
    '/s-l960.png',
    '/s-l500.png',
    '/s-l300.png',
    '/s-l225.png',
    '/s-l64.png',
]


def grab_url_file(url, pdir, fn='', var='', overwrite=False, desc=''):
    url = url.strip()
    found = False
    for ebay_start in ebay_starts:
        for ebay_end in ebay_ends:
            if url.startswith(ebay_start) and url.endswith(ebay_end):
                url = ('http://i.ebayimg.com/images/g/' + url[len(ebay_start):-len(ebay_end)] + '/s-l1600' +
                       url[url.rfind('.'):])
                found = True
                break
        if found:
            break
    useful.msg.write(url, '<br>')
    # mass_upload doesn't know the filename.
    upload_log(url, pdir)
    useful.msg.write("Attempting upload...", url, '<br>')
    try:
        up = requests.get(url).content
    except Exception as e:
        if useful.msg.is_header_done():
            useful.msg.show_error()
        raise useful.SimpleError(f"Error encountered!  File not uploaded. ({e})")
    if not fn:
        fn = url[url.rfind('/') + 1:].lower()
    elif '.' not in fn:
        fn += url[url.rfind('.'):].lower()
    if '?' in fn:
        fn = fn[:fn.find('?')]
    fn = useful.fil.save(pdir, fn, up, overwrite)
    if fn.endswith('.webp'):
        fn = imglib.webp_to_png(pdir, fn)
    file_log(pdir + '/' + fn, pdir)
    return fn


class UploadForm(object):
    def __init__(self):
        pass

    def read(self, pif):
        self.mod_id = pif.form.get_id('m')
        self.var_id = pif.form.get_id('v') if self.mod_id else ''
        pif.ren.title = 'upload - '
        self.tdir = pif.form.get_raw('d')
        pif.ren.set_pic_dir(self.tdir)
        if not pif.is_allowed('m'):
            self.tdir = config.INC_DIR
        elif self.mod_id:
            self.tdir = useful.fil.relpath(config.LibDir.MAN.rel, self.mod_id.lower())
        if self.mod_id:
            pif.ren.title += self.mod_id
            if self.var_id:
                pif.ren.title += ' - ' + self.var_id
        elif pif.is_allowed('vma'):
            pif.ren.title += self.tdir
        else:
            pif.ren.title += 'to BAMCA'
        presets = imglib.read_presets(self.tdir)
        presets['cc'] = self.cc = pif.form.get_str('cc', presets.get('cc', ''))
        imglib.write_presets(self.tdir, presets)
        self.fimage = pif.form.get('fi')
        self.fname = pif.form.get_str('fi.name')
        self.url_list = [x.strip() for x in pif.form.get_str('ul').split('\n') if x]
        self.url = pif.form.get_str('u')
        self.urlfn = self.url[self.url.rfind('/') + 1:].lower() if self.url else ''
        if pif.form.get_str('n'):
            self.nfn = pif.form.get_str('n')
        elif self.urlfn:
            self.nfn = self.urlfn
        elif self.fname:
            self.nfn = self.fname
        else:
            self.nfn = ''
        self.suffix = pif.form.get_str('suff')
        self.scrape = pif.form.get_str('s')
        self.comment = pif.form.get_str('c')
        self.who = pif.form.get_str('who')
        self.cred = pif.form.get_str('cred')
        self.select = pif.form.get_str('select')
        self.selsearch = pif.form.get_str('selsearch')
        self.replace = pif.form.get_bool('replace') and pif.is_allowed('ma')
        self.demote = pif.form.get_exists('demote') and pif.is_allowed('ma')
        self.mass = pif.form.get_exists('mass')
        self.act = pif.form.get_int('act')
        self.y = pif.form.get_str('y')  # I have no idea what this does.
        image = pif.ren.img.find_file(self.nfn, pdir=mbdata.pic_dir(self.tdir), largest='e')
        self.image = image if image else None
        return self

    def write(self, pif, restrict=False, desc=''):
        var = pif.dbh.fetch_variation(self.mod_id, self.var_id) if self.mod_id and self.var_id else None
        if var:
            var = pif.dbh.depref('variation', var)
            var['image'] = pif.ren.img.format_sized(
                f'{self.mod_id}-{self.var_id}', pdir=config.ImgDir.VAR.rel, largest=mbdata.ImgSiz.MEDIUM,
                also={'class': 'righty'})
        context = {
            'form': self,
            'restrict': restrict,
            'desc': desc,
            'var': var,
            'edit': useful.fmt.button(
                'edit', '/imawidget/', args={'d': self.image[0], 'f': self.image[1]}) if self.image else '',
            'demote': self.image,
        }
        return pif.ren.format_template('upload.html', **context)

    def scrape_url_pic(self):
        url = self.scrape
        ostr = f'<br>{url} : {self.tdir}<br>\n'
        scrape_re = re.compile(r'''<img src="(?P<img>[^"]*)"''', re.I)
        try:
            up = requests.get(url).text
        except Exception:
            useful.msg.show_error()
            return
        url = url[:url.rfind('/') + 1]
        imgs = scrape_re.findall(up)
        sfn = ''
        for img in imgs:
            fn = img[img.rfind('/') + 1:]
            ostr += f'{img} {self.tdir} {fn}<br>\n'
            if not img.startswith('http://'):
                img = url + '/' + img
            sfn = grab_url_file(img, self.tdir, fn, overwrite=self.replace)

            useful.msg.write(f'<center><h3>Added: {sfn}</h3><p>')
            useful.msg.write(f'<img src="../{self.tdir}/{sfn}"></center>')
        return ostr

    def grab_url_pic(self, pif):
        fn = grab_url_file(self.url, self.tdir, self.nfn, self.var_id, overwrite=self.replace)
        return fn

    def calc_filename(self):
        ext = '.jpg'
        pth = self.tdir
        fn = 'unknown'
        if self.nfn:
            fn = self.nfn
        elif self.var_id:
            fn = (self.mod_id + '-' + self.var_id).lower()
        elif self.mod_id:
            fn = self.mod_id.lower()
        elif not fn:
            fn = self.fname[:self.fname.rfind('.')]
        if not self.replace and os.path.exists(os.path.join(pth, fn + ext)):
            i = 1
            while os.path.exists(pth + '/' + fn + '-' + str(i) + ext):
                i = i + 1
            fn = fn + '-' + str(i)
        return fn + ext

    def save_uploaded_file(self):
        fn = self.calc_filename()
        fn = useful.fil.save(self.tdir, fn, self.fimage, self.replace)
        if fn.endswith('.webp'):
            fn = imglib.webp_to_png(self.tdir, fn)
        file_log(self.tdir + '/' + fn, self.tdir)
        return fn

    def grab_url_file_list(self):
        for url in self.url_list:
            grab_url_file(url, self.tdir)
            sys.stdout.flush()
        return '<hr>'

    def restricted_upload(self, pif):
        direc = config.INC_DIR
        fn = get_next_upload_filename()
        if self.url:
            fn = grab_url_file(self.url, direc, fn)
            return pif.ren.format_template('blank.html', content=self.thanks(pif, fn))
        elif self.fimage:
            fn = useful.fil.save(direc, fn, self.fimage)
            file_log(direc + '/' + fn, direc)
            return pif.ren.format_template('blank.html', content=self.thanks(pif, fn))
        return self.write(pif, restrict=True)

    def thanks(self, pif, fn):
        cred = who = comment = '-'
        if self.comment:
            comment = mbdata.multi_spaces_re.sub(' ', self.comment)
        if self.cred:
            cred = mbdata.multi_spaces_re.sub(' ', self.cred)
        if self.who:
            who = mbdata.multi_spaces_re.sub(' ', self.who)
        open(descriptions_file, 'a+').write('\t'.join(
            [fn,
             self.mod_id if self.mod_id else '-',
             self.var_id if self.var_id else '-',
             self.y if self.y else '-',
             comment, cred, who]) + '\n')
        ostr = ('<div class="warning">Thank you for submitting that file.</div><br>\n'
                "Unfortunately, you will now have to use your browser's BACK button to get back to where you were, "
                "as I have no idea where that was.")
        return ostr

    def carbon_copy(self, fn):
        if self.cc:
            useful.fil.mover(os.path.join(self.tdir, fn), os.path.join(self.cc, fn), mv=False, ov=False)

    def do_demote(self, pif):
        return imglib.demote_picture(pif, self.mod_id, self.var_id)


# Product upload:   /upload/?d=lib/mattel&n=2015u001&c=2015u001
# Variation upload: /upload/?d=lib/man/mb979&m=MB979&v=Y15


@basics.cgi_page
def cgi_upload_main(pif):
    os.environ['PATH'] += ':/usr/local/bin'
    upform = UploadForm().read(pif)

    # These will redirect so let's do them before putting anything out.
    if upform.select:
        raise useful.Redirect(
            '/traverse/?g=1&'
            f'd={upform.tdir}&man={upform.mod_id}&var={upform.var_id}&suff={upform.suffix}&has={upform.selsearch}')
    elif upform.fimage:
        if not pif.is_allowed('u'):
            return upform.restricted_upload(pif)
        fn = upform.save_uploaded_file()
        upform.carbon_copy(fn)
        raise useful.Redirect(
            '/imawidget/?edit=1&'
            f'd={upform.tdir}&f={fn}&man={upform.mod_id}&newvar={upform.var_id}&suff={upform.suffix}&credit=')
    elif upform.url:
        credit = ''
        for ac in auto_credits:
            if ac[0] in upform.url:
                credit = ac[1]
                break
        # useful.msg.write('pif', pif.__dict__, '<br>')
        # useful.msg.write('upform', upform.__dict__, '<br>')
        fn = upform.grab_url_pic(pif)
        upform.carbon_copy(fn)
        # return ''  # tmp
        raise useful.Redirect(
            '/imawidget/?edit=1&'
            f'd={upform.tdir}&f={fn}&man={upform.mod_id}&newvar={upform.var_id}&suff={upform.suffix}&credit={credit}')

    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.increment_js + pif.ren.paste_from_clippy_js)
    useful.msg.write(str(pif.form.get_form()))
    useful.msg.write('<hr>')

    try:
        if upform.url_list:
            return pif.ren.format_template(
                'blank.html', content=upform.grab_url_file_list() + show_var_info(pif, upform.mod_id, upform.var_id))
        elif upform.scrape:
            return pif.ren.format_template(
                'blank.html', content=upform.scrape_url_pic() + show_var_info(pif, upform.mod_id, upform.var_id))
        elif upform.demote:
            return pif.ren.format_template(
                'blank.html', content=upform.do_demote(pif) + show_var_info(pif, upform.mod_id, upform.var_id))
        else:
            return upform.write(pif, desc=upform.comment, restrict=not pif.is_allowed('uma'))
    except OSError:
        useful.msg.warn('fail:', traceback.format_exc(0))
        raise


# -- imawidget


def show_editor(pif, eform, pdir=None, fn=None):
    if not pdir:
        pdir = eform.tdir
    if not fn:
        fn = eform.fn
    full_path = os.path.join(pdir, fn)
    if not os.path.exists(full_path):
        useful.msg.warn(f'{full_path} not found.')
        return ''

    x, y, ostr = eform.write(pif, pdir, fn)
    full_path = os.path.join(pdir, fn)
    root, ext = useful.fil.root_ext(fn.strip())
    dic = {'file': pif.secure_host + '/' + full_path, 'width': x, 'height': y}

    return (
        f'<hr><form action="/imawidget/" name="myForm">{pif.create_token()}\n{ostr}'
        f'<table><tr><td></td><td>{pif.ren.img.format_art("hruler.gif")}</td></tr>\n'
        f'<tr><td valign="top">{pif.ren.img.format_art("vruler.gif")}</td><td valign="top">\n'
        f'{javasc.def_edit_app % dic}\n'
        f'</td></tr></table>\n'
        f'{pif.form.put_hidden_input(f=fn)}\n'  # {"d": pdir}
        f'Debug: <span id="ima_debug">Debug output here.</span>\n</form><hr>\n')


def show_redoer(pif, eform):  # not in use
    if eform.repl:
        return ''
    _, _, ostr = eform.write(pif, edit=False)
    return f'<form action="/imawidget/" name="myForm">{pif.create_token()}\n' + ostr + (
        f'{pif.form.put_hidden_input(f=eform.fn)}\n</form>\n<hr>\n')
    # print('Bounds:', pif.form.put_text_input('q', 20, value=pif.form.get_str('q')))
    # print('<input type="hidden" value="%s" name="d">' % eform.tdir)


class EditForm(imglib.ActionForm):
    def __init__(self, pif, tdir='.', fn=''):
        super().__init__(pif)
        self.edit = False
        self.fn = fn
        self.ot = ''
        self.pr = False
        self.tdir = tdir
        self.nvar = ''
        self.man = ''
        # self.var = ''
        # self.nname = ''
        self.tysz = ''
        self.xts = 0
        self.yts = 0
        self.unlv = False
        self.unlh = False
        self.rf = []
        self.rl = False
        self.rh = False
        self.rr = False
        self.fh = False
        self.fv = False
        self.keep = False
        self.resize = False
        self.crop = False
        self.shrink = False
        self.wipe = False
        self.pad = False
        self.mass = False
        self.clean = False
        self.repl = False
        self.save = False
        self.cc = ''
        self.original_size = self.xos, self.yos = 0, 0
        # q = ''
        self.x1, self.y1, self.x2, self.y2 = self.q = [0, 0, 0, 0]
        self.root, self.ext = '', ''
        self.nname = ''
        self.is_edited = False
        self.set_target_size((self.xts, self.yts))
        self.pth = ''
        self.credfile = imglib.get_credit_file(pif)

    def read(self, pif, edit=False):
        super().read(pif.form)
        self.edit = edit or pif.form.get_exists('edit')
        self.fn = pif.form.get_str("f", '')
        self.ot = pif.form.get_str('ot')
        self.pr = pif.form.get_bool('pr')
        self.tdir = pif.form.get_str("d", '.') if pif.is_allowed('avm') else '.'
        if self.tdir.startswith('./'):
            self.tdir = self.tdir[2:]
        pif.ren.set_pic_dir(self.tdir)
        self.nvar = pif.form.get_str("newvar", '')
        self.man = pif.form.get_str("man")
        if not self.man:
            self.man = self.calc_man()
        # self.var = pif.form.get_str('v')
        # self.nname = pif.form.get_str("newname")
        self.tysz = pif.form.get_str("tysz", "")
        self.xts = pif.form.get_int('x')
        self.yts = pif.form.get_int('y')
        self.unlv = pif.form.get_bool('unlv')
        self.unlh = pif.form.get_bool('unlh')
        self.rf = pif.form.checks(*imglib.rot_flip_keys)
        self.rl = pif.form.get_bool('rl')
        self.rh = pif.form.get_bool('rh')
        self.rr = pif.form.get_bool('rr')
        self.fh = pif.form.get_bool('fh')
        self.fv = pif.form.get_bool('fv')
        self.keep = pif.form.get_exists('keep')
        self.resize = pif.form.get_exists('resize')
        self.crop = pif.form.get_exists('crop')
        self.shrink = pif.form.get_exists('shrink')
        self.wipe = pif.form.get_exists('wipe')
        self.pad = pif.form.get_exists('pad')
        self.mass = pif.form.get_exists('mass')
        self.clean = pif.form.get_exists('clean')
        self.repl = pif.form.get_bool('repl')
        self.save = pif.form.get_bool('save')
        self.cc = pif.form.get_str('cc')
        self.credit = pif.form.get_str('credit')
        if not self.credit:
            for pref, cred in self.credfile.get(self.tdir[self.tdir.find('/') + 1:], {}).items():
                if self.fn.startswith(pref):
                    self.credit = cred
                    break
        self.read_file(pif.form.get_str('q'))
        if not self.pref:
            self.pref = pif.form.get_str('tysz')
        if not self.man and self.nname:
            self.man = self.nname[:self.nname.rfind('.')] if '.' in self.nname else self.nname
            self.man = self.man[2:] if len(self.man) > 1 and self.man[1] == '_' else self.man

    def read_file(self, q):
        self.original_size = imglib.get_size(self.tdir + '/' + self.fn)
        self.xos, self.yos = self.original_size
        q = q or f'0,0,{self.xos},{self.yos}'
        self.x1, self.y1, self.x2, self.y2 = self.q = [int(x) for x in q.split(',')]

        self.root, self.ext = useful.fil.root_ext(self.fn.strip())
        if self.ot:
            self.ext = self.ot

        if self.tysz in mbdata.ImgSiz.sizes():
            self.xts, self.yts = mbdata.ImgSiz(self.tysz).size
        if self.wipe:
            self.tysz = 'w'
        elif self.pad:
            self.tysz = 'p'
        if not self.nname:
            self.nname = self.fn
        if '.' in self.nname:
            self.nname = self.nname[:self.nname.rfind('.')]
        if not self.repl and self.tysz and not self.selcat and not self.rename:
            self.nname = (self.tysz + '_' + self.nname) if self.pr else (self.nname + '_' + self.tysz)
        if self.ot:
            self.nname += '.' + self.ot
        else:
            self.nname += '.jpg'
        self.is_edited = self.nname != self.fn
        self.set_target_size((self.xts, self.yts))
        self.pth = os.path.join(self.tdir, self.fn)

    def set_target_size(self, newts):
        xts, yts = newts
        if self.unlv:
            yts = 0
        if self.unlh:
            xts = 0
        self.target_size = self.xts, self.yts = (xts, yts)

    def calc_man(self):
        useful.msg.comment('calc_man')
        pdir = useful.fil.fix_path(self.tdir)

        man = ''
        if pdir.startswith(config.LibDir.MAN.rel):
            man = pdir[pdir.rfind('/') + 1:]
        elif (pdir.startswith(config.ImgDir.PROD_PACK.rel) or
              pdir.startswith(config.ImgDir.PROD_PLAYSET.rel) or
              pdir.startswith(config.ImgDir.SET_PACK.rel) or
              pdir.startswith(config.ImgDir.SET_PLAYSET.rel)):
            if self.fn:
                if len(self.fn) > 2 and self.fn[1] == '_':
                    man = self.fn[2:-4]
                else:
                    man = self.fn[:-4]
        elif pdir.startswith(config.ImgDir.CAT.rel):
            if self.fn:
                if len(self.fn) > 2 and self.fn[1] == '_':
                    man = self.fn[2:-4]
                else:
                    man = self.fn[:-4]
                if '_' in man:
                    man = man[:man.find('_')]
        return man

    def write(self, pif, pdir=None, fn=None, edit=True):
        pdir = pdir or self.tdir
        fn = fn or self.fn

        full_path = os.path.join(pdir, fn)
        if not os.path.exists(full_path):
            useful.msg.warn(f'{full_path} not found.<br>')
            return 0, 0

        presets = imglib.read_presets(pdir)
        photogs = [(x['id'], x['name']) for x in pif.dbh.fetch_photographers(config.Flag.ITEM_HIDDEN)]

        xs, ys, ostr = super().write(pif, fn)

        ostr = (
            f'{useful.fmt.link(f"/traverse/?d={pdir}", pdir), ' /'}\n'
            f'{useful.fmt.link(f"/traverse/?d={pdir}&f={fn}", fn)}\n'
            f'{useful.fmt.button("show", f"/{pdir}/{fn}")}\n'
            f'{useful.fmt.button("upload", "/upload/", args={'d': pdir, 'n': fn})}\n'
            f"<br>\n{ostr}{pif.form.put_hidden_input(c=useful.url_quote(pif.form.get_str('c', ''), plus=True))}")

        # xs, ys = imglib.get_size(full_path)
        if edit:
            size_radio = pif.form.put_radio(
                'tysz', mbdata.ImgSiz.select(short=True), presets.get('tysz', mbdata.ImgSiz.SMALL))
            ostr += (
                '<div class="lefty">\n'
                # f'({xs}, {ys})\n'
                f'{pif.form.put_radio('tysz', [('q', '')], presets.get('tysz', ''))}\n'
                f'x: {pif.form.put_text_input("x", 4, value=config.DEFAULT_X_SIZE)}\n'
                f'y: {pif.form.put_text_input("y", 4, value=config.DEFAULT_Y_SIZE)}\n'
                f'{size_radio}\n - {pif.form.put_checkbox("unlv", [(1, "V")], presets.get("unlv", []))}\n'
                f'{pif.form.put_checkbox("unlh", [(1, "H")], presets.get("unlh", []))} -\n'
                # f'{pif.form.put_button_input("keep")}\n'
                f'{pif.form.put_checkbox("rl", [(1, "RL")], presets.get("rl", []))}\n'
                f'{pif.form.put_checkbox("rh", [(1, "RH")], presets.get("rh", []))}\n'
                f'{pif.form.put_checkbox("rr", [(1, "RR")], presets.get("rr", []))}\n'
                f'{pif.form.put_checkbox("fh", [(1, "FH")], presets.get("fh", []))}\n'
                f'{pif.form.put_checkbox("fv", [(1, "FV")], presets.get("fv", []))}\n'
                f'{pif.form.put_select("ot", mbdata.ImgType.otypes(), "jpg")}\n'
                f'{pif.form.put_checkbox("pr", [(1, "pr")], presets.get("pr", []))}\n<br>\n'
                # f'{'Name:', pif.form.put_text_input('newname', 20, value=pif.form.get_str('newname', ''))}\n'
                f'{pif.form.put_button_input("resize")}\n'
                f'{pif.form.put_button_input("crop")}\n'
                f'{pif.form.put_button_input("crop/shrink", "shrink")}\n'
                f'{pif.form.put_button_input("wipe")}\n'
                f'{pif.form.put_button_input("pad")}\n'
                f'{pif.form.put_checkbox("repl", [(1, "Replace")], presets.get("repl", []))}\n'
                f'{pif.form.put_checkbox("save", [(1, "Save")], presets.get("save", []))}\n')
            # if pif.is_allowed('m'):  # pragma: no cover
            #     print('Var: ' + pif.form.put_text_input('v', 8, value=pif.form.get_str('v', '')))
        qf = ",".join([str(x) for x in self.q])
        ostr += (
            f'{pif.form.put_button_input('mass')}\n'
            f'{pif.form.put_button_input('clean')}\n'
            f'{useful.fmt.link('/mass/photogs/', 'Credit')}\n'
            f'{pif.form.put_select('credit', photogs, selected=self.credit, blank='')}\n'
            f'Bounds: {pif.form.put_text_input('q', 80, value=qf, id="q")}\n'
            f'<br><span id="ima_info"></span>&nbsp;\n'
            f'{pif.form.put_hidden_input(cc=presets.get('cc', ''))}\n'
        )
        return xs, ys, ostr

    def save_file(self, ofi):
        nname = self.nname
        if nname:
            if '.' not in nname:
                nname = nname + self.fn[self.fn.rfind('.'):]
        else:
            if '.' in self.fn:
                nname = self.fn[:self.fn.rfind('.')] + '_s' + self.fn[self.fn.rfind('.'):]
            else:
                nname = self.fn + '_s'
        pth = os.path.join(self.tdir, nname)
        imglib.simple_save(ofi, pth)
        file_log(nname, self.tdir)
        useful.msg.write(f'saving to {pth} {imglib.get_size(pth)}<br>')
        return nname

    def save_presets(self):
        if self.save:  # and os.path.exists(os.path.join(self.tdir, '.ima')):
            presets = {
                "unlv": [int(self.unlv)],
                "unlh": [int(self.unlh)],
                "rl": [int(self.rl)],
                "rh": [int(self.rh)],
                "rr": [int(self.rr)],
                "fh": [int(self.fh)],
                "fv": [int(self.fv)],
                "pr": [int(self.pr)],
                "repl": [int(self.repl)],
                "tysz": self.tysz,
                "cc": self.cc,
                "ov": self.ov,
                "cpmv": self.cpmv,
            }
            imglib.write_presets(self.tdir, presets)
            # open(os.path.join(self.tdir, '.ima'), 'w').write(str(presets))

    def shape_image(self):
        useful.msg.write(
            'shape_image', self.pth, self.nname, self.q, self.target_size, self.original_size, self.rf, '<br>')
        ofi = imglib.shaper(self.pth, self.nname, self.q, self.target_size, self.original_size, self.rf)
        return self.save_file(ofi)

    def shrink_image(self):
        ofi = imglib.shrinker(self.pth, self.nname, self.q, self.target_size, self.rf)
        return self.save_file(ofi)

    def crop_image(self):
        ofi = imglib.cropper(self.pth, self.nname, self.q, self.rf)
        return self.save_file(ofi)

    def wipe_image(self):
        ofi = imglib.wiper(self.pth, self.q, self.original_size, self.unlv, self.unlh)
        return self.save_file(ofi)

    def pad_image(self):
        ofi = imglib.padder(self.pth, self.target_size)
        return self.save_file(ofi)

    def mass_clean(self):
        useful.msg.write('mass_clean', self.pth, '<hr>')
        nname_root = self.fn
        if '.' in nname_root:
            nname_root = nname_root[:nname_root.rfind('.')]
        for pref in mbdata.ImgSiz.common_sizes():
            nname = f'{nname_root}_{pref.value}{f".{self.ot}" if self.ot else ""}'
            useful.fil.delete(os.path.join(self.tdir, nname))

    def mass_resize(self, pif, desc=''):
        # pif.ren.message(self.__dict__, '<br>')
        var = self.var.lower()
        man = self.man.lower()
        ostr = (
            f'mass_resize pth {self.pth} tdir {self.tdir}" fn {self.fn} ot {self.ot} '
            f'os {self.original_size} | {man} {var}<hr>')

        # nname_root = self.man if self.man else self.fn
        nname_root = self.fn
        if self.suff:
            nname_root += '-' + self.suff
        if len(nname_root) > 2 and nname_root[0] in mbdata.ImgSiz.sizes() and nname_root[1] == '_':
            nname_root = nname_root[2:]
        if '.' in nname_root:
            nname_root = nname_root[:nname_root.rfind('.')]
        xos, yos = self.original_size

        ot = '.' + self.ot if self.ot else self.fn[self.fn.rfind('.') + 1:]
        ddir = self.dest or self.tdir
        outnam = f'_{nname_root}{ot}'
        tdir = self.tdir[2:] if self.tdir.startswith('./') else self.tdir[1:] if self.tdir.startswith('/') else self.tdir
        self.unlv = False
        if (tdir.startswith('lib/prod/pack') or
                tdir.startswith('lib/set/pack') or
                tdir.startswith('lib/prod/playset') or
                tdir.startswith('lib/set/playset') or
                tdir.startswith('lib/prod/carry')):
            prefs = 'mlh'
            self.unlv = True
        elif tdir.startswith('lib/prod'):
            prefs = 'm'
            self.unlv = True
        elif tdir.startswith('lib/set'):
            prefs = 'smlh'
        elif tdir.startswith('lib/pub'):
            self.unlv = True
            if self.dest == config.ImgDir.BOX.rel or tdir == config.ImgDir.BOX.rel:
                prefs = 'spm'
            else:
                prefs = 'smlh'
        else:
            ddir = config.ImgDir.VAR.rel if var else config.ImgDir.MAN.rel
            prefs = 'tsml'
            outnam = '_' + man + ('-' + var if var else '') + ot
        outnam = outnam.lower()

        largest = None
        for pref in prefs:
            if xos < mbdata.ImgSiz(pref).size_x:
                break
            self.nname = f'{nname_root}_{pref}{ot}'
            self.set_target_size(mbdata.ImgSiz(pref).size)
            dnam = pref + outnam
            dpth = os.path.join(ddir, dnam)
            ostr += f'resizing {tdir}/{self.nname} to {dpth}<br>'
            if self.unlv and self.unlh:
                nname = self.crop_image()
            elif self.unlv or self.unlh:
                nname = self.shrink_image()
            else:
                nname = self.shape_image()
            useful.fil.mover(os.path.join(tdir, nname), dpth, mv=True, ov=True)
            useful.fil.touch(dpth)
            largest = dpth
            ostr += f'<br><img src="/{dpth}"><hr>'

        # if not var:
        #     dpth = os.path.join('.' + config.ImgDir.MAN_ICON.top, 'i' + man + '.gif')
        #     pif.ren.message('creating icon', self.tdir, self.nname, 'to', dpth, '<br>'  # no pif)
        #     imglib.create_icon(pif, man, name='')
        #     pif.ren.message(f'<br><img src="/{dpth}"><hr>')

        if self.mv:
            useful.fil.delete(self.pth, True)

        if largest:  # and log_action:
            title = f'{self.man}-{self.var}'
            cred = pif.form.get_str('credit')
            if cred:
                photog = pif.dbh.fetch_photographer(cred)
                if photog and not photog['flags'] & config.Flag.PHOTOGRAPHER_PRIVATE:
                    title += ' credited to ' + photog['name']
                else:
                    cred = ''
            url = pif.secure_prod + '/' + largest
            link = f"{pif.secure_prod}/id/{self.man}/{self.var}/"
            ostr += 'Credit added: ' + str(pif.dbh.write_photo_credit(cred, ddir, self.man, self.var)) + '<br>'
            ostr += 'Post to Tumblr: ' + tumblr.Tumblr(pif).create_photo(caption=title, source=url, link=link) + '<br>'

        return ostr


@basics.cgi_page
def cgi_imawidget_main(pif):
    pif.restrict('v')

    ostr = ''
    eform = EditForm(pif)
    eform.read(pif)

    pif.ren.title = pif.ren.pagetitle = f'{pif.ren.img.pic_dir}/{eform.fn}'
    pif.ren.set_page_extra(pif.ren.increment_js)

    if not pif.is_allowed('ma'):
        raise useful.SimpleError('Unauthorized', status=401)

    if eform.fn and os.path.exists(os.path.join(eform.tdir, 'descr.log')):
        # This is for /inc!  If I delete it again, I'll be pissed.
        descs = open(os.path.join(eform.tdir, 'descr.log')).readlines()
        descs = dict([x.strip().split('\t', 1) for x in descs])
        # mod_id, var_id, year, comment
        ostr += f"{descs.get(os.path.splitext(eform.fn)[0], '').replace('\t', '<br>')}\n<hr>\n"

    if eform.keep:
        ostr += picker(pif, eform.fn)
        ostr += pif.ren.img.format_required(
            [eform.fn[:eform.fn.rfind('.')]], suffix=eform.fn[eform.fn.rfind('.') + 1:], also={"border": "0"}) + '<br>\n'
        return pif.ren.format_template('blank.html', content=ostr)

    ostr += show_var_info(pif, eform.man, eform.var)

    is_edited = eform.is_edited
    try:
        found = eform.action(pif)
        if found['act']:
            nfn = found['fn']
            if os.path.exists(nfn):
                pass
            elif eform.cycle:
                # dl, gl, ol, sl, xl = imglib.get_dir(eform.tdir)
                files = imglib.get_dir(eform.tdir)
                while files['graf']:
                    if files['graf'][0] == nfn:
                        files['graf'].pop()
                    else:
                        nfn = files['graf'][0]
                        break
            ostr += f'{useful.fmt.link(f'/traverse/?d={eform.tdir}', eform.tdir)}\n'
            if nfn:
                ostr += f' / {useful.fmt.link(f'/traverse/?d={eform.tdir}&f={eform.fn}', eform.fn)}\n'
            ostr += '<br>\n'

        elif eform.clean:
            eform.mass_clean()
            ostr += show_editor(pif, eform)
        elif eform.mass:
            if eform.man and eform.var:
                ostr += useful.fmt.button("promote", f'/id/{eform.man}/{eform.var}/promote/')
                ostr += ''.join([
                    x for x in 'TSML' if os.path.exists(f'{config.ImgDir.MAN.rel}/{x}_{eform.man.lower()}.jpg')])
            ostr += eform.mass_resize(pif, "from library")
        elif eform.wipe:
            eform.save_presets()
            eform.fn = eform.wipe_image()
            ostr += show_editor(pif, eform)
        elif eform.pad:
            eform.save_presets()
            eform.fn = eform.pad_image()
            ostr += show_editor(pif, eform)
        elif eform.resize:
            eform.save_presets()
            eform.fn = eform.shape_image()
            # show_redoer(pif, eform)
            # print(pif.ren.img.format_required([eform.fn], also={"border": "0"}), '<br>')
            ostr += show_editor(pif, eform)
        elif eform.crop:
            eform.save_presets()
            eform.fn = eform.crop_image()
            # show_redoer(pif, eform)
            # print(pif.ren.img.format_required([eform.fn], also={"border": "0"}), '<br>')
            ostr += show_editor(pif, eform)
        elif eform.shrink:
            eform.save_presets()
            eform.fn = eform.shrink_image()
            # show_redoer(pif, eform)
            # print(pif.ren.img.format_required([eform.fn], also={"border": "0"}), '<br>')
            ostr += show_editor(pif, eform)
        else:
            ostr += show_editor(pif, eform)
            is_edited = False
    except Exception:
        useful.msg.show_error()
        is_edited = False
        raise

    if is_edited:
        ostr += useful.fmt.button('replace', '/upload/', args={
            'act': 1, 'd': eform.tdir, 'f': eform.nname, 'newname': {eform.fn}, 'rename': 1, 'cpmv': 'm', 'ov': 1})

    return pif.ren.format_template('blank.html', content=ostr)


# -- stitch


class StitchForm(object):
    def __init__(self, verbose=False):
        self.verbose = verbose
        super().__init__()

    def read(self, pif):
        self.file_count = pif.form.get_int('fc')
        self.fsl = list()
        for file_num in range(0, self.file_count + 1):
            fs = dict()
            if pif.form.has(f'fn_{file_num}'):
                fs['fn'] = pif.form.get_str(f'fn_{file_num}')
            fs['n'] = f'{file_num}'
            if file_num < self.file_count - 2:
                fs['x1'] = pif.form.get_int(f'x1_{file_num}')
                fs['y1'] = pif.form.get_int(f'y1_{file_num}')
                fs['x2'] = pif.form.get_int(f'x2_{file_num}')
                fs['y2'] = pif.form.get_int(f'y2_{file_num}')
            elif file_num == self.file_count - 2:
                if pif.form.get_str('q') != '':
                    fs['x1'], fs['y1'], fs['x2'], fs['y2'] = [int(x) for x in pif.form.get_str('q').split(',')]
                else:
                    fs['x1'] = fs['y1'] = 0
                    fs['x2'], fs['y2'] = imglib.get_size(fs['fn'])
            elif file_num == self.file_count - 1:
                if fs.get('fn', '').startswith('http://'):
                    fs['fn'] = fs['fn'][fs['fn'].find('/', 7) + 1:]
#            if self.verbose:
#                print(file_num, fs, '<br>')
            self.fsl.append(fs)
        self.limit_x = pif.form.get_int('limit_x', 999999)
        self.limit_y = pif.form.get_int('limit_y', 999999)
        self.finish = pif.form.has('finish')
        self.finalize = pif.form.has('finalize')
        self.in_list = pif.form.get_list('in')
        self.src_dir = pif.form.get_str('f')
        self.dst_dir = pif.form.get_str('o')
        return self

    def write(self, pif):
        header = '\n'.join([
            f'{self.fsl}<br>',
            '<form action="/stitch/" name="myForm" onSubmit="return getValueFromApplet()">\n',
            pif.create_token(),
            pif.form.put_hidden_input(fc=self.file_count + 1),
        ])
        columns = ['name', 'image']
        entries = []
        for fs in self.fsl:
            num = fs['n']
            fn = fs.get('fn', '').strip()
            name = image = fn_size = ''
            if 'x1' in fs:
                name = fn
                image = '\n'.join([
                    f"X ({fs['x1']}, {fs['x2']}), Y ({fs['y1']}, {fs['y2']})",
                    pif.form.put_hidden_input({
                        f'fn_{num}': fn, f'x1_{num}': fs['x1'], f'y1_{num}': fs['y1'],
                        f'x2_{num}': fs['x2'], f'y2_{num}': fs['y2']})])
            elif fn:
                fnkey = f"fn_{num}"
                if 'x1' not in fs and os.path.exists(fn):
                    x, y = imglib.get_size(fn)
                    self.limit_x = min(x, self.limit_x)
                    self.limit_y = min(y, self.limit_y)
                    fn_size = f'<br>{x}, {y})'
                name = f'{fn} {fn_size}'
                image = (f'Nonexistant: {os.getcwd()}/{fn}' if not os.path.exists(fn) else
                         self.show_widget(fn) + pif.form.put_hidden_input({fnkey: fn}))
            else:
                fnkey = f"fn_{self.file_count}"
                name = f"Next: {pif.form.put_text_input(fnkey, 80)}"
                image = (
                    pif.form.put_button_input() + ' ' +
                    pif.form.put_button_input('finalize') + ' ' +
                    ' x ' + pif.form.put_text_input('limit_x', 5, value=self.limit_x) +
                    'y ' + pif.form.put_text_input('limit_y', 5, value=self.limit_y) +
                    pif.form.put_checkbox('or', [('h', 'horizontal')]))
            entries.append({'name': name, 'image': image})
        footer = (
            f'{pif.form.put_text_input('q', id='q')}<br>\n'  # for imawidget
            'Debug: <span id="ima_debug">Debug output here.</span>\n'
            '</form>')

        lsection = render.Section(
            colist=columns, range=[render.Range(entry=entries)], noheaders=True,
            header=header,
            footer=footer)
        return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)

    def show_widget(self, filepath):
        x, y = imglib.get_size(filepath)
        dic = {'file': 'https://' + os.environ['SERVER_NAME'] + '/' + filepath, 'width': x, 'height': y}
        return javasc.def_edit_app % dic

    def finish_picture(self, pif):
        useful.msg.write(pif.form.get_form(), '<hr>')
        for fn in pif.form.get_list('in'):
            useful.fil.trash(*fn.rsplit('/', -1), silent=False)
        useful.fil.mover(pif.form.get_str('f'), pif.form.get_str('o'), mv=True, ov=True)

    def perform(self, pif):
        if pif.form.has('finish'):
            return self.finish_picture(pif)
        elif pif.form.has('finalize'):
            return self.finalize_picture(pif)
        else:
            return self.write(pif)
        return ''

    def finalize_picture(self, pif):
        final = self.fsl[-2].get('fn', '').strip()
        if not final:
            final = self.fsl[0]['fn'].rsplit('.', 1)
            final = final[0] + '_st.' + final[1]
        self.fsl = self.fsl[:-2]
        ostr = str(self.fsl)

        fa = list()
        minx = miny = None
        columns = ['name', 'image']
        entries = []
        input_files = list()
        for fs in self.fsl:
            img = fs['fn']
            input_files.append(img)
            crop_l = int(fs['x1'])
            crop_r = int(fs['x2'])
            crop_t = int(fs['y1'])
            crop_b = int(fs['y2'])
            x, y = imglib.get_size(img)
            fa.append((img, x, y, crop_l, crop_t, crop_r, crop_b))
            cx = crop_r - crop_l
            cy = crop_b - crop_t
            if not minx or cx < minx:
                minx = cx
            if not miny or cy < miny:
                miny = cy
            name = fs['fn']
            image = f"X ({fs['x1']}, {fs['x2']}), Y ({fs['y1']}, {fs['y2']})"
            entries.append({'name': name, 'image': image})
        useful.msg.write(f'Stitching... {final}')
        imglib.stitcher(final, fa, pif.form.get_str('or') == 'h', minx, miny, self.limit_x, self.limit_y, verbose=True)
        time.sleep(2)
        useful.msg.write(' ... Finished.<br>')

        d, f = os.path.split(final)
        ostr = str(show_picture(pif, f, d))    # this right here doesn't work but everything else seems to
        # orig = input_files[0][input_files[0].rfind('/') + 1:]
        ostr += '<br><form>Final resting place:'
        ostr += pif.create_token()
        ostr += pif.form.put_text_input('o', 80, value=f'{input_files[0]}')
        ostr += pif.form.put_hidden_input(f='{d}/{f}')
        for fn in input_files:
            ostr += pif.form.put_hidden_input({'in': fn})
        ostr += pif.form.put_button_input('finish')
        ostr += '</form>'

        lsection = render.Section(
            colist=columns, range=[render.Range(entry=entries)], noheaders=True,
            header='',
            footer=ostr)
        return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


@basics.cgi_page
def cgi_stitch_main(pif, verbose=False):
    pif.ren.title = 'stitch'
    return StitchForm(verbose).read(pif).perform(pif)


# -- pictures


def casting_pictures(pif, mod_id, direc):
    fl = glob.glob(f'{direc}/{mod_id}*.*') + glob.glob(f'{direc}/?_{mod_id}*.*')
    if not fl:
        return ''
    fl.sort()
    olst = [f'<h3>{direc}</h3>']
    if direc == config.ImgDir.ADD.rel:
        olst.append(useful.fmt.button('describe', useful.fmt.editor_link('attribute_picture',
                    mod_id=mod_id)) + '<br>')
    for fn in fl:
        olst.append(f'<a href="/imawidget/?d={direc}&f={fn[fn.rfind("/") + 1:]}&man={mod_id}">'
                    f'<img src="../{fn}">{fn}</a><br>')
    olst.append('<hr>')
    return '\n'.join(olst)


def lineup_pictures(pif, lup_models):
    olst = ['<h3>Lineup Models</h3>']
    lup_models.sort(key=lambda x: x['lineup_model.year'])
    for mod in lup_models:
        if mod['section.img_format']:
            mod['filename'] = mod['section.img_format'] % mod['lineup_model.number'] + '.jpg'
            mod['filepath'] = mod['page_info.pic_dir'] + '/' + mod['filename']
            if os.path.exists(mod['filepath']):
                olst.append(useful.fmt.link('/imawidget/', f'<img src="../{mod["filepath"]}">',
                            args={'d': mod['page_info.pic_dir'], 'f': mod['filename'], 'man': mod['lineup_model.mod_id']}))
    olst.append('<hr>')
    return '\n'.join(olst)


@basics.cgi_page
def cgi_pictures_main(pif):
    mod_id = pif.form.get_id('m', defval='')
    pif.ren.title = f'pictures - {mod_id}'
    ostr = ''
    if mod_id:
        if pif.form.get_bool('t'):
            tilldir = 'lib/tilley'
            prefixes = imglib.get_tilley_file(pif)
            for prefix in prefixes.get(mod_id.lower(), []):
                ostr += f'<h3>{prefix}</h3>\n'
                imgs = pif.ren.img.find_list(prefix, wc='*', suffix='*', pdir=tilldir)
                for img in imgs:
                    if pif.form.get_bool('import'):
                        useful.fil.mover(os.path.join(tilldir, img),
                                         os.path.join('lib', 'man', mod_id.lower(), img), mv=True, ov=False)
                    else:
                        ostr += pif.ren.img.format_src(tilldir + '/' + img) + '\n'
                    ostr += f'<br>{img}<br>\n'
            ostr += f'<a href="/id/{mod_id}/pics/?t=1&import=1">{pif.form.put_text_button("import")}</a>\n'
        else:
            for cdir in [config.ImgDir.MAN.rel, config.ImgDir.VAR.rel, config.ImgDir.MAN_ICON.rel, config.ImgDir.ADD.rel]:
                ostr += casting_pictures(pif, mod_id.lower(), cdir) + '\n'
            ostr += lineup_pictures(pif, pif.dbh.fetch_casting_lineups(mod_id)) + '\n'
    else:
        ostr += 'Huh?\n'
    return pif.ren.format_template('blank.html', content=ostr)


# -- icon


def icon_main(pif, *mod_ids):
    title = pif.switch['b'][-1] if pif.switch['b'] else 'mb2'
    name = pif.switch['n'][-1].split(';') if pif.switch['n'] else None
    mandict = {x['base_id.id'].lower(): pif.dbh.make_man_item(x) for x in pif.dbh.fetch_casting_list()}

    if mod_ids and mod_ids[0] == '-a':
        for manitem in mandict.values():
            imglib.create_icon(pif, manitem.id.lower(), name or manitem.iconname, title)
    elif mod_ids:
        for man in mod_ids:
            if manitem := mandict.get(man.lower()):
                imglib.create_icon(pif, man.lower(), name or manitem.iconname, title)
            else:
                useful.msg.write(man, 'not in list')
    else:
        useful.msg.write('huh?')


# -- bits


@basics.cgi_page
def cgi_bits_main(pif):
    # colors would be cool but not enough to actually work on it
    years = {
        '': {'r': '#'},
        '1998': {'d': config.ImgDir.PROD_MT_LAUREL.rel, 'p': '1998', 'r': 'ur'},
        '1999': {'d': config.ImgDir.PROD_MT_LAUREL.rel, 'p': '1999', 'r': 'urd'},
        '2000': {'d': config.ImgDir.PROD_MT_LAUREL.rel, 'p': '2000', 'r': 'urdab'},
        '2002': {'d': config.ImgDir.PROD_MT_LAUREL.rel, 'p': '2002', 'r': 'ur'},
        '2003': {'d': config.ImgDir.PROD_MT_LAUREL.rel, 'p': '2003', 'r': 'ur'},
        '2004': {'d': config.ImgDir.PROD_MT_LAUREL.rel, 'p': '2004', 'r': 'ur'},
        '2008': {'d': config.ImgDir.PROD_EL_SEG.rel, 'p': '2008', 'r': 'u'},
        '2009': {'d': config.ImgDir.PROD_EL_SEG.rel, 'p': '2009', 'r': 'u'},
    }

    yearlist = sorted(years.keys())
    entries = [
        {f'{y}-{r}': y for y in yearlist for r in years[y]['r']},
        {f'{y}-{r}': r.upper() for y in yearlist for r in years[y]['r']},
    ]

    entries += [
        {f'{y}-{r}':
            f'{a}' if r == '#' else
            f'<img src="../{f'{years[y]['d']}/{y}{r}s{a:02}.gif'}">'
            if os.path.exists(f'../htdocs/{years[y]['d']}/{y}{r}s{a:02}.gif') else
            "&nbsp;" for y in yearlist for r in years[y]['r']} for a in range(1, 21)]

    llineup = render.Listix(section=[render.Section(
        colist=[f'{y}-{r}' for y in yearlist for r in years[y]['r']], range=[render.Range(entry=entries)], noheaders=True)])

    return pif.ren.format_template('simplix.html', listix=llineup)


# -- image


@basics.cgi_page
def cgi_image_main(pif):
    # this one gets to be a special snowflake
    fpath = os.path.join(pif.form.get_str('d', '.'), pif.form.get_str('f', ''))
    if not os.path.exists(fpath):
        raise useful.SimpleError(f'{fpath} does not exist', status=404)
    print('Content-Type: image/jpeg\n')
    print(open(os.path.join(pif.form.get_str('d', '.'), pif.form.get_str('f', '')), "rb").read())


# -- thumber


@basics.cgi_page
def cgi_thumber_main(pif):
    # this one gets to be a special snowflake
    os.environ['PATH'] += ':/usr/local/bin'

    # pif.restrict('a')

    print('Content-Type: image/gif\n')

    dir = pif.form.get_str('d', '.')
    fil = pif.form.get_str('f', '')
    pth = os.path.join(dir, fil)

    x = 100
    outf = useful.sub.pipe_chain(
        open(pth),
        imglib.import_file(pth) + [["/usr/local/bin/pamscale", "-xsize", str(x)]] +
        imglib.export_file('tmp.gif'), stderr=useful.sub.open_write_dev_null(), verbose=False)

    print(outf)


# -- photographers


def credit_show(pif, cred):
    url = ''
    if cred['photo_credit.path'] == config.ImgDir.MAN.rel:
        url = f"/id/{cred['photo_credit.name']}/"
    elif cred['photo_credit.path'] == config.ImgDir.VAR.rel:
        mod, var = cred['photo_credit.name'].split('-', 1)
        url = f"/id/{mod}/{var}/"
    elif cred['photo_credit.path'] == config.ImgDir.ADD.rel:
        url = f"/id/{cred['photo_credit.name'][2:].split('-', 1)[0]}/"
    elif cred['photo_credit.path'] in [
            config.ImgDir.PROD_EL_SEG.rel, config.ImgDir.PROD_LRW.rel, config.ImgDir.PROD_LSF.rel,
            config.ImgDir.PROD_MT_LAUREL.rel, config.ImgDir.PROD_MWORLD.rel, config.ImgDir.PROD_TYCO.rel,
            config.ImgDir.PROD_UNIV.rel]:
        name = cred['photo_credit.name'][2:] if cred['photo_credit.name'][1] == '_' else cred['photo_credit.name']
        url = f'/year/{name[:4]}/{name[4].upper()}/?lty=all#{name[5:]}'
    # elif cred['photo_credit.path'] == 'pic/set/convoy':
    img = pif.ren.img.format_required(
        cred['photo_credit.name'], pdir=cred['photo_credit.path'], made=True,
        largest=mbdata.ImgSiz.LARGE, preferred=mbdata.ImgSiz.SMALL, also={'width': 200})
    return f'<div class="entry">{useful.fmt.link(url, img)}</div>'


def photog_ind(pif, photog):
    img = pif.ren.img.format_required(
        photog['c.name'], pdir=photog['c.path'], made=True,
        largest=mbdata.ImgSiz.LARGE, preferred=mbdata.ImgSiz.SMALL, also={'width': 200})
    return (
        '<div class="entry">'
        f'<span class="name">{useful.fmt.link(photog['url'], photog['name'])}</span><br>'
        f'<a href="/photog/{photog['id']}/">{img}<br>'
        f'{photog['count']} credit{useful.plural(photog['count'])}</a></div>')


@basics.cgi_page
def cgi_photographers(pif):
    photog_id = pif.form.get_str('id')
    header = footer = ''
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/photogs/', 'Photographers')
    if photog_id:
        photog = pif.dbh.fetch_photographer_counts(photog_id)
        if not photog:
            raise useful.SimpleError('That photographer was not found.', status=404)
        photog = photog[0]
        pif.ren.hierarchy_append(f'/photogs/{photog_id}/', photog['name'])
        pif.ren.title = photog['name']
        page = pif.form.get_int('p')
        entries = [render.Entry(text=credit_show(pif, x))
                   for x in pif.dbh.fetch_photo_credits_page(photog_id, page=page)]
        if page > 0:
            footer += useful.fmt.button('previous', f'/photog/{photog_id}/{page - 1}/')
        if (page + 1) * 100 < photog['count']:
            if footer:
                footer += ' - '
            footer += useful.fmt.button('next', f'/photog/{photog_id}/{page + 1}/')
        header += f'{photog['count']} credit{useful.plural(photog['count'])}'
        if photog["count"] > 100:
            header += f' - Page {page + 1}'
        if photog['url']:
            header += f" - {useful.fmt.button('visit website', photog['url'])}"
    else:
        # hide private
        entries = [render.Entry(text=photog_ind(pif, x)) for x in pif.dbh.fetch_photographer_counts()]
    lsection = render.Section(range=[render.Range(entry=entries)])
    llineup = render.Matrix(section=[lsection], header=header, footer=footer)
    return pif.ren.format_template('simplix.html', nofooter=True,
                                   matrix=llineup.prep())


# -- commands


def add_credits(pif, photographer_id, *args):
    for fn in args:
        if '/' not in fn:
            useful.msg.write('must have path:', fn)
        else:
            pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(photographer_id, *fn.rsplit('/', 1)))


def ren(pth, cas, ov, nv):
    fl = glob.glob(os.path.join(pth, f'?_{cas}-{ov}.jpg'))
    for fn in fl:
        nn = f"{fn[:fn.rfind('-')]}-{nv}.jpg"
        print('ren', fn, nn)
        if not os.path.exists(nn):
            os.rename(fn, nn)


def fix_pix(pif, *caslist):
    pth = config.ImgDir.VAR.rel
    # piclist = []
    casvars = {}

    for pic in glob.glob(os.path.join(pth, '*.jpg')):
        pic = pic[len(pth) + 1:-4]
        if pic[1] != '_' and pic.find('-') < 0:
            print('bad:', pic)
            continue
        pic = pic[2:]
        cas, var = pic.split('-', 1)
        casvars.setdefault(cas, [])
        casvars[cas].append(var)

    if not caslist:
        caslist = sorted(casvars.keys())

    for cas in caslist:
        dbvars = pif.dbh.fetch_variations(cas)
        # casvar = casvars.get(cas, [])
        # print(cas, [x['variation.var'].lower() for x in dbvars])
        for var in casvars[cas]:
            # print(' ', var)
            found = False
            for dbvar in dbvars:
                if dbvar['variation.var'].lower() == var:
                    found = True
                    # print('    Ok', cas, var)
                    break  # ok!
                if ('0' + dbvar['variation.var']).lower() == var:
                    ren(pth, cas, var, var[1:])
                    found = True
                    break
                if ('00' + dbvar['variation.var']).lower() == var:
                    ren(pth, cas, var, var[2:])
                    found = True
                    break
            if not found:
                if os.path.exists(useful.fil.relpath(config.LibDir.MAN.rel, cas)):
                    for src in glob.glob(os.path.join(pth, f'?_{cas}-{var}.jpg')):
                        if not os.path.exists(useful.fil.relpath(config.LibDir.MAN.rel, cas + src[src.rfind('/'):])):
                            print('should rename', src,
                                  useful.fil.relpath(config.LibDir.MAN.rel, cas + src[src.rfind('/'):]))
                            # os.rename(src, useful.fil.relpath(config.LibDir.MAN.rel, cas + src[src.rfind('/'):]))
                else:
                    print('    Bad var:', cas, var, [x['variation.var'] for x in dbvars])

            for dbvar in dbvars:
                if not dbvar['variation.picture_id']:
                    fn = dbvar['variation.mod_id'] + '-' + dbvar['variation.var'] + '.jpg'
                    ensmallen(config.ImgDir.VAR.rel, fn)


def ensmallen(pdir, fn):
    ipth = useful.fil.relpath(pdir, 's_' + fn).lower()
    opth = useful.fil.relpath(pdir, 't_' + fn).lower()
    if os.path.exists(ipth) and not os.path.exists(opth):
        print('ensmallen', fn)
        pipes = [['/usr/local/bin/jpegtopnm'], ["/usr/local/bin/pamscale", "-xsize", str(100)],
                 ['/usr/local/bin/pnmtojpeg']]
        open(opth, 'w').write(useful.sub.pipe_chain(open(ipth), pipes, stderr=None))


# ---- count ---------------------------------


def count_blisters(fl):
    fn_re = re.compile(r'[0-9][0-9][a-z][0-9][0-9]*\.')
    cnt = 0
    for fn in fl:
        m = fn_re.match(fn)
        if m:
            pass  # print(fn, 'yes')
            cnt += 1
        else:
            pass  # print(fn, '-')
    return cnt


def count_castings(fl):
    fn_re = re.compile(r'[a-z]_(?P<c>[a-z0-9]*)(-[a-z0-9]*)?\.')
    cnt = 0
    for fn in fl:
        m = fn_re.match(fn)
        if m:
            pass  # print(fn, m.group('c'))
            if m.group('c') in castings:
                cnt += 1
        else:
            pass  # print(fn, '-')
    return cnt


def count_all(fl):
    return len(fl)


def zero(fl):
    return 0


def check_library(pif):
    fl = os.listdir(config.LibDir.MAN.rel)
    ml = [x.lower() for x in pif.dbh.fetch_casting_ids()]
    for f in sorted(set(fl) - set(ml)):
        if not f.endswith('~') and '.' not in f:
            print(f)


def count_images(pif):
    print("This has not been rewritten to match the moved directories.")
    global castings
    castings = [x.lower() for x in pif.dbh.fetch_casting_ids()]

    dirs = [
        (config.ImgDir.ACC.top, count_all),
        (config.ImgDir.ADD.top, zero),
        (config.ImgDir.ADS.top, zero),
        (config.ImgDir.ART.top, zero),
        (config.ImgDir.BLISTER.top, count_all),
        (config.ImgDir.BOOK.top, zero),
        (config.ImgDir.BOX.top, zero),
        (config.ImgDir.CAT.top, zero),
        (config.ImgDir.PROD_CODE_2.top, count_all),
        (config.ImgDir.COLL_43.top, zero),
        (config.ImgDir.PROD_COLL_64.top, count_all),
        (config.ImgDir.CONVOY.top, zero),
        (config.ImgDir.ERRORS.top, zero),
        (config.ImgDir.MAN_ICON.top, zero),
        (config.ImgDir.KING.top, zero),
        (config.ImgDir.LESNEY.top, zero),
        (config.ImgDir.PROD_LRW.top, count_blisters),
        (config.ImgDir.PROD_LSF.top, count_blisters),
        (config.ImgDir.MAKE.top, zero),
        (config.ImgDir.MAN.top, count_castings),
        (config.ImgDir.PROD_MWORLD.top, count_blisters),
        (config.ImgDir.PROD_EL_SEG.top, count_blisters),
        (config.ImgDir.PROD_MT_LAUREL.top, count_blisters),
        (config.ImgDir.PROD_PACK.top, zero),
        (config.ImgDir.PICS.top, zero),
        (config.ImgDir.PROD_SERIES.top, count_all),
        (config.ImgDir.SKY.top, count_all),
        (config.ImgDir.PROD_TYCO.top, count_blisters),
        (config.ImgDir.PROD_UNIV.top, count_blisters),
        (config.ImgDir.VAR.top, count_castings),
    ]

    t = 0
    for dirpath, counter in dirs:
        fl = os.listdir('.' + dirpath)
        dt = counter([x for x in fl if x.endswith('.jpg')])
        dt += counter([x for x in fl if x.endswith('.gif')])
        print(dirpath, dt)
        t += dt
    print(t)


def check_credits(pif):
    creds = pif.dbh.fetch_photo_credits()  # (photographer_id='DT')
    pif.dbh.depref('photo_credit', creds)
    for cred in creds:
        fn = '/'.join(pif.ren.img.find_file(cred['name'], prefix='s', pdir=cred['path']))
        if fn == '/':
            print('name not found for', fn)
        elif fn:
            sz = imglib.get_size(fn)
            if not sz:
                print('size not found for', fn)
#            else:
#                print(sz, fn)
        else:
            print('file not found for', fn)


def check_orphan_credits(pif):
    creds = pif.dbh.depref('photo_credit', pif.dbh.fetch_photo_credits(path=config.ImgDir.VAR.rel))
    credd = {x['name']: x for x in creds}
    vars = {(x['mod_id'] + '-' + x['var']).lower(): x
            for x in pif.dbh.depref('variation', pif.dbh.fetch_variations_bare())}
    for cred in creds:
        if cred['name'] in vars:
            v = vars[cred['name']]
            if v['picture_id'] and v['var'] != v['picture_id']:
                c2 = credd.get(v['mod_id'].lower() + '-' + v['picture_id'].lower())
                print(cred['id'], cred['name'], cred['photographer_id'], v['picture_id'],
                      c2['photographer_id'] if c2 else None)


def set_photog_name(pif, photog_id, name):
    photog = pif.dbh.fetch_photographer(photog_id)
    values = photog.todict()
    values['name'] = name
    pif.dbh.write_photographer(photog_id, values, verbose=True)


def resize_pix(pif, newsize, pdir, fn):
    newx = mbdata.ImgSiz(newsize).size_x
    newname = f'{newsize}_{fn[2:]}'
    open(f'{pdir}/{newname}', 'wb').write(imglib.resizer(f'{pdir}/{fn}', newname, x=newx))


def add_pattern(pif, pdir, photog, pat):
    prefs, paths = imglib.read_credit_patterns(pif, photog)
    pdir = pdir.lower()
    if pdir in prefs.get(pat, []):
        print(pdir, pat, "already")
    else:
        pif.dbh.write_credit_pattern(pdir, photog, pat)


# ---- ---------------------------------------


cmds = {
    ('i', icon_main, "icon: [-a] [-b banner] [-n name] mod_id ..."),
    ('f', fix_pix, "fix pix: mod_id ..."),
    ('r', resize_pix, "resize pix: <new size> <dir> <pic>"),
    ('c', count_images, "count"),
    ('l', check_library, "check library"),
    ('k', check_credits, "check credits"),
    ('o', check_orphan_credits, "check orphan credits"),
    ('a', add_credits, "add credit: photog picture ..."),
    ('n', set_photog_name, "set photographer name: id name"),
    ('p', add_pattern, "add pattern: dir photog pattern"),
}


# ---- ---------------------------------------


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list(cmds=cmds, dbedit='', switches='av', options='bn')
