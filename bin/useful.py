#!/usr/local/bin/python

# Things that are generally useful but require nothing other
# than standard libraries.

import datetime
from dateutil.parser import parse
import filecmp
import glob
from io import open
import itertools
import jinja2
import os
from PIL import Image
import random
import re
import stat
import string
import subprocess
import urllib
import urllib.parse

TRASH_DIR = '/lib/trash'
alnum = string.digits + string.ascii_lowercase
idchars = string.digits + string.ascii_letters + '._-'
verbose = False

if os.getenv('REQUEST_METHOD'):  # is this apache?  # pragma: no cover
    import cgitb
    cgitb.enable()


class Redirect(Exception):
    def __init__(self, value, delay=0):
        self.value = value
        self.delay = delay

    def __str__(self):
        return repr(self.value)


class SimpleError(Exception):
    def __init__(self, value, status=404, data=''):
        self.value = value
        self.status = status
        self.data = data

    def __str__(self):
        return repr(self.value)


class FileOperations(object):

    @staticmethod
    def fix_path(path):
        path = path[2:] if path.startswith('./') else path[1:] if path.startswith('/') else path
        path = path[:-1] if path.endswith('/') else path
        return path

    @classmethod
    def relpath(cls, *args):
        args = [*args]
        if len(args) == 0:
            return '.'
        args[0] = cls.fix_path(args[0])
        if len(args) == 1:
            return args[0]
        if args[0] == '.':
            args = args[1:]
            args[0] = cls.fix_path(args[0])
        return os.path.join(*args)

    @staticmethod
    def read_dir(patt, tdir):
        odir = os.getcwd()
        os.chdir(tdir)
        flist = glob.glob(patt.strip())
        os.chdir(odir)
        return flist

    @staticmethod
    def root_ext(fn):
        '''Split fn into root and ext.  In this case, ext has no dot.

        >>> root_ext('abc.def')
        ('abc', 'def')
        >>> root_ext('.abc')
        ('.abc', '')
        >>> root_ext('abc.')
        ('abc', '')
        >>> root_ext('abc')
        ('abc', '')
        >>> root_ext('')
        ('', '')
        '''
        root, ext = os.path.splitext(fn)
        if ext.startswith('.'):
            ext = ext[1:]
        return root, ext

    @staticmethod
    def clean_name(f, morebad=''):
        badlist = [',', '#']

        n = f.strip()
        for b in badlist + list(morebad):
            n = n.replace(b, '_')
        # c = n.count('.')
        # if c > 0:
        #     n = n.replace('.', '_', c - 1)
        return n

    @staticmethod
    def is_good(fname, v=False):
        fname = os.path.normpath(fname)
        if not fname:
            if v:
                msg.comment("is_good B", os.getcwd(), fname)
            return False
        try:
            if not os.path.exists(fname):
                if v:
                    msg.comment("is_good N", os.getcwd(), fname)
                return False
        except Exception:
            msg.comment("is_good X1", os.getcwd(), fname)
            return False
        try:
            st = os.stat(fname)
        except Exception:
            msg.comment("is_good X2", os.getcwd(), fname)
            return False
        if (st[stat.ST_MODE] & 0x004) == 0:
            if v:
                msg.comment("is_good S", os.getcwd(), fname)
            return False
        if v:
            msg.comment("is_good +", os.getcwd(), fname)
        return True

    @staticmethod
    def make_dir(dst, perms):
        if not os.path.exists(dst):
            msg.warn('making', dst)
            try:
                os.mkdir(dst, perms)
            except Exception as e:
                msg.warn('- failed -', e)

    @staticmethod
    def touch(dst):
        os.utime(dst, None)

    def mover(self, src, dst, mv=False, ov=False, inc=False, silent=False):  # pragma: no cover
        msg.warn(f"mover {src} {dst} mv={mv} ov={ov} inc={inc} silent={silent}")

        def file_copy(src, dst, mv=False, silent=False):
            if not silent:
                msg.warn("move" if mv else "copy", src, dst)
            try:
                if mv:
                    os.rename(src, dst)
                else:
                    open(dst, 'wb').write(open(src, 'rb').read())
            except Exception as e:
                if not silent:
                    msg.warn("- failed -", e)

        addon = 0
        if dst and inc:
            root, ext = dst.rsplit('.', 1)  # for inc
        while 1:
            if src and dst and os.path.exists(src) and os.path.exists(dst) and os.path.samefile(src, dst):
                if not silent:
                    msg.warn("What? (silent)")
                return False
            if not os.path.exists(src):
                if not silent:
                    msg.warn(src, "- source not found")
            elif dst is None:
                if mv:
                    self.fil.delete(src)
                else:
                    if not silent:
                        msg.warn("Eh?")
                    return False
            elif not os.path.exists(dst):
                file_copy(src, dst, mv)
            elif filecmp.cmp(src, dst, False):
                if mv:
                    os.remove(src)
                    if not silent:
                        msg.warn(src, "- source removed")
                else:
                    if not silent:
                        msg.warn("files are identical")
            elif ov:
                # os.remove(dst)
                path, filename = dst.rsplit('/', 1)
                self.trash(path, filename)
                if not silent:
                    msg.warn(dst, "- old file overwritten")
                file_copy(src, dst, mv)
            elif inc:
                addon += 1
                dst = f"{root}-{addon}.{ext}"
                continue
            else:
                if not silent:
                    msg.warn("- destination exists")
                return False
            return True

    @staticmethod
    def delete(src, silent=False):  # pragma: no cover
        if not silent:
            msg.warn("rm", src)
        if os.path.exists(src):
            try:
                os.unlink(src)
                if not silent:
                    msg.warn("- removed")
            except Exception as e:
                if not silent:
                    msg.warn("- failed -", e)
                return False
        elif not silent:
            msg.warn("- not found")
        return True

    def save(self, pdir, fn, contents, overwrite=False):
        self.make_dir(pdir, 0o775)
        if '.' in fn:
            root, ext = fn.rsplit('.', 1)
        else:
            root = fn
            ext = ''
        ext = ext.lower()
        root = self.clean_name(root, '!@$%^&*()[]{}~`<>"+/')
        ext = self.clean_name(ext, '!@$%^&*()[]{}~`<>"+/')
        fn = f'{root}.{ext}'
        if os.path.exists(f"{pdir}/{fn}"):
            if overwrite:
                self.trash(pdir, fn)
            else:
                addon = 1
                while os.path.exists(f"{pdir}/{root}_{addon}.{ext}"):
                    addon += 1
                fn = f'{root}_{addon}.{ext}'
        if isinstance(contents, bytes):
            open(f"{pdir}/{fn}", 'wb').write(contents)
        else:
            open(f"{pdir}/{fn}", 'wt').write(str(contents))
        return fn

    def trash(self, pdir, fn, silent=True):
        self.mover(f'{pdir}/{fn}', self.relpath('.', TRASH_DIR, fn), mv=True, inc=True, silent=silent)

    @staticmethod
    def fn_dt(pfx='', sfx=''):
        return f"{pfx}{datetime.datetime.now().strftime('%Y%m%d.%H%M%S')}{sfx}"

    @staticmethod
    def exists(fn):
        return os.path.exists(f"{os.environ['DOCUMENT_ROOT']}{fn}")


