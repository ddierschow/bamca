#!/usr/local/bin/python

import datetime
import filecmp
import glob
from io import open
import os
import pprint
import re
import requests
import stat

import basics
import config
import images
import imglib
import mbdata
import tumblr
import useful


def show_list(pif, title, tdir, fl, view=False):
    if not fl:
        return ''
    # mlen = reduce(lambda x, y: max(x, len(y)), fl, 0)
    mlen = max([len(x) for x in fl])
    cols = max(1, 120 // max(1, mlen))
    clen = (len(fl) - 1) // cols + 1
    ffl = [fl[(x * clen):((x + 1) * clen)] for x in range(0, cols)]
    ostr = f'<h4>{title} ({len(fl)})</h4>\n'
    ostr += '<table width="100%"><tr valign=top>\n'
    for cl in ffl:
        ostr += f'<td width="{100 // cols}%">\n'
        for f in cl:
            root, ext = useful.fil.root_ext(f.strip())
            perms = os.stat(f'{tdir}/{f}')[stat.ST_MODE]
            ostr += (
                f'<i>{f}</i>' if f[0] == '.' else
                useful.fmt.link('/traverse/', f, args={'d': f'{tdir}/{f}'}) if stat.S_ISDIR(perms) else
                useful.fmt.link('/traverse/', f, args={'d': tdir, 'f': f}) if tdir.startswith('../') else
                useful.fmt.link('/traverse/', f, args={'d': tdir, 'f': f}) if tdir.endswith('.dat') else
                f if (perms & 5) == 0 else
                f'<a href="../{tdir}/{f}">{f}</a>' if ext not in mbdata.ImgType.itypes() else
                f'<a href="/{tdir}/{f}">{f}</a>' if view else
                useful.fmt.link('/imawidget/', f, args={'d': tdir, 'f': f})
            ) + '<br>\n'
        ostr += "</td>\n"
    ostr += "</tr></table>\n"
    ostr += '<br><hr>\n'
    return ostr


def show_dir(pif, tform):
    targs, credits = make_targs(pif, tform.dirname)
    if not os.path.exists(tform.tdir):
        raise useful.SimpleError('Path does not exist.', status=404)

    ostr = '<hr>\n'
    # dl, gl, ol, sl, xl = imglib.get_dir(tform.tdir)
    files = imglib.get_dir(tform.tdir, name_has=tform.has, reverse=tform.rev)

    ostr += show_list(pif, files['titles']['dir'], tform.tdir, files['dir'], tform.view)

    if files['graf']:
        if tform.graf:
            ostr += f'<h4>{files["titles"]["graf"]} ({len(files["graf"])})</h4><div class="glist">\n'
            for f in files['graf']:
                perms = os.stat(f'{tform.tdir}/{f}')[stat.ST_MODE]
                ostr += (
                    f if (perms & 4) == 0 else
                    useful.fmt.link(
                        '/imawidget/', f'<img src="../{tform.tdir}/{f}" border=0>{f}<br>',
                        args={'d': tform.tdir, 'f': f, 'man': tform.mod, 'newvar': tform.var, 'cy': 0, 'suff': tform.suff})
                    if tform.graf else
                    f'<a href="../{tform.tdir}/{f}">{f}</a>'
                ) + '<br>\n' + check_image(pif, targs, os.path.join(pif.ren.img.pic_dir, f), credits)
            ostr += '</div><hr>\n'
        else:
            ostr += show_list(pif, files['titles']['graf'], tform.tdir, files['graf'], tform.view)

    ostr += show_list(pif, files['titles']['log'], tform.tdir, files['log'], tform.view)
    ostr += show_list(pif, files['titles']['dat'], tform.tdir, files['dat'], tform.view)
    ostr += show_list(pif, files['titles']['exe'], tform.tdir, files['exe'], tform.view)
    ostr += show_list(pif, files['titles']['other'], tform.tdir, files['other'], tform.view)

    if pif.ren.is_admin:
        ostr += useful.fmt.link("/upload/", pif.form.put_text_button('upload'), args={'d': tform.tdir}) + '\n'

    if files['graf']:
        ostr += '<form action="/traverse/">\n' + pif.create_token()
        ostr += useful.fmt.button('show all pictures', '/traverse/', args={'g': 1, 'd': tform.tdir}) + ' or \n'
        ostr += f'Pattern {pif.form.put_text_input("p", 40)}\n'
        ostr += pif.form.put_hidden_input(d=tform.tdir)
        ostr += pif.form.put_checkbox('r', [('1', 'Reverse',)])
        ostr += pif.form.put_checkbox('du', [('1', 'Dupes',)])
        ostr += pif.form.put_checkbox('co', [('1', 'Compact',)])
        ostr += pif.form.put_checkbox('th', [('1', 'Thumbs',)])
        ostr += pif.form.put_checkbox('si', [('1', 'Sized',)])
        ostr += pif.form.put_checkbox('mr', [('1', 'Recent',)])
        ostr += pif.form.put_checkbox('cr', [('1', 'Credited',)])
        if pif.ren.is_admin:
            lty = [('nrm', 'Normal',), ('shc', 'Categorize',), ('mss', 'VMass',), ('pms', 'PMass',),
                   ('shm', 'Shelve',), ('suf', 'Resuffix',), ('crd', 'Credit',)]
            ostr += '<br>'
            ostr += pif.form.put_radio('lty', lty, 'nrm')
        ostr += pif.form.put_button_input()
        ostr += '<br>\n'
        ostr += f'Size X {pif.form.put_text_input('sx', 6)}\n'
        ostr += f'Size Y {pif.form.put_text_input('sy', 6)}\n'
        ostr += '</form>\n'
    return ostr


def check_image(pif, targs, src, credits):
    ssize = os.stat(src).st_size
    ostr = ''
    for tf in targs:
        if tf[1] == ssize and filecmp.cmp(tf[0], src):
            ostr += tf[0][tf[0].rfind('/') + 1:] + ' ' + credits.get(tf[0], '') + '<br>'
    return ostr


def img(pif, args, base='', shlv=False, cate=False, rsuf=False, sx=0, sy=0, mss=False, pms=False, cred=False,
        targs=[], credits={}, mans={}, also={}, cpct=False, pfxs=[]):
    libdir = config.LibDir.ROOT.rel if cate else config.LibDir.MAN.rel
    nalso = {'border': 0}
    nalso.update(also)
    if sx:
        nalso['width'] = sx
    if sy:
        nalso['height'] = sy
    ostr = '' if cpct else '<tr>\n'
    args.sort()
    for arg in args:
        f_st = os.stat(os.path.join(pif.ren.img.pic_dir, arg))
        f_date = str(datetime.datetime.fromtimestamp(f_st.st_mtime)) if not cpct else ''
        root, ext = useful.fil.root_ext(arg.strip())
        inp = ''
        pic = pif.ren.img.format_required([root], suffix=ext, also=nalso)
        if shlv or cate:
            inp += f" {libdir}/{pif.form.put_text_input(f'lib.{arg}', 20)}"
            for man in sorted(mans.keys()):
                for pref in mans[man]:
                    if root.startswith(pref):
                        inp += f' {man}'
        elif mss:
            inp += f'''<br>{pif.form.put_text_input(f'var.{arg}', 20)} var'''
        elif pms:
            inp += f'''<br>{pif.form.put_text_input(f'nam.{arg}', 20)} nam'''
        elif rsuf:
            inp += f'''{pif.form.put_text_input(f'rsfx.{arg}', 20)} rsfx'''
        elif cred:
            fn = arg[:arg.find('.')] if '.' in arg else arg
            fn = fn[2:] if (fn[0] in 'sml' and fn[1] == '_') else fn
            inp += f'''{pif.form.put_text_input(f'cred.{fn}', 12, value=cred.get(fn, ''))} cred'''
        else:
            pic = useful.fmt.link('/imawidget/', pic, args={'d': pif.ren.img.pic_dir, 'f': arg, 'cy': 0})
            if arg == base:
                inp = (
                    pif.form.put_checkbox('rm', [(arg, 'rm')]) +
                    pif.form.put_checkbox('mv', [(f'{arg} {root}z.{ext}', 'mv')]))
            elif base:
                inp = (
                    pif.form.put_checkbox('rm', [(arg, 'rm')]) +
                    pif.form.put_checkbox('mv', [(f'{arg} {base}', 'mv')]))
            else:
                inp = (
                    pif.form.put_checkbox('rm', [(arg, 'rm')]) +
                    pif.form.put_text_input(f'ren.{arg}', 32) + ' rename')
        if not cpct:
            inp += f' {f_date}'
            if pfxs:
                for x in pfxs:
                    if arg.startswith(x[0]):
                        inp += f'<br>{x[1]} ({x[2]})'
        if cpct:
            ostr += f'<div class="filc">{pic}<br>{arg}<br>{inp}</div>\n'
        else:
            # this drops the class stuff so that might have an implication
            ostr += f'  <td>{pic}<br>{arg}{inp}</td>'
        return ostr

        if mss or pms:
            ostr += '</td><td>'
            ostr += check_image(pif, targs, os.path.join(pif.ren.img.pic_dir, arg), credits)
    if not cpct:
        ostr += '</tr>\n'
    return ostr


def flist_sort(flist, tform):
    if tform.rcnt and not tform.sizd:
        # stat tdir+fn, get st_mtime, sort by date
        tlist = [os.stat(os.path.join(tform.tdir, fn)).st_mtime for fn in flist]
        flist.sort(key=dict(zip(flist, tlist)).get, reverse=True)
    else:
        flist.sort()


def make_targs(pif, dirname):
    return ([(x, os.stat(x).st_size)
             for x in sorted(glob.glob(f'{config.ImgDir.VAR.rel}/l_{dirname}-*.*'))],
            {f'{config.ImgDir.VAR.rel}/l_{x["photo_credit.name"]}.jpg': x['photographer.id']
             for x in pif.dbh.fetch_photo_credits_for_vars(config.ImgDir.VAR.rel, dirname)})


def show_imgs(pif, tform):
    credit_file = imglib.get_credit_file(pif)

    def get_cred_for_file(fn):
        for x, y in credit_file.get(tform.tdir, {}).items():
            if fn.startswith(x):
                return y
        return ''

    ostr = f'<hr>\n<form action="/traverse/" method="post">{pif.create_token()}'
    plist = tform.patt.split(',')
    img_args = {'shlv': tform.shlv, 'cate': tform.cate, 'sx': tform.szx, 'sy': tform.szy, 'mss': tform.mss,
                'pms': tform.pms, 'cpct': tform.cpct}
    if tform.mss:
        ostr += 'Credit ' + pif.form.put_text_input('credit', 4, value=pif.form.get_str('credit'))
        ostr += '<br>\n'
        img_args['targs'], img_args['credits'] = make_targs(pif, tform.dirname)
    elif tform.pms:
        # maybe put size here?  assume m_
        ostr += f"Credit {pif.form.put_text_input('credit', 4)}\n{pif.form.put_hidden_input(tysz='m')}\n<br\n"
        img_args['targs'] = []
    elif tform.shlv and tform.dirname == 'tilley':
        img_args['mans'] = imglib.get_tilley_file(pif)
    elif tform.crdt:
        img_args['pfxs'] = imglib.get_credit_prefixes(pif)
    if tform.cred:
        img_args['cred'] = {x['photo_credit.name']: x['photographer.id']
                            for x in pif.dbh.fetch_photo_credits(path=tform.tdir)}
    elif tform.tdir.startswith(config.LibDir.MAN.rel):
        pass  # img_args['cred'] = {
    for pent in plist:
        flist = useful.fil.read_dir(pent, tform.tdir)
        if tform.sizd:
            flist = list(set([x[2:] for x in flist if len(x) > 2 and x[1] == '_']))
        flist_sort(flist, tform)
        img_also = {'width': '200'} if tform.thum else {}
        img_args['also'] = img_also
        if tform.cpct:
            ostr += '<div class="filt">\n'
            for fp in flist:
                if tform.sizd:
                    for fn in useful.fil.read_dir(f'?_{fp}', pif.ren.img.pic_dir):
                        ostr += '<div class="filc">\n'
                        img_also['title'] = fn
                        ostr += img(pif, fp, **img_args)
                        ostr += '</div>\n'
                    ostr += '<br>\n'
                else:
                    ostr += '<div class="filc">\n'
                    img_also['title'] = fp
                    ostr += img(pif, [fp], **img_args)
                    ostr += '</div>\n'
            ostr += '</div>\n'

        else:
            ostr += '<table class="glist">\n'
            for fp in flist:
                if tform.sizd:
                    dlist = useful.fil.read_dir(f'?_{fp}', pif.ren.img.pic_dir)
                    flist_sort(dlist, tform)
                    if not tform.dups or len(dlist) > 1:
                        ostr += img(pif, dlist, **img_args)
                else:
                    img_also['title'] = fp
                    # also sized + dups
                    if tform.dups:
                        root, ext = useful.fil.root_ext(fp)
                        dlist = useful.fil.read_dir(f'{root}*{ext}', pif.ren.img.pic_dir)
                        if len(dlist) > 1:
                            flist_sort(dlist, tform)
                            ostr += img(pif, dlist, fp, **img_args)
                    else:
                        ostr += img(pif, [fp], rsuf=tform.rsuf, **img_args)
            ostr += '</table>\n'
            ostr += '<hr>\n'
    ostr += pif.form.put_hidden_input(d=tform.tdir, sc=1)
    if tform.cate:
        ostr += pif.form.put_hidden_input(pre='', lty='shc')
    elif tform.shlv:
        ostr += pif.form.put_hidden_input(pre='man', lty='shc')
    elif tform.rsuf:
        ostr += pif.form.put_hidden_input(lty='suf')
    elif tform.mss:
        ostr += f"{pif.form.put_hidden_input(lty='mss')}promote {pif.form.put_text_input('msspromote', 20)}\n"
    elif tform.pms:
        ostr += pif.form.put_hidden_input(lty='pms')
    elif tform.cred:
        ostr += pif.form.put_hidden_input(lty='crd')
    ostr += pif.form.put_button_input() + '</form>'
    ostr += useful.fmt.link("/upload/", pif.form.put_text_button('upload'), args={'d': tform.tdir, 'r': 'unset'}) + '\n'
    return ostr


def show_script(pif, tform):
    # capture output with the StringIO trick!
    ostr = ''
    if tform.mss:
        return do_var_masses(pif, tform)
    if tform.pms:
        return do_prod_masses(pif, tform)
    if tform.rsuf:
        for fn, suf in tform.rsfx:
            root, ext = os.path.splitext(fn)
            if '-' in root:
                root = root[:root.find('-')]
            nfn = root + '-' + suf + ext
            ostr += f'{fn} {root}-{suf}{ext} <br>\n'
            useful.fil.mover(os.path.join(tform.tdir, fn), os.path.join(tform.tdir, nfn), mv=True, inc=True)
        return ostr
    if tform.cred:
        for fn, cred in pif.form.get_list(start='cred.'):
            ostr += f'{fn} {cred} <br>\n'
            pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(cred, tform.tdir, fn, verbose=False))
        return ostr
    rend = dict(tform.renl)
    ostr += '<pre>\n'
    for ren in tform.renl:
        fn = ren[1]
        if '.' not in fn:
            fn += ren[0][ren[0].rfind('.'):]
        if not os.path.exists(fn):
            useful.fil.mover(os.path.join(tform.tdir, ren[0]), os.path.join(tform.tdir, fn), mv=True, inc=True)
        else:
            ostr += f'#ren {os.path.join(tform.tdir, ren[0], os.path.join(tform.tdir, fn))}\n'
    for lb in tform.libl:
        dest = lb[1]  # we might have renamed this...
        if lb[0] in rend:
            lb[0] = rend[lb[0]]
        useful.fil.make_dir(useful.fil.relpath(config.LibDir.ROOT.rel, tform.pre, dest), 0o775)
        useful.fil.mover(os.path.join(
            tform.tdir, lb[0]), useful.fil.relpath(config.LibDir.ROOT.rel, tform.pre, dest, lb[0]), mv=True, inc=True)
    for rm in tform.rml:
        if os.path.exists(os.path.join(tform.tdir, rm)):
            useful.fil.mover(os.path.join(tform.tdir, rm), None, mv=True)
    for mv in tform.mvl:
        fsp = mv.split(' ')
        if os.path.exists(os.path.join(tform.tdir, fsp[0])):
            useful.fil.mover(os.path.join(tform.tdir, fsp[0]), os.path.join(tform.tdir, fsp[1]), mv=True, inc=True)
    ostr += '</pre>\n'
    return ostr