class Formatter(object):

    def img_src(self, pth, alt=None, also={}):
        return f'<img src="{pth}"{self.also({"alt": alt}, also)}>'

    @staticmethod
    def also(also={}, style={}):
        nalso = dict(style)
        nalso.update(also)
        return ''.join([f' {tag}="{val}"' for tag, val in nalso.items() if val])

    @staticmethod
    def template(template, **kwargs):
        env = jinja2.Environment(loader=jinja2.FileSystemLoader('../templates'))
        env.filters['plural'] = plural
        tpl = env.get_template(template)
        return tpl.render(comments=msg._read_comments(), path_exists=os.path.exists, **kwargs)

    @staticmethod
    def button_name(name):
        return name.replace('<br>', '_').replace(' ', '_').lower()

    @staticmethod
    def button_label(name):
        return name.replace('_', ' ').upper()

    @staticmethod
    def hidden(text, hidden):
        return f'<i>{text}</i>' if hidden else text

    def link(self, url, txt=None, args={}, nstyle=None, also={}):
        txt = url if txt is None else str(txt)
        if url and args:
            url = f"{url}{'&' if '?' in url else '?'}{urllib.parse.urlencode(args)}"
        href = (
            txt if not url and not also else
            f'<a{self.also(also)}>{txt}</a>' if not url else
            f'<a href="{url}"{self.also(also)}>{txt}</a>')
        return f'<span{self.also(nstyle)}>{href}</nspan>\n' if nstyle else f'{href}\n'

    def editor_link(self, table, **kwargs):
        return f'/editor/{table}/' + ('?' + '&'.join([f'{key}={arg}' for key, arg in kwargs.items()]) if kwargs else '')

    def button(self, bname, link, args={}, also={}, lalso={}):
        imalso = dict({
            'class': 'textbutton',
            'onsubmit': 'this.disabled=true;',
        })
        imalso.update(also)
        btn = f'<div{self.also(imalso)}>{self.button_label(bname)}</div>'
        if link:
            btn = self.link(link, btn, args=args, also=lalso)
        return f"{btn}\n"

    @staticmethod
    def date(date):
        if date:
            try:
                date_ob = parse(date)
                return date_ob.strftime('%B %d, %Y' if len(date) > 7 else '%B, %Y' if len(date) > 4 else '%Y')
            except Exception:
                pass
        return ''

    @staticmethod
    def credit(credit):
        if credit:
            return (f'Photo credit: <a href="/photogs/{credit["photographer.id"]}/">'
                    f'{credit["photographer.name"]}</a>')
        return ''

    @staticmethod
    def modal(modal_id, content):
        return (
            f'<div id="{modal_id}" class="modal">\n'
            f'<div class="modal-content"><span class="close" id="{modal_id}.close">&times;</span>\n'
            f'{content}\n</div>\n</div>\n')

    @staticmethod
    def modal_link(modal_id, title):
        return f''' <a onclick="init_modal('m.{modal_id}');" class="modalbutton">{title}</a>\n'''

    @staticmethod
    def ul_list(ents):
        return f"<ul>\n{''.join([f'<li>{x}\n' for x in ents])}</ul>\n"

    @staticmethod
    def urljoin(*args):
        return urllib.parse.urljoin(*args)


class Messenger(object):

    def __init__(self):
        self._format_web = True
        self._pending_comments = list()
        self._header_done_flag = False
        self._partial_comment = None

    def reset(self):
        self._partial_comment = None

    def show_error(self):
        import traceback
        ostr = traceback.format_exc()
        if self._format_web:
            return f'<pre>{ostr}</pre>'
        return ostr

    def is_header_done(self, new_set=False):
        self._header_done_flag = self._header_done_flag or new_set
        return self._header_done_flag

    def tap_comments(self):
        ostr = '\n'.join([self._format_string(jump_the_gun=True, *x) for x in self._pending_comments])
        self._pending_comments = list()
        return ostr

    def header_done(self, is_web=True, silent=False):
        self._format_web = is_web
        self.is_header_done(True)
        ostr = self.tap_comments()
        if silent:
            return ostr
        if ostr:
            print(ostr)

    def warn(self, *args, **kwargs):
        self._write_string(*args, nonl=kwargs.get('nonl', False), warning=True, comment=False)

    def write(self, *args, **kwargs):
        self._write_string(*args, nonl=kwargs.get('nonl', False), warning=False, comment=False)

    def debug(self, *args, **kwargs):
        if verbose:
            self._write_string(*args, nonl=kwargs.get('nonl', False), warning=False, comment=False)

    def comment(self, *args, **kwargs):
        self._write_string(*args, nonl=kwargs.get('nonl', False), warning=False, comment=True)

    def _write_string(self, *args, **kwargs):
        ostr = self._format_string(*args, **kwargs)
        if ostr:
            print(ostr)

    def _format_string(self, *args, **kwargs):
        partial = kwargs.get('nonl')
        warning = kwargs.get('warning', False)
        comment = kwargs.get('comment', False)
        jump_the_gun = kwargs.get('jump_the_gun', False)
        if args and not self._partial_comment:
            if warning:
                args = ('!',) + args
            if comment:
                args = ('#',) + args
        if partial:
            if self._partial_comment is None:  # separate from empty list
                self._partial_comment = list()
            self._partial_comment.extend(args)
            args = []
        elif self._partial_comment:
            args = self._partial_comment + list(args)
            self._partial_comment = None
        if args:
            if not self.is_header_done() and not jump_the_gun:
                self._pending_comments.append(args)
            elif not self._format_web:
                return ' '.join([str(x) for x in args])
            elif args[0] == '#':
                return '<!-- ' + ' '.join([str(x) for x in args[1:]]) + ' -->'
            elif args[0] == '!':
                return f'<div class="warning">{" ".join([str(x) for x in args[1:]])}</div>'
            else:
                return ' '.join([str(x) for x in args]) + '<br>'
        return ''

    def _read_comments(self):
        comments = '\n'.join([' '.join([str(arg) for arg in args]) for args in self._pending_comments])
        self._pending_comments = list()
        return comments