def do_var_masses(pif, tform):
    ostr = ''
    for fn, var in pif.form.get_list(start='var.'):
        ostr += f'<hr>\n{fn} {var} <br>\n'
        eform = images.EditForm(pif, tdir=pif.ren.img.pic_dir, fn=fn)
        eform.ot = 'jpg'
        eform.tysz = 's'
        eform.read_file('')
        eform.man = eform.calc_man()
        eform.var = eform.nvar = var
        eform.mass_resize(pif)
    var_id = pif.form.get('msspromote')
    if var_id:
        mod_id = eform.calc_man()
        imglib.promote_picture(pif, mod_id, var_id)
    return ostr


def do_prod_masses(pif, tform):
    ddir = mbdata.pic_dir(tform.tdir)
    ostr = f'{pif.form.get_str("credit")} {ddir} <br>\n'
    if not os.path.exists(ddir):
        raise useful.SimpleError('Path does not exist.', status=404)
    siz = pif.form.get('tysz')
    cred = pif.form.get_str('credit')
    if cred:
        photog = pif.dbh.fetch_photographer(cred)
        if not photog:
            cred = ''
    for fn, nam in pif.form.get_list(start='nam.'):
        ostr += '<hr>\n'
        ostr += f'{fn} {ddir} {siz} {nam} <br>\n'

        rf = [False, False, False, False, False]
        pth = tform.tdir + '/' + fn
        q = (0, 0,) + imglib.get_size(pth)
        nname = f'{ddir}/{siz}_{nam}.jpg'
        ts = (400, 0)
        ofi = imglib.shrinker(pth, nname, q, ts, rf)
        imglib.simple_save(ofi, nname)
        images.file_log(nname, tform.tdir)
        url = pif.secure_prod + nname[1:]
        link = pif.secure_prod
        title = nam
        if cred and not photog['flags'] & config.Flag.PHOTOGRAPHER_PRIVATE:
            title += ' credited to ' + photog['name']
        pif.ren.message('Post to Tumblr: ', tumblr.Tumblr(pif).create_photo(caption=title, source=url, link=link))
        pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(cred, ddir, nam))
    return ostr