class Subprocess(object):

    @staticmethod
    def open_input_file(pth):
        return open(pth, 'rb')

    @staticmethod
    def open_write_dev_null():
        return open('/dev/null', 'wb')

    @staticmethod
    def pipe_chain(inp, pipes, stderr=subprocess.PIPE, verbose=True):
        procs = []
        ch = '%'
        for cmd in pipes:
            if verbose:
                msg.write(ch, ' '.join(cmd), nonl=True)
            ch = '|'
            procs.append(subprocess.Popen(cmd, stdin=inp, stdout=subprocess.PIPE, stderr=stderr))
            # , text=True
            inp = procs[-1].stdout
        if verbose:
            msg.write()
        output = b''
        while True:
            o, e = procs[-1].communicate()
            output += o
            if procs[-1].returncode is not None:
                break
        return output

    @staticmethod
    def simple_process(cmd, message='', inp=subprocess.PIPE, stderr=None, verbose=False):
        ch = '%'
        if verbose:
            msg.write(ch, ' '.join(cmd), nonl=True)
        proc = subprocess.Popen(cmd, stdin=inp, stdout=subprocess.PIPE, stderr=stderr, text=True)
        output = ''
        o, e = proc.communicate(message)
        while proc.returncode is None:
            output += o
            o, e = proc.communicate()
        return output

    @staticmethod
    def simple_shell_command(cmd, message='', inp=subprocess.PIPE, stderr=None, verbose=False):
        if verbose:
            msg.write('%', cmd)
        output = subprocess.run(
            cmd, stdin=inp, text=True, shell=True, capture_output=True, encoding='utf8')
        return output


# still a work in progress
def printablize(lord):
    if lord is None:
        return '(None)'
    if isinstance(lord, dict):
        lord = [lord]
    elif not isinstance(lord, list):
        if isinstance(lord, int):
            return str(lord)
        return lord
    for ent in lord:
        for key, val in ent.items():
            ent[key] = str(val)
    return lord


def defang(thing):
    return str(thing).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def plural(thing):
    val = thing if isinstance(thing, int) else len(thing)
    return 's' if val != 1 else ''


def make_alnum(thing):
    return ''.join([x for x in list(thing) if x in alnum])


def generate_token(number_digits=10):
    return ''.join([alnum[random.randrange(len(alnum))] for x in range(0, number_digits)])


def clean_id(str_id, limit=255):
    id_re = re.compile(r'[-\w.]+')  # 0-9 A-Z a-z underscore dash dot
    id_m = id_re.match(str(str_id)[:limit])
    return id_m.group(0) if id_m else ''


def bit_list(val, digits=2):
    olst = []
    bit = 1
    while val:
        if val & 1:
            olst.append(f"{bit:0{digits}x}")
        val >>= 1
        bit *= 2
    return olst


def expand_number_list(lst):
    olst = []
    for n in lst:
        if '-' in n:
            s, e = n.split('-', 1)
            if s.isdigit() and e.isdigit():
                for n in range(int(s), int(e) + 1):
                    olst.append(f'{n:<0{len(s)}}')
                continue
        olst.append(n)
    return olst


def collapse_number_list(lst):
    intlist = []
    strlist = []
    maxlen = 0
    for ent in lst:
        try:
            val = int(ent)
        except Exception:
            pass
        else:
            maxlen = max(maxlen, len(str(ent)))
            intlist.append(val)
            continue

        try:
            ents = ent.split('-', 1)
            val1 = int(ents[0])
            val2 = int(ents[1])
        except Exception:
            pass
        else:
            maxlen = max(maxlen, len(str(ent[0])))
            maxlen = max(maxlen, len(str(ent[1])))
            intlist.extend(range(val1, val2 + 1))
            continue

        strlist.append(ent)

    intlist.sort()
    start = None
    prev = None
    for val in intlist:
        if start is None:
            start = prev = val
        elif val == prev + 1:
            prev = val
        else:
            strlist.append(f"{start:0{maxlen}}" if start == prev else f"{start:0{maxlen}}-{prev:0{maxlen}}")
            start = prev = val
    if start is not None:
        strlist.append(f"{start:0{maxlen}}" if start == prev else f"{start:0{maxlen}}-{prev:0{maxlen}}")

    return strlist


def reflect(in_iter, columns, pad=None):
    '''Reflects an interator carved up into chunks, padding with None.

    >>> reflect([0,1,2,3], 3)
    [0, 2, 1, 3, None, None]
    '''
    nents = len(in_iter)
    if nents < columns:
        return in_iter
    colsize = (len(in_iter) - 1) // columns + 1
    return itertools.chain(*itertools.zip_longest(*[in_iter[x:x + colsize] for x in range(
        0, colsize * columns,  # len(in_iter),
        colsize)], fillvalue=pad))


# sobj is a list of word-like things, targ is a string
def search_match(sobj, targ):
    if not targ:
        return False
    if not sobj or not isinstance(targ, str):
        return True
    targ = targ.lower()
    for s in sobj:
        if s.lower() not in targ:
            return False
    return True


def cmd_proc(pif, script, cmds):
    msg.header_done(False)
    if pif.filelist:
        lup = {x[0]: x[1] for x in cmds}
        if pif.filelist[0] in lup:
            return lup[pif.filelist[0]](pif, *pif.filelist[1:])
    msg.write("{} [{}] ...".format(script, '|'.join([x[0] for x in cmds])))
    for cmd, func, hlp in cmds:
        msg.write(f"  {cmd} for {hlp}")


def url_quote(value, safe=None, plus=False):
    safe = safe if safe is not None else '' if plus else '/'
    return urllib.parse.quote_plus(value, safe) if plus else urllib.parse.quote(value, safe)


def count_exist(items):
    return len([1 for x in items if x])


def lowest_unused_number(nums):
    if nums:
        for x in range(1, max(nums) + 2):
            if x not in nums:
                return x
    return 1


def okno(cond):
    return 'ok' if cond else 'no'


def correct_year(year):
    if isinstance(year, str):
        year = int(''.join([x for x in year[:4] if x.isdigit()]))
    return year