def show_file(pif, tform):  # this all is SO suss
    if not os.path.exists(tform.tdir + '/' + tform.fnam):
        raise useful.SimpleError('Path does not exist.', status=404)

    def dest_button(pif, button):
        return (useful.fmt.button(button, f"{pif.request_uri}&{button}=1&act=1")
                if button == 'delete' or os.path.exists(os.path.join(tform.tdir, button)) else '')

    ostr = ''.join([dest_button(pif, x) for x in ['delete', 'archive', 'fixed', 'spam']])
    _, ext = useful.fil.root_ext(tform.fnam)
    if ext in mbdata.ImgType.itypes():
        ostr += show_picture(pif, tform.fnam)
    elif tform.tdir.startswith('../../comments'):
        fil = open(tform.tdir + '/' + tform.fnam).read()
        if '{' in fil and '}' in fil:
            data = eval(fil[fil.index('{'):fil.rindex('}') + 1])
            ostr += f"{fil[:fil.index('{')]}<p><dl>" + ''.join([
                f'<dt> {key} </dt><dd> {val} </dd>\n' for key, val in sorted(data.items())])
            ostr += f"</dl>{fil[fil.rindex('}') + 1]}"
        else:
            ostr += f'<p> {fil}\n'
    elif tform.tdir == '../../logs':
        fil = open(tform.tdir + '/' + tform.fnam).readlines()
        if tform.fnam.startswith('2'):
            for i, ln in enumerate(fil):
                if ln.startswith('uri = '):
                    fil[i] = f"""uri = <a href="{ln[9:-4]}">{ln[9:-4]}</a>\n"""
                    break
        elif '.exc2' in tform.fnam:
            for i, ln in enumerate(fil):
                p1, p2 = ln.strip().rsplit(' ', 1)
                fil[i] = f'{p1} <a href="{p2}">{p2}</a>\n'
        ostr += f'<p><div class="monospace">\n<pre>\n{"".join(fil)}</pre>\n</div>\n'
    else:
        ostr += '<p>\n'
        fil = open(tform.tdir + '/' + tform.fnam).readlines()
        for i, ln in enumerate(fil):
            if ln.startswith('uri = '):
                fil[i] = f"""uri = <a href="{ln[9:-4]}">{ln[9:-4]}</a>\n"""
                break
        ostr += '<br>'.join(fil) + '\n'
    return ostr


# for things out of http space:
# print('<img src="/image/?d=%s&f=%s">' % (pif.ren.img.pic_dir, fn))
def show_picture(pif, fn, pdir=None):
    pdir = pdir or pif.ren.img.pic_dir
#    if pdir:
#        pif.ren.img.pic_dir = pdir
    # picker(pif, form, fn)
    root, ext = useful.fil.root_ext(fn.strip())
    pif.ren.comment(root, ext)
    return (
        f'<table><tr><td></td><td>{pif.ren.img.format_art("hruler.gif")}</td></tr>\n'
        f'<tr><td valign="top">{pif.ren.img.format_art("vruler.gif")}</td><td valign="top">\n'
        f'<a href="/image/?d={pdir}&f={fn}"><img src="/image/?d={pdir}&f={fn}"></a>\n</td></tr></table>\n')


def do_action(pif, tform):
    ostr = '<div class="warning">\n'
    # nfn = images.action(pif, tform.tdir, tform.fnam, tform.act)
    af = imglib.ActionForm(pif)
    af.read(pif.form)
    nfn = af.action(pif, tform.tdir, tform.fnam)['fn']
    ostr += '</div><br>\n'
    if nfn:
        ostr += show_picture(pif, nfn)
    else:
        tform.graf = 0
        ostr += show_dir(pif, tform)
    return ostr