class Symbol(object):

    def bullet(self, link_type):
        match link_type:
            case 'b':
                return self.mini(icon='fa-exclamation-triangle', color='red')
            case 'f':
                return self.folder()
            case 'l':
                return self.ball
            case 'n':
                return '&nbsp;'
            case 's':
                return self.star()
            case 'x':
                return self.trash
        return ''

    ball = '<span class="blue">&#x25cf;</span>'
    trash = '&#x1f5d1;'

    @property
    def comment_icon(self):
        return {
            'd': self.star('blue'),
            'm': self.star('green'),
            'i': self.star('black'),
            'v': self.star('red'),
            'r': self.star('yellow'),
            'c': self.camera(),
            'n': self.nope(),
        }

    @staticmethod
    def mini(color=None, icon="circle-question", family="solid", also='', alsoc=''):
        return (f'<i {(also + " ") if also else ""}class="{(alsoc + " ") if alsoc else ""}'
                f'fa-{family} fa-{icon}{(" " + color) if color else ""}"></i>')

    @classmethod
    def angle(cls, double=False, up=False):
        return cls.mini(icon=f'angle-{"double-" if double else ""}{"up" if up else "down"}')

    @classmethod
    def star(cls, color=None, half=False, hollow=False, also='', alsoc=''):
        return cls.mini(color, "star-half-stroke" if half else "star", "regular" if hollow else "solid",
                        also=also, alsoc=alsoc)

    @classmethod
    def check(cls, color=None):
        return cls.mini(color, "check")

    @classmethod
    def square(cls, color=None, hollow=False, checked=False):
        return cls.mini(color, "square-check" if checked else "square", "regular" if hollow else "solid")

    @classmethod
    def circle(cls, color=None, hollow=False):
        return cls.mini(color, "circle", "regular" if hollow else "solid")

    @classmethod
    def x(cls, color=None):
        return cls.mini(color, "times")

    @classmethod
    def q(cls, also, alsoc):
        return cls.mini(icon="circle-question", family="regular", also=also, alsoc=alsoc)

    @classmethod
    def folder(cls, color=None):
        return cls.mini(color, "folder")

    @classmethod
    def edit(cls, color=None):
        return cls.mini(color, "edit")

    @classmethod
    def yesno(cls, cond):
        return cls.check('green') if cond else cls.x('red')

    @classmethod
    def link(cls, color=None):
        return cls.mini(color, "link")

    @classmethod
    def upload(cls, color=None):
        return cls.mini(color, "upload")

    @classmethod
    def paintbrush(cls, color=None):
        return cls.mini(color, "paintbrush")

    @classmethod
    def square_plus(cls, color=None):
        return cls.mini(color, "square-plus", family="regular")

    @classmethod
    def paypal(cls, color='blue'):
        return cls.mini(color, 'paypal', family='brands', alsoc='dlm')

    @classmethod
    def reciprocal(cls):
        return cls.mini(icon='refresh', alsoc='dlm')

    @classmethod
    def nope(cls):
        return cls.mini(color='red', icon='ban', family='solid')

    @classmethod
    def caret_right(cls, color='green'):
        return cls.mini(color, 'caret-right', family='solid')

    @classmethod
    def camera(cls):
        return cls.mini('black', 'camera-retro', family='solid')

    @classmethod
    def image_star(cls, image_path, pic_id='', halfstar=False, target_x=400, target_y=0):

        def star_color(ps, ts):
            return 'red' if ps < ts // 2 else 'green' if ps < ts else 'blue' if ps > ts else 'black'

        if pic_id is None:
            return cls.star('white', half=halfstar)
        elif os.path.exists(image_path):
            try:
                img = Image.open(image_path)
            except Exception:
                return cls.star('orange', half=halfstar)
            return cls.star(star_color(img.size[0] if target_x else img.size[1], target_x or target_y), half=halfstar)
        elif pic_id:
            return cls.star('yellow', half=halfstar)
        return cls.star('black', hollow=True, half=halfstar)

    @classmethod
    def list_length(cls, clist, clen):
        return (cls.star('gray', hollow=True) if not len(clist) or clen is None else
                cls.star('green') if clen == len(clist) else
                cls.star('red') if not clen else
                cls.star('orange'))

    # not complete
    model_small_icons = {  # not in use
        "a": "fa-plane",
        "o": "fa-ship",
        "b": "fa-bus",
        "2": "i_coupe",
        "e": "i_equip",
        "1": "fa-motorcycle",
        "r": "fa-train",
        "4": "fa-car",
        "u": "i_suv",
        "z": "i_trail",
        "t": "fa-truck",
        "v": "i_van",
        "5": "i_wagon",

        "9": "fa-ambulance",
        "c": "i_comm",
        "i": "i_const",
        "d": "i_conv",
        "j": "i_fant",
        "g": "i_farm",
        "f": "i_fire",
        "m": "i_mil",
        "p": "i_pickup",
        "l": "i_police",
        "8": "i_racer",
        "h": "i_rec",
        "x": "fa-taxi",
    }


msg = Messenger()
fil = FileOperations()
fmt = Formatter()
sub = Subprocess()
sym = Symbol()