class TraverseForm(object):
    def __init__(self):
        pass

    def read(self, pif):
        self.tdir = pif.form.get_str('d', '.')
        pif.ren.set_pic_dir(self.tdir)
        if self.tdir.endswith('/'):
            self.dirname = self.tdir[self.tdir[:-1].rfind('/') + 1:-1]
        elif '/' in self.tdir:
            self.dirname = self.tdir[self.tdir.rfind('/') + 1:]
        else:
            self.dirname = self.tdir
        if self.tdir.startswith('./lib') or self.tdir.startswith('lib'):
            self.alt = mbdata.pic_dir(self.tdir)
        elif self.tdir.startswith('./pic') or self.tdir.startswith('pic'):
            self.alt = mbdata.lib_dir(self.tdir)
        else:
            self.alt = ''
        self.libl = pif.form.get_list(start='lib.', defval='')
        self.renl = pif.form.get_list(start='ren.', defval='')
        self.rsfx = pif.form.get_list(start='rsfx.', defval='')
        # cols = ''  # pif.form.get_str('cols')
        # h = 0  # pif.form.get_int('h')
        self.sorty = pif.form.get_int('sort')
        self.rev = pif.form.get_int('r')
        self.view = pif.form.get_bool("v")
        self.graf = pif.form.get_int("g")
        self.fnam = pif.form.get_str("f")
        self.patt = pif.form.get_str("p")
        self.has = pif.form.get_str("has")
        self.suff = pif.form.get_str("suff")
        self.dups = pif.form.get_int("du")
        self.cpct = pif.form.get_int("co")
        self.thum = pif.form.get_int("th")
        self.cate = pif.form.get_radio("lty", "shc")
        self.mss = pif.form.get_radio("lty", "mss")
        self.pms = pif.form.get_radio("lty", "pms")
        self.shlv = pif.form.get_radio("lty", "shm")
        self.rsuf = pif.form.get_radio("lty", "suf")
        self.cred = pif.form.get_radio("lty", "crd")
        self.sizd = pif.form.get_int("si")
        self.rcnt = pif.form.get_int("mr")
        self.crdt = pif.form.get_int("cr")
        self.scrt = pif.form.get_int('sc')
        self.act = pif.form.get_int('act')
        self.cycle = pif.form.get_int("cy")  # srsly?
        self.mvl = pif.form.get_list('mv')
        self.rml = pif.form.get_list('rm')
        self.pre = pif.form.get_str('pre')
        self.mod = pif.form.get_str('mod')
        if not self.mod:
            self.mod = pif.form.get_str('man')
        self.var = pif.form.get_str('var')
        self.szx = pif.form.get_int("sx")
        self.szy = pif.form.get_int("sy")

        pif.ren.title = self.tdir
        if self.fnam:
            pif.ren.title += '/' + self.fnam
        return self


@basics.cgi_page
def cgi_main(pif):  # traverse main
    os.environ['PATH'] += ':/usr/local/bin'
    pif.restrict('vma')
    tform = TraverseForm().read(pif)

    pif.ren.set_page_extra(pif.ren.increment_js)
    ostr = str(pif.form.get_form()) + '\n'
    if tform.alt:
        ostr += useful.fmt.link(f'/traverse/?d={tform.alt}', tform.alt)
    ostr += '<br>\n'
    if tform.patt:
        ostr += 'show_imgs<br>\n'
        ostr += show_imgs(pif, tform)
    elif tform.scrt:
        ostr += 'show_script<br>\n'
        ostr += show_script(pif, tform)
    elif tform.act:
        ostr += 'show_action<br>\n'
        ostr += do_action(pif, tform)
    elif tform.fnam:
        ostr += 'show_file<br>\n'
        ostr += show_file(pif, tform)
    else:
        ostr += 'show_dir<br>\n'
        ostr += show_dir(pif, tform)
    return pif.ren.format_template('blank.html', content=ostr)


# ----- updcommits -----------------------------------------------------

'''
This script takes commits from the git log and puts them
into the site activity table in the database.

It also does some other housekeeping: man2csv, and writing
the config file for php's use.
'''


def read_commits(endtime):
    log = useful.sub.simple_process(("/usr/local/bin/git", "log",))
    commits = list()
    # Date:   Fri Jun 13 19:26:34 2014 +0200
    for log_msg in mbdata.commit_re.split(log):
        if log_msg.find('Merge: ') >= 0:
            continue
        m = mbdata.commit_date_re.search(log_msg)
        if not m:
            continue
        s = m.group('d')
        commit = dict()
        commit['by_user_id'] = 1
        commit['name'] = 'commit'
        commit['description'] = log_msg.split('\n', 4)[4].strip()
        commit['timestamp'] = datetime.datetime.strptime(s, '%a %b %d %X %Y')
        if commit['timestamp'] <= endtime:
            continue
        commits.append(commit)
    commits.sort(key=lambda x: x['timestamp'])
    return commits


def write_php_config_file(pif):
    print("Writing PHP config file.")
    fin = open('../bin/config.py').readlines()
    fout = ['<?php\n', '// Generated file.  Do not modify.\n']
    for ln in fin:
        if ln.startswith('#'):
            ln = '//' + ln[1:]
        elif ln.find('=') >= 0:
            ln = '$' + ln.replace('\n', ';\n')
        fout.append(ln)
    fout.append('?>\n')
    open('../htdocs/config.php', 'w').writelines(fout)
    print()


def write_jinja2_config_file(pif):
    print("Writing Jinja2 config file.")
    fin = open('../bin/config.py').readlines()
    fout = ['{# Generated file.  Do not modify. #}\n']
    for ln in fin:
        if ln.startswith('#!'):
            continue
        elif ln.startswith('#'):
            ln = '{' + ln.strip() + ' #}\n'
        elif '0x' in ln:
            idx = ln.find('0x')
            ln = '{% set ' + ln[:idx] + str(eval(ln[idx:].strip())) + ' %}\n'
        elif '=' in ln:
            ln = '{% set ' + ln.strip() + ' %}\n'
        fout.append(ln)
    open('../templates/config.html', 'w').writelines(fout)
    print()


def check_lib_man(pif):
    man_ids = set([x.lower() for x in pif.dbh.fetch_casting_ids()])
    man_lib = set(os.listdir(config.LibDir.MAN.rel))
    print("id's without libraries:")
    print(' '.join(sorted(man_ids - man_lib)))
    print()
    print("libraries without id's:")
    print(' '.join(sorted(man_lib - man_ids)))


def write_version_file(pif):
    print("Writing version file.")
    version = useful.sub.simple_shell_command('git describe --tags --abbrev=0').stdout.strip()
    ostr = f'''<?php
$version = "V. {version}";
$next_down_time = "Nothing planned."
?>
'''
    open('version.txt', 'wt').write(ostr)


wiki_transform = {
    "References": '',
    "External links": '',
    "1 to 100 range": 'MB',
    "1-100 Series": 'MB',
    "1-100 series": 'MB',
    "1-102 Series": 'MB',
    "1-120 Series": 'MB',
    "1-120 range": 'MB',
    "1-125 Series": 'MB',
    "1-75 Range": 'MB',
    "1-75 Series": 'MB',
    "1-75 range": 'MB',
    "1-75 series": 'MB',
    "10-Packs": '10P',
    "5-Packs": '5P',
    "900 Range": 'TP',
    "900": 'TP',
    "Accesory Packs": 'AP',
    "Accessory Packs": 'AP',
    "Action Farming": 'FM',
    "Additional 2008 releases": 'Other',
    "Additional 2011 Releases": 'Other',
    "Additional 2012 Releases": 'Other',
    "Adventure 2000": 'A2K',
    "Battle Kings": 'BK',
    "Coca-Cola Series": 'CK',
    "Construction": 'CS',
    "Convoy": 'CY',
    "Convoys": 'CY',
    "Dinky Collection": 'DY',
    "Emergency": 'EM',
    "External Links": "Ext",
    "King Size": 'KS',
    "Lesney Editions": 'LE',
    "Licensed 5-Packs": 'L5P',
    "Limited Edition": "LE",
    "Major Packs": 'MP',
    "Matchbox 75": 'MB',
    "Matchbox Across America 50th Birthday Series": 'AAM',
    "Matchbox Birthday Hunts": 'BH',
    "Matchbox Originals": 'MO',
    "Matchbox Series 1-75": 'MB',
    "Matchbox Series No. 1-42": 'MB',
    "Matchbox Series Nos 1 to 29": 'MB',
    "Matchbox Series Nos. 1-75": 'MB',
    "Matchbox Series": 'MB',
    "Models of Yesteryear": 'MOY',
    "New Superfast": 'NSF',
    "Other Series": 'Other',
    "Other series": 'Other',
    "Real Working Rigs": 'RWR',
    "Roman Numerals": 'RN',
    "Sea Kings": 'SeaK',
    "See Also": 'Other',
    "See also": 'Other',
    "Series 1-75": 'MB',
    "Sky Busters": 'SB',
    "Sky-Busters": 'SB',
    "Skybusters": 'SB',
    "Specials": 'Spec',
    "Speed Kings": 'SpK',
    "Super Convoys": 'SCY',
    "Super Kings": 'SK',
    "Super Sparkers": "SSp",
    "SuperKings": 'SK',
    "Superfast Series": "SF",
    "Superkings": 'SK',
    "Two Packs": 'TP',
}


def write_wiki_file(pif):
    link_re = re.compile(r'<h2><span class="mw-headline" id="(?P<id>[^"]*)">(?P<n>[^<]*)</span>')
    with open('pages/wikidat.php', 'wt') as fh:
        fh.write('<?php\n\n// generated file, do not edit.\n\n$dat = [\n')

        # $d = [1 => ['a' => '1', 'b' => 2], ['c' => '3', 'd' => '4']];
        year = 1953
        while (True):
            base_url = f"https://matchbox.fandom.com/wiki/List_of_{year}_Matchbox"
            page = requests.get(base_url)
            if page.status_code != 200:
                break
            fh.write(f'  {year} => [\n    "{year}" => "{base_url}",\n')
            for k, v in link_re.findall(page.text):
                v = wiki_transform.get(v.strip(), v)
                if v:
                    fh.write(f'    "{k}" => "{v}",\n')
            fh.write('  ],\n')
            year += 1
            print('.', end='', flush=True)
        fh.write('];\n?>\n')
    print()


def write_repo_size(pif, dryrun=''):
    szfn = '../bin/fsizes.py'
    counts = {x: 0 for x in mbdata.repo_exts}

    fl = useful.sub.simple_shell_command("/usr/local/bin/git ls-files ..")
    for fn in fl.stdout.split('\n'):
        if '.' in fn:
            ext = fn[fn.rfind('.') + 1:]
            if ext in mbdata.repo_exts:
                try:
                    fim = open(fn).readlines()
                    counts[ext] += len(fim)
                except Exception:
                    pass
    counts['ver'] = useful.sub.simple_shell_command("/usr/local/bin/git describe --tags --abbrev=0").stdout.strip()
    if not dryrun:
        rsf = open(szfn, 'rt').readlines()
        rsf.insert(-1, f"    {counts},\n")
        open(szfn, 'wt').writelines(rsf)
    print('   ', counts)


def write_fields_file(pif):
    # types varchar(N) char(N) text int(N) tinyint(N) datetime timestamp
    tabs = {table: pif.dbh.describe_dict(table) for table in pif.dbh.table_data}
    for tab, values in tabs.items():
        for field, settings in values.items():
            del settings['extra']
            del settings['field']
            settings['type'] = (
                'char' if settings['type'].startswith('varchar') else
                'char' if settings['type'].startswith('char') else
                'int' if settings['type'].startswith('int') else
                'int' if settings['type'].startswith('tinyint') else settings['type'])
            settings['null'] = True if settings['null'] == 'YES' else False if settings['null'] == 'NO' else None
            if settings['default'] is None:
                del settings['default']
            if settings['type'] == 'text':
                settings['length'] = 256

    open('../bin/fields.py', 'wt').write(
        '# generated file, do not edit.\n# flake8: noqa: E122\n\nfields = \\\n' + pprint.pformat(tabs, width=125) + '\n')


cmds = [
    ('p', write_php_config_file, "write php config"),
    ('j', write_jinja2_config_file, "write jinja2 config"),
    ('m', check_lib_man, "check library man id's"),
    ('v', write_version_file, "write version file"),
    ('w', write_wiki_file, "write wiki file"),
    ('r', write_repo_size, "write repo size"),
    ('f', write_fields_file, "write fields file"),
]


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list('editor', cmds=cmds, dbedit='')
