#!/usr/local/bin/python

from functools import reduce
import glob
from io import open
import os
from PIL import Image, ImageDraw
import stat
import sys

import config
import imicon
import mbdata
import tumblr
import useful

os.environ['PATH'] += ':/usr/local/bin'

s = '_abcdefghijklmnopqrstuvwxyz-'
t = '0123456789012345678901234567'

movetos = [
    'PROD_MWORLD', 'PROD_EL_SEG', 'PROD_MT_LAUREL', 'PROD_TYCO', 'PROD_UNIV', 'PROD_LSF', 'PROD_LRW',
    'LESNEY', 'ACC', 'ADS', 'BLISTER', 'BOOK', 'BOX', 'REF', 'CAT', 'PROD_CODE_2', 'COLL_43', 'CONVOY',
    'GAME', 'ICON', 'KING', 'MAKE', 'PROD_ODDS', 'PROD_PROMOS', 'PACKAGE', 'PICS', 'SET_PLAYSET', 'SET_PACK',
    'PROD_PLAYSET', 'PROD_PACK', 'PROD_COLL_64', 'PROD_SERIES', 'SKY',
]

# not included: man/ mbusa/ mbxf/ old/ pics/ prod/ set/ submitted/ tilley/ tomica/ trash/
img_sel_cat = [
    ('unsorted', 'unsorted'),
    ('acc', 'Accessories'),
    ('ads', 'Advertising'),
    ('bigmx', 'BigMX'),
    ('blister', 'Blister'),
    ('box', 'Box'),
    ('cat', 'Catalogs'),
    ('cc', 'Carrying Case'),
    ('coll', 'Collectibles'),
    ('commando', 'Commando'),
    ('copies', 'Copies'),
    ('convoy', 'Convoys'),
    ('custom', 'Customs'),
    ('disp', 'Displays'),
    ('docs', 'Documents'),
    ('early', 'Early'),
    ('game', 'Games'),
    ('gfx', 'Grafix'),
    ('gs', 'Giftsets'),
    ('gw', 'Giftware'),
    ('ks', 'Kings'),
    ('mattel', 'Mattel'),
    ('moko', 'Moko'),
    ('mult', 'Multiples'),
    ('mw', 'Motorways'),
    ('other', 'Other'),
    ('orig', 'Originals'),
    ('packs', 'Packs'),
    ('prem', 'Premieres'),
    ('proto', 'Prototypes'),
    ('ps', 'Play Sets'),
    ('rb', 'Roadblasters'),
    ('robotech', 'RoboTech'),
    ('rt', 'Real Talkin'),
    ('ry', 'Roadway'),
    ('sb', 'Sky Busters'),
    ('supergt', 'SuperGT'),
    ('tp', 'TwinPacks'),
    ('tyco', 'Tyco'),
    ('wd', 'Walt Disney'),
    ('wr', 'White Rose'),
    ('zing', 'Zings'),
]


def get_size(fn):
    try:
        p = useful.sub.pipe_chain(
            useful.sub.open_input_file(fn), import_file(fn) + [["/usr/local/bin/pamfile"]], verbose=False)
    except IOError:
        raise useful.SimpleError(f'Could not read {fn}', status=404)
    # useful.msg.write('get_size', p)
    f = p.split()
    try:
        x = int(f[3])
        y = int(f[5])
    except Exception:
        x = y = 0
    return (x, y)


def img_info(f):
    img = Image.open(f)
    return (img_is_anim(img), img.size[0], img.size[1])


def pipe_convert(src, dst, verbose=False):
    if src == dst:
        return useful.sub.open_input_file(src).read()
    ctypes = import_file(src) + export_file(dst)
    return useful.sub.pipe_chain(
        useful.sub.open_input_file(src), ctypes, stderr=useful.sub.open_write_dev_null(), verbose=verbose)


def import_file(fn):
    fex = fn[fn.rfind('.') + 1:]
    if '?' in fex:
        fex = fex[:fex.find('?')]
    return mbdata.ImgType.get_inputter(fex, mbdata.ImgType['jpg'].inputter)


def export_file(nfn, ofn=''):
    nfn = nfn[nfn.rfind('/') + 1:]
    fex = nfn[nfn.rfind('.') + 1:] if '.' in nfn else ofn[ofn.rfind('.') + 1:]
    return mbdata.ImgType.get_outputter(fex, mbdata.ImgType['jpg'].outputter)


def get_palette(img):
    lut = img.resize((256, 1))
    lut.putdata(range(256))
    return lut.convert("RGB").getdata()


def corner_color(img, pixel):
    ox, oy = img.size
    if pixel == 'ul':
        pval = img.getpixel((0, 0))
    elif pixel == 'ml':
        pval = img.getpixel((0, oy // 2))
    elif pixel == 'll':
        pval = img.getpixel((0, oy - 1))
    elif pixel == 'um':
        pval = img.getpixel((ox // 2, 0))
    elif pixel == 'mm':
        pval = img.getpixel((ox // 2, oy // 2))
    elif pixel == 'lm':
        pval = img.getpixel((ox // 2, oy - 1))
    elif pixel == 'ur':
        pval = img.getpixel((ox - 1, 0))
    elif pixel == 'mr':
        pval = img.getpixel((ox - 1, ox // 2))
    elif pixel == 'lr':
        pval = img.getpixel((ox - 1, oy - 1))
    else:
        return None
    if img.mode == 'P':
        palette = get_palette(img)
        pval = palette[pval]
    return pval


def img_is_anim(img):
    try:
        img.seek(1)
        return True
    except EOFError:
        return False


def is_anim(f):
    try:
        img = Image.open(f)
    except Exception:
        return False
    return img_is_anim(img)


def mangler(ofn, ops, nfn):
    intermediate = useful.sub.pipe_chain(useful.sub.open_input_file(ofn), import_file(ofn) + ops,
                                         stderr=useful.sub.open_write_dev_null(), verbose=True)
    open('/tmp/imgfile', 'wb').write(intermediate)
    if nfn.endswith('.gif'):
        pass
        # pnmcolormap 256 myimage.pnm >/tmp/colormap.pnm
        # pnmremap -mapfile=/tmp/colormap.pnm myimage.pnm >myimage256.pnm
        open('/tmp/colormap.pnm', 'wb').write(
            useful.sub.pipe_chain(open('/tmp/imgfile', 'rb'), [['/usr/local/bin/pnmcolormap', '256']],
                                  stderr=useful.sub.open_write_dev_null(), verbose=True))
        intermediate = useful.sub.pipe_chain(
            open('/tmp/imgfile', 'rb'), [['/usr/local/bin/pnmremap', '-mapfile=/tmp/colormap.pnm']],
            stderr=useful.sub.open_write_dev_null(), verbose=True)
        open('/tmp/imgfile', 'wb').write(intermediate)
        os.remove('/tmp/colormap.pnm')
    final = useful.sub.pipe_chain(open('/tmp/imgfile', 'rb'), export_file(nfn, ofn),
                                  stderr=useful.sub.open_write_dev_null(), verbose=True)
    os.remove('/tmp/imgfile')
    return final


# transforms

rot_flip_keys = ['rr', 'rh', 'rl', 'fh', 'fv']
rot_flip_transforms = [
    ['/usr/local/bin/pamflip', '-r270'],
    ['/usr/local/bin/pamflip', '-r180'],
    ['/usr/local/bin/pamflip', '-r90'],
    ['/usr/local/bin/pamflip', '-lr'],
    ['/usr/local/bin/pamflip', '-tb'],
]
# rot_flip_axes = [True, False, True, False, False]
rot_flip_axes = [False, False, False, False, False]


def rot_flip(rf):
    return [rot_flip_transforms[x] for x in range(len(rf)) if rf[x]]


def fix_axes(rf, xts, yts):
    if reduce(lambda x, y: x != y, [True for x in range(len(rf)) if rf[x] and rot_flip_axes[x]], False):
        return yts, xts
    return xts, yts


def resize(x=None, y=None):
    if not x and not y:
        return []
    if not y:
        return [["/usr/local/bin/pamscale", "-xsize", str(x)]]
    if not x:
        return [["/usr/local/bin/pamscale", "-ysize", str(y)]]
    return [["pamscale", "-xsize", str(x), "-ysize", str(y)]]


def cut(x1, y1, x2, y2):
    return [["/usr/local/bin/pamcut", "-top", str(y1), "-height", str(y2 - y1), "-left", str(x1),
             "-width", str(x2 - x1)]]


# Reshaping assemblers

def set_shape_sizes(x1, x2, y1, y2, xts, yts, xos, yos):
    # xos, yos = get_size(tdir + '/' + fil)
    xcs = x2 - x1
    ycs = y2 - y1
    ratio = float(xts) / float(yts)
    useful.msg.write("set_shape_sizes", x1, y1, "/", x2, y2, ';', xts, yts, ';', xcs, ycs, ';', xos, yos, ';', ratio)
    if xcs < xts:
        if xos < xts:  # this one doesn't work right
            useful.msg.write("fix x to orig /", nonl=True)
            x1 = 0
            x2 = xos - 1
        else:
            useful.msg.write("fix x to target /", nonl=True)
            x1 = max(0, x1 - (xts - xcs) // 2)
            x2 = x1 + xts
    if ycs < yts:
        if yos < yts:
            useful.msg.write("fix y to orig /", nonl=True)
            y1 = 0
            y2 = yos - 1
        else:
            useful.msg.write("fix y to target /", nonl=True)
            y1 = max(0, y1 - (yts - ycs) // 2)
            y2 = y1 + yts
    useful.msg.write("(", x1, y1, "/", x2, y2, ")", nonl=True)
    xcs = x2 - x1
    ycs = y2 - y1
    # might revisit this, for images that are off center this might not be right
    if xts <= xos and yts <= yos and xcs <= xts and ycs <= yts:
        useful.msg.write("shape expanding x and y")
        x1 = x1 - (xts - xcs) // 2
        x2 = x1 + xts
        y1 = y1 - (yts - ycs) // 2
        y2 = y1 + yts
        useful.msg.write("(", x1, y1, ") (", x2, y2, ")", nonl=True)
        x1, x2, y1, y2 = normalize(x1, x2, y1, y2, xos, yos)
    elif xcs < int(float(ycs) * ratio):
        # too tall - expand x
        useful.msg.write("shape expanding x", nonl=True)
        nxs = int(float(ycs) * ratio)
        nx1 = x1 - (nxs - xcs) // 2
        nx2 = nx1 + nxs
        if nxs > xos:
            useful.msg.write("off both edges")
            nx1 = 0
            nx2 = xos
        elif nx1 < 0:
            useful.msg.write("off the left")
            nx2 = nx2 - nx1
            nx1 = 0
        elif nx2 > xos:
            useful.msg.write("off the right")
            nx1 = nx1 - (nx2 - xos)
            nx2 = xos
        else:
            pass
            useful.msg.write("on")
        x1 = nx1
        x2 = nx2
    elif xcs > int(float(ycs) * ratio):
        # too wide - expand y
        useful.msg.write("shape expanding y", nonl=True)
        nys = int(float(xcs) // ratio)
        ny1 = y1 - (nys - ycs) // 2
        ny2 = ny1 + nys
        if nys > yos:
            useful.msg.write("off both edges")
            ny1 = 0
            ny2 = yos
        elif ny1 < 0:
            useful.msg.write("off the top")
            ny2 = nys
            ny1 = 0
        elif ny2 > yos:
            useful.msg.write("off the bottom")
            # ny1 = ny1 - (ny2 - yos)
            ny1 = yos - nys
            ny2 = yos
        else:
            pass
            useful.msg.write("on")
        y1 = ny1
        y2 = ny2
    else:
        useful.msg.write("shape as is")
        # hit the jackpot, Mel!
        pass
    useful.msg.write('set_shape_sizes returned', x1, y1, '/', x2, y2, '->', x2 - x1, y2 - y1)
    return x1, x2, y1, y2


def normalize(x1, x2, y1, y2, xm, ym):
    useful.msg.write('normalize', x1, y1, "/", x2, y2, "orig", xm, ym, nonl=True)
    if x1 < 0:
        x2 = x2 - x1
        x1 = 0
        useful.msg.write("x1", nonl=True)
    if y1 < 0:
        y2 = y2 - y1
        y1 = 0
        useful.msg.write("y1", nonl=True)
    if x2 >= xm:
        x1 = x1 - (x2 - xm)
        x2 = xm
        useful.msg.write("x2", nonl=True)
    if y2 >= ym:
        y1 = y1 - (y2 - ym)
        y2 = ym
        useful.msg.write("y2", nonl=True)
    useful.msg.write('returns', x1, y1, "/", x2, y2)
    return x1, x2, y1, y2


def shaper(pth, nname, bound, target_size, original_size, rf):
    xts, yts = target_size
    x1, y1, x2, y2 = bound
    xcs = x2 - x1
    ycs = y2 - y1
    xos, yos = original_size

    useful.msg.write('Shape :', pth, ': bounds', x1, y1, x2, y2, 'bound size', xcs, ycs, 'target size', xts, yts)
    if xts and yts:
        x1, x2, y1, y2 = set_shape_sizes(x1, x2, y1, y2, xts, yts, xos, yos)
        xcs = x2 - x1
        ycs = y2 - y1

        if xcs > xts:
            useful.msg.write("shrinking", nonl=True)
            xts, yts = fix_axes(rf, xts, yts)
            ofi = useful.sub.pipe_chain(
                useful.sub.open_input_file(pth),
                import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + resize(x=xts) + export_file(nname, pth),
                stderr=useful.sub.open_write_dev_null(), verbose=True)
        elif xcs < xts:
            # dx = xts - xcs
            # dy = yts - ycs
            x1, x2, y1, y2 = normalize(x1, x2, y1, y2, xts, yts)
            useful.msg.write("expanding", x1, x2, y1, y2, nonl=True)
            xts, yts = fix_axes(rf, xts, yts)
            ofi = useful.sub.pipe_chain(
                useful.sub.open_input_file(pth),
                import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + export_file(nname, pth),
                stderr=useful.sub.open_write_dev_null(), verbose=True)
        elif xos == xts and yos == yts and xos == xcs and yos == ycs:
            useful.msg.write("copying", nonl=True)
            ofi = useful.sub.open_input_file(pth).read()
        else:
            useful.msg.write("cutting", nonl=True)
            xts, yts = fix_axes(rf, xts, yts)
            ofi = useful.sub.pipe_chain(
                useful.sub.open_input_file(pth),
                import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + export_file(nname, pth),
                stderr=useful.sub.open_write_dev_null(), verbose=True)

    else:

        if xts < x2 - x1:
            useful.msg.write("trim shrinking x", nonl=True)
            xts, yts = fix_axes(rf, xts, yts)
            ofi = useful.sub.pipe_chain(
                useful.sub.open_input_file(pth),
                import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + resize(x=xts) + export_file(nname, pth),
                stderr=useful.sub.open_write_dev_null(), verbose=True)
        elif yts < y2 - y1:
            useful.msg.write("trim shrinking y", nonl=True)
            xts, yts = fix_axes(rf, xts, yts)
            ofi = useful.sub.pipe_chain(
                useful.sub.open_input_file(pth),
                import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + resize(y=yts) + export_file(nname, pth),
                stderr=useful.sub.open_write_dev_null(), verbose=True)
        else:
            useful.msg.write("trim cutting", nonl=True)
            xts, yts = fix_axes(rf, xts, yts)
            ofi = useful.sub.pipe_chain(
                useful.sub.open_input_file(pth),
                import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + export_file(nname, pth),
                stderr=useful.sub.open_write_dev_null(), verbose=True)

    useful.msg.write('')
    return ofi


def shrinker(pth, nname, bound, maxsize, rf):
    useful.msg.write('shrinker', pth, nname, bound, maxsize)
    x1, y1, x2, y2 = bound
    xcs = x2 - x1
    ycs = y2 - y1
    xts, yts = maxsize
    if not xts:
        xts = xcs
    if not yts:
        yts = ycs
    useful.msg.write(x1, y1, x2, y2, ':', xcs, ycs, ':', xts, yts)
    useful.msg.write(pth)
    if xcs == xts and ycs == yts:
        useful.msg.write("cutting")
        xts, yts = fix_axes(rf, xts, yts)
        ofi = useful.sub.pipe_chain(
            useful.sub.open_input_file(pth),
            import_file(pth) + cut(x1, y1, x1 + xcs, y1 + ycs) + rot_flip(rf) + export_file(nname, pth),
            stderr=useful.sub.open_write_dev_null(), verbose=True)
    elif xts // xcs < yts // ycs:
        useful.msg.write("shrinking x")
        xts, yts = fix_axes(rf, xts, yts)
        ofi = mangler(pth, cut(x1, y1, x1 + xcs, y1 + ycs) + rot_flip(rf) + resize(x=xts), nname)
    else:
        useful.msg.write("shrinking y")
        xts, yts = fix_axes(rf, xts, yts)
        ofi = mangler(pth, cut(x1, y1, x1 + xcs, y1 + ycs) + rot_flip(rf) + resize(y=yts), nname)
    return ofi


def cropper(pth, nname, bound, rf):
    x1, y1, x2, y2 = bound
    useful.msg.write('crop', x1, y1, x2, y2, ':', x2 - x1, y2 - y1, ':', rf)
    useful.msg.write(pth, '=>', nname)
    ofi = useful.sub.pipe_chain(
        useful.sub.open_input_file(pth),
        import_file(pth) + cut(x1, y1, x2, y2) + rot_flip(rf) + export_file(nname, pth),
        stderr=useful.sub.open_write_dev_null(), verbose=True)
    return ofi


def resizer(pth, nname, x=None, y=None):
    if not x and not y:
        return None  # why did you wake me?
    useful.msg.write('resize', x, y)
    useful.msg.write(pth, '=>', nname)
    ofi = useful.sub.pipe_chain(
        useful.sub.open_input_file(pth), import_file(pth) + resize(x, y) + export_file(nname, pth),
        stderr=useful.sub.open_write_dev_null(), verbose=True)
    return ofi


# PIL based
def wiper(pth, bound, original_size, wipev, wipeh):
    useful.msg.write('wiper', pth, bound, original_size, wipev, wipeh)
    img = Image.open(pth)
    img = img.convert('RGB')
    xos, yos = original_size
    xl, yt, xr, yb = bound
    if xl > xr:
        x = xl
        xl = xr
        xr = x
    if yt > yb:
        y = yt
        yt = yb
        yb = y
    xr -= 1
    yb -= 1
    x1, y1, x2, y2 = xl, yt, xr, yb

    def wiper_copy(img, xf1, yf1, xf2, yf2, xt1, yt1, xt2, yt2):
        cp = img.crop((xf1, yf1, xf2 + 1, yf2 + 1))
        img.paste(cp, (xt1, yt1, xt2 + 1, yt2 + 1))

    while 1:
        if x1 > x2 or y1 > y2:
            break
        if wipev:
            if y1 != 0:
                wiper_copy(img, x1, yt, x2, yt, x1, y1, x2, y1)
                y1 += 1
            if x1 > x2 or y1 > y2:
                break
            if y2 != yos - 1:
                wiper_copy(img, x1, yb, x2, yb, x1, y2, x2, y2)
                y2 -= 1
        elif wipeh:
            if x1 != 0:
                wiper_copy(img, xl, y1, xl, y2, x1, y1, x1, y2)
                x1 += 1
            if x1 > x2 or y1 > y2:
                break
            if x2 != xos - 1:
                wiper_copy(img, xr, y1, xr, y2, x2, y1, x2, y2)
                x2 -= 1
        else:
            if y1 != 0:
                wiper_copy(img, x1, yt, x2, yt, x1, y1, x2, y1)
                y1 += 1
            if x1 != 0:
                wiper_copy(img, xl, y1, xl, y2, x1, y1, x1, y2)
                x1 += 1
            if x1 > x2 or y1 > y2:
                break
            if y2 != yos - 1:
                wiper_copy(img, x1, yb, x2, yb, x1, y2, x2, y2)
                y2 -= 1
            if x2 != xos - 1:
                wiper_copy(img, xr, y1, xr, y2, x2, y1, x2, y2)
                x2 -= 1
    return img


# PIL based
def padder(pth, target_size):
    useful.msg.write('padder', pth, target_size)
    img = Image.open(pth)
    img = img.convert('RGB')

    xos, yos = img.size
    xts = target_size[0] if target_size[0] else xos
    yts = target_size[1] if target_size[1] else yos
    if img.size == (xts, yts):
        return img
    if xos > xts or yos > yts:
        useful.msg.write("original larger than new", nonl=True)
        return img
    img = img.convert('RGB')

    nc = (0, 0, 0)
    # bc = None

    sx = (xts - xos) // 2
    sy = (yts - yos) // 2
    ex = sx + xos - 1
    ey = sy + yos - 1

    # |0   |s       e|    |n
    # |    |<-- o -->|    |
    # |<------- n ------->|

    nimg = Image.new(img.mode, (xts, yts), nc)
    for x in range(0, xos):
        for y in range(0, yos):
            nimg.putpixel((sx + x, sy + y), img.getpixel((x, y)))
    for x in range(0, sx):
        for y in range(0, yts):
            nimg.putpixel((x, y), nimg.getpixel((sx, y)))
    for x in range(ex + 1, xts):
        for y in range(0, yts):
            nimg.putpixel((x, y), nimg.getpixel((ex, y)))
    for y in range(0, sy):
        for x in range(0, xts):
            nimg.putpixel((x, y), nimg.getpixel((x, sy)))
    for y in range(ey + 1, yts):
        for x in range(0, xts):
            nimg.putpixel((x, y), nimg.getpixel((x, ey)))

    return nimg


# understands 0-9 A-Z & ' + - .  /

def create_icon(pif, mod_id, name=None, title='mb2', isizex=100, isizey=100):
    if not name:
        model = pif.dbh.fetch_casting(mod_id)
        model = pif.dbh.make_man_item(model)
        name = model.iconname
    logo = f'{config.ImgDir.ART.rel}/mb2.gif'
    useful.msg.write(' ', mod_id, '|'.join(name))

    in_path = os.path.join(f'{config.ImgDir.MAN.rel}', f's_{mod_id.lower()}.jpg')
    icon_file = os.path.join(f'{config.ImgDir.MAN_ICON.rel}', f'i_{mod_id}.gif')
    if image := iconner(in_path, name, logo=logo, isizex=100, isizey=100):
        useful.msg.write('writing icon', icon_file)
        open(icon_file, 'wb').write(image)


def iconner(in_path, name, logo=None, isizex=100, isizey=100):
    if not os.path.exists(in_path):
        useful.msg.write('no original file', in_path, nonl=True)
        return

    thumb = Image.open(in_path)
    if thumb.size[1] != 120:
        useful.msg.write('bad original size', thumb.size, nonl=True)
        return
    thumb = thumb.resize((isizex, isizex * thumb.size[1] // thumb.size[0]), Image.NEAREST)
    banner = Image.open(logo)

    text = imicon.Icon(isizex, isizey)
    # top = banner.size[1] + thumb.size[1]
    texttop = isizey - 6 - (6 * len(name)) // 2
    for n in name:
        if len(n) > isizex // 6:
            text.charset("3x5.font")
            left = 50 - len(n) * 2
        else:
            text.charset("5x5.font")
            left = 50 - len(n) * 3
        text.string(left, texttop, n.upper())
        texttop = texttop + 6
    iconimage = text.getimage()

    iconimage.paste(banner, ((isizex - banner.size[0]) // 2, 0))
    iconimage.paste(thumb, ((isizex - thumb.size[0]) // 2, banner.size[1]))

    # write out as png and job off the final conversion to netpbm.
    # doing this because I don't like how PIL disses GIFs.
    tmp_pth = '/tmp/iconner.png'
    iconimage.save(tmp_pth)
    ofi = pipe_convert(tmp_pth, '.gif')
    os.unlink(tmp_pth)
    return ofi


def stitcher(ofn, fa, is_horiz, minx, miny, limit_x, limit_y, verbose=False):
    if is_horiz:
        useful.msg.write('horizontal', nonl=True)

        if limit_y:
            miny = min(miny, limit_y)
        resize_x = 0
        resize_y = miny
        cat = ['pnmcat', '-lr']

    else:
        useful.msg.write('vertical', nonl=True)

        if limit_x:
            minx = min(minx, limit_x)
        resize_x = minx
        resize_y = 0
        cat = ['pnmcat', '-tb']

    for f in fa:
        pipes = import_file(f[0]) + cut(f[3], f[4], f[5], f[6]) + resize(x=resize_x, y=resize_y)
        outf = useful.sub.pipe_chain(
            useful.sub.open_input_file(f[0]), pipes, verbose=verbose, stderr=useful.sub.open_write_dev_null())
        if verbose:
            useful.msg.write(f'> {f[0]}.pnm')
        open(f'{f[0]}.pnm', 'wb').write(outf)
        cat.append(f'{f[0]}.pnm')
    outf = useful.sub.pipe_chain(
        useful.sub.open_input_file('/dev/null'), [cat] + export_file(ofn), verbose=verbose,
        stderr=useful.sub.open_write_dev_null())

    if verbose:
        useful.msg.write('>', ofn)
    open(ofn, 'wb').write(outf)

    if not verbose:
        for f in fa:
            os.unlink(f'{f[0]}.pnm')


class Drawer(object):

    def __init__(self, fn, ofn=None):
        self.cmdfile = fn
        self.sx = 100
        self.sy = 100
        self.cx = 0
        self.cy = 0
        self.col = (0, 0, 0)
        self.drw = None
        self.img = None

        self.process()
        self.save(ofn)

    def at(self, args):
        self.cx, self.cy = [int(x) for x in args[0].split(',')]

    def line(self, args):
        if args[0]:
            self.cx, self.cy = [int(x) for x in args[0].split(',')]
        for arg in args[1:]:
            nx, ny = [int(x) for x in arg.split(',')]
            self.drw.line(((self.cx, self.cy), (nx, ny)), fill=self.col)
            self.cx, self.cy = nx, ny

    def fill(self, args):
        if args[0]:
            self.cx, self.cy = [int(x) for x in args[0].split(',')]
        nx, ny = [int(x) for x in args[1].split(',')]
        self.drw.rectangle(((self.cx, self.cy), (nx, ny)), fill=self.col, outline=self.col)
        self.cx, self.cy = nx, ny

    def box(self, args):
        if args[0]:
            self.cx, self.cy = [int(x) for x in args[0].split(',')]
        nx, ny = [int(x) for x in args[1].split(',')]
        self.drw.rectangle(((self.cx, self.cy), (nx, ny)), outline=self.col)
        self.cx, self.cy = nx, ny

    def point(self, args):
        self.cx, self.cy = [int(x) for x in args[0].split(',')]
        self.drw.point((self.cx, self.cy), fill=self.col)

    def arc(self, args):
        nx, ny = [int(x) for x in args[0].split(',')]
        self.drw.arc((self.cx, self.cy, nx, ny), int(args[1]), int(args[2]), fill=self.col)

    def chord(self, args):
        nx, ny = [int(x) for x in args[0].split(',')]
        self.drw.chord((self.cx, self.cy, nx, ny), int(args[1]), int(args[2]), fill=self.col)

    def pie(self, args):
        nx, ny = [int(x) for x in args[0].split(',')]
        self.drw.pieslice((self.cx, self.cy, nx, ny), int(args[1]), int(args[2]), fill=self.col)

    def write(self, args):
        self.drw.text((self.cx, self.cy), args[0], fill=self.col)

    def color(self, args):
        self.col = tuple([int(x) for x in args[0].split(',')])

    def polygon(self, args):
        lst = []
        if not args[0]:
            lst = [(self.cx, self.cy)]
            args = args[1:]
        lst.extend([(int(x) for x in y.split(',')) for y in args])
        self.drw.polygon(lst, outline=self.col)

    def polyfil(self, args):
        lst = []
        if not args[0]:
            lst = [(self.cx, self.cy)]
            args = args[1:]
        lst.extend([(int(x) for x in y.split(',')) for y in args])
        self.drw.polygon(lst, outline=self.col, fill=self.col)

    def process(self):
        for cmd in open(self.cmdfile).readlines():
            cmd, args = cmd.strip().split('\t', 1)
            arg = args.split(';')
            if cmd == 'canvas':
                sz = arg[0].split(',')
                self.sx = int(sz[0])
                self.sy = int(sz[1])
                self.col = (int(x) for x in arg[1].split(','))
                self.img = Image.new("RGB", (self.sx, self.sy), self.col)
                self.drw = ImageDraw.Draw(self.img)
            elif cmd in self.__class__.__dict__:
                # useful.msg.write('+', cmd, arg, file=sys.stderr)
                self.__class__.__dict__[cmd](self, arg)
            else:
                pass  # useful.msg.write('?', cmd, args, file=sys.stderr)

    def save(self, ofn):
        if ofn:
            self.img.save(ofn)
        else:
            self.img.save(sys.stdout, 'PPM')


class ActionForm(object):
    def __init__(self, pif):
        self.tdir = ''
        self.fn = ''
        self.nname = ''
        self.man = ''
        self.cat = ''
        self.ov = False
        self.cpmv = 'c'
        self.mv = self.cpmv == 'm'
        self.archive = False
        self.spam = False
        self.delete = False
        self.trash = False
        self.selcat = False
        self.dest = ''
        self.rename = False
        self.lib = False
        self.mvbin = False
        self.select = False
        self.var = ''
        self.suff = ''
        self.pref = ''
        self.ptype = ''
        self.inc = ''
        self.cycle = False
        self.tumblr = True
        self.title = ''
        self.link = ''

    def read(self, form):
        self.tdir = form.get_str('d')
        self.fn = form.get_str('fi')
        self.nname = form.get_str('newname')
        self.man = form.get_str('man')
        self.cat = form.get_str('cat')
        self.ov = form.get_bool('ov', False)
        self.cpmv = form.get_str('cpmv', 'c')
        self.mv = self.cpmv == 'm'
        self.archive = form.get_exists('archive')
        self.spam = form.get_exists('spam')
        self.fixed = form.get_exists('fixed')
        self.delete = form.get_exists('delete')
        self.trash = form.get_exists('trash')
        self.selcat = form.get_exists('selcat')
        self.dest = form.get_str('moveto')
        if not self.dest:
            if self.tdir.startswith('lib') or self.tdir.startswith('./lib'):
                self.dest = mbdata.pic_dir(self.tdir)
        self.rename = form.get_exists('rename')
        self.lib = form.get_bool('lib')
        self.mvbin = form.get_bool('mvbin')
        self.select = form.get_exists('select')
        self.var = form.get_str('newvar')
        self.suff = form.get_str('suff')
        if not self.var:
            self.var = form.get_str('v')
        pref = form.get_str('pref')
        self.pref = pref[1:] if pref and pref != 'n' else ''
        self.ptype = form.get_str('pref')[0] if form.get_str('pref') else ''
        self.inc = form.get_str('inc')
        self.cycle = form.get_bool('cy')
        self.tumblr = form.get_bool('tu', False)
        self.title = form.get_str('title', self.nname)
        self.link = form.get_str('link')

        # szname = ''
        # self.sx = self.sy = 0
        # if os.path.exists(self.tdir + '/' + fn):
        #     x, y = get_size(self.tdir + '/' + fn)
        #     useful.msg.write((x, y))
        #     for sz in mbdata.ImgSiz:
        #         if x <= sz.size_x:
        #             break

    def action(self, pif, tdir=None, fn=None):
        log_action = False
        if not fn:
            fn = self.fn
        if not tdir:
            tdir = self.tdir
        ret = {'fn': fn, 'dir': tdir, 'act': True}
        from_path = os.path.join(tdir, fn)
        to_dir = to_name = ''
        if self.delete:
            useful.fil.delete(from_path)
            ret['fn'] = ''
        elif self.trash:
            useful.fil.trash(*from_path.rsplit('/', 1), silent=False)
            ret['fn'] = ''
        elif self.archive:
            useful.fil.mover(from_path, os.path.join(tdir, 'archive', fn), mv=True)
            ret['fn'] = ''
        elif self.spam:
            path = '../spam' if os.path.exists(os.path.join(tdir, '..', 'spam')) else 'spam'
            useful.fil.mover(from_path, os.path.join(tdir, path, fn), mv=True)
            ret['fn'] = ''
        elif self.fixed:
            useful.fil.mover(from_path, os.path.join(tdir, 'fixed', fn), mv=True)
            ret['fn'] = ''
        elif self.rename:
            if not self.nname:
                useful.msg.warn('What? (rename, no name)')
            else:
                to_dir = tdir
                to_name = self.nname
        elif self.lib:
            if not self.man:
                useful.msg.warn('What? (lib, no man)')
            elif not os.path.exists(useful.fil.relpath(config.LibDir.MAN.rel, self.man)):
                # man2 = pif.dbh.fetch_alias(self.man)
                # if not man2:
                useful.msg.warn('bad destination')
                # else:
                #     useful.fil.mover(from_path, os.path.join(config.LibDir.MAN.rel, man2['ref_id'].lower(), fn),
                #                       mv=self.mv, ov=self.ov)
            else:
                to_dir = useful.fil.relpath(config.LibDir.MAN.rel, self.man)
                to_name = self.nname
        elif self.mvbin:
            if not os.path.exists(os.path.join('lib', self.cat)):
                useful.msg.warn('bad destination')
            else:
                to_dir = os.path.join('lib', self.cat)
                to_name = self.nname
        elif self.selcat:
            if not (self.man or self.nname) or not self.dest:
                useful.msg.warn('What? (selcat, no name or dest)')
            else:
                ddir = self.dest
                dnam = self.man if self.man else self.nname
                if self.pref:
                    dnam = self.pref + '_' + dnam
                    if self.ptype == 't':
                        ddir = config.ImgDir.ADD.rel
                        if self.suff:
                            dnam += '-' + self.suff
                if dnam:
                    to_name = dnam.lower() + '.jpg'
                    to_dir = ddir
                log_action = True
        elif self.select:
            # inc = self.inc
            if not self.man:
                # self.man = tdir[tdir.rfind('/') + 1:]
                useful.msg.warn('Huh? (select, no man)')
            else:
                ddir = config.ImgDir.MAN.rel
                dnam = self.man
                if self.var:
                    ddir = config.ImgDir.VAR.rel
                    dnam = dnam + '-' + self.var
                    if self.pref:
                        dnam = self.pref + '_' + dnam
                elif self.pref:
                    if self.pref != 'n':
                        dnam = self.pref + '_' + dnam
                    if self.ptype == 't':
                        ddir = config.ImgDir.ADD.rel
                        if self.suff:
                            dnam += '-' + self.suff
                        self.inc = True
                else:
                    useful.msg.warn("What? (select, no var or pref)")
                    dnam = ''
                if dnam:
                    to_name = dnam.lower() + '.jpg'
                    to_dir = ddir
                log_action = True
        else:
            ret['act'] = False
        if to_dir:
            cred = pif.form.get_str('credit')
            if cred:
                photog = pif.dbh.fetch_photographer(cred)
                if not photog or not photog['flags'] & config.Flag.PHOTOGRAPHER_PRIVATE:
                    cred = ''
            useful.fil.mover(from_path, os.path.join(to_dir, to_name), mv=self.mv, ov=self.ov, inc=self.inc)
            ret['fn'] = to_name
            ret['dir'] = to_dir
            if log_action and self.tumblr:
                title = pif.form.get_str('title', to_name)
                if to_dir.startswith('./'):
                    to_dir = to_dir[1:]
                url = pif.secure_prod + os.path.join(to_dir, to_name)
                link = pif.secure_prod + self.link
                title = to_name
                if cred:
                    title += ' credited to ' + photog['name']
                pif.ren.message('Post to Tumblr: ',
                                tumblr.Tumblr(pif).create_photo(caption=title, source=url, link=link))
            pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(cred, to_dir, to_name))
        return ret

    def picture_prefixes(self):
        return [('n', 'no prefix')] + mbdata.ImgSiz.select('s') + mbdata.ImgAdd.select('t')

    sel_moveto = [(config.ImgDir[x].rel, config.ImgDir[x].text) for x in movetos]

    def write(self, pif, fn):
        # root, ext = useful.fil.root_ext(fn.strip())
        # useful.msg.write(f'<a href="?d={self.tdir}">{self.tdir}</a> / ')
        # useful.msg.write(f'<a href="/{self.tdir}/{fn}">{fn}</a>')
        # useful.msg.write('<hr>')
        # useful.msg.write('<form action="/upload/">')

        szname = ''
        x = y = 0
        if os.path.exists(self.tdir + '/' + fn):
            x, y = get_size(self.tdir + '/' + fn)
            useful.msg.write((x, y))
            for sz in mbdata.ImgSiz:
                if x <= sz.size_x:
                    break
        stitch_link = useful.fmt.button("stitch", '/stitch/',
                                        args={'fn_0': f'{self.tdir}/{fn}', 'submit': 1, 'q': '', 'fc': 1})
        self.pref = f's{szname}'
        ostr = (
            f'{pif.form.put_hidden_input(act=1, d=self.tdir, fi=fn)}\n'
            f'{pif.form.put_button_input("delete")}\n'
            f'{pif.form.put_button_input("trash")}\n'
            f'{stitch_link}\n'
            f'New name: {pif.form.put_text_input("newname", 32, value=fn)}\n'
            f'{pif.form.put_button_input("rename")}\n'
            f'{pif.form.put_radio("cpmv", [("c", "copy"), ("m", "move")], self.cpmv)}\n'
        )
        if pif.is_allowed('m'):  # pragma: no cover
            ostr += (
                f'{pif.form.put_checkbox("ov", [("1", "ov")], checked=['1' if self.ov else ''])} overwrite<br>\n'
                f'Man: {pif.form.put_text_input("man", 12, value=self.man)}\n'
                f'{pif.form.put_button_up_down('man')}\n'
                f'{pif.form.put_button_input('move to library', 'lib')}\n'
                f'Category: {pif.form.put_select('cat', img_sel_cat, self.cat)}\n'
                f'{pif.form.put_button_input('move to bin', 'mvbin')}\n'
                f'{pif.form.put_checkbox("cy", [("1", "cycle")], checked=[str(int(self.cycle))])}\n'
                f'{pif.form.put_checkbox("tu", [("1", "tumblr")], checked=[str(int(self.tumblr))])}\n'
                f'{pif.form.put_checkbox("inc", [("1", "increment name")], checked='1')}\n<br>'
                f'Variation: {pif.form.put_text_input("newvar", 5, value=self.var)}\n'
                f'Prefix: {pif.form.put_select("pref", self.picture_prefixes(), self.pref, blank="")}\n'
                f'Suffix: {pif.form.put_text_input("suff", 5, value=self.suff)}\n'
                f'{pif.form.put_button_input('select to casting', 'select')}\n'
                f'Move to: {pif.form.put_select('moveto', self.sel_moveto, self.dest, blank='')}\n'
                f'{pif.form.put_button_input('select to category', 'selcat')}\n'
                f'{pif.form.put_button_input("keep")}\n'
                '<br>\n')

        return x, y, ostr


def get_dir(tdir, name_has='', reverse=False):
    titles = {'dir': 'Directories', 'graf': 'Graphics', 'dat': 'Data Files',
              'exe': 'Executable Files', 'other': 'Other Files', 'log': 'Log Files'}
    files = {'dir': list(), 'graf': list(), 'dat': list(), 'exe': list(), 'other': list(), 'log': list(),
             'titles': titles}
    for f in sorted(os.listdir(tdir), reverse=reverse):
        if name_has and name_has not in f:
            continue
        root, ext = useful.fil.root_ext(f)
        if os.path.exists(tdir + '/' + f):
            if f[-1] == '~' or f == '.crcs' or f[-4:] == '.pyc':
                continue
            fstat = os.stat(tdir + '/' + f)
            perms = fstat.st_mode
            if os.path.isdir(tdir + '/' + f):
                files['dir'].append(f)
            elif ext == 'dat':
                files['dat'].append(f)
            elif ext == 'log':
                files['log'].append(f)
            elif mbdata.ImgType.has(ext):
                files['graf'].append(f)
            elif stat.S_IMODE(perms) & stat.S_IXUSR or ext in ['html', 'php']:
                files['exe'].append(f)
            else:
                files['other'].append(f)
    return files


def format_image_star(pif, image_path, image_file, pic_id='', halfstar=False, target_x=400, target_y=0):
    return useful.sym.image_star(os.path.join(image_path, image_file), pic_id, halfstar, target_x, target_y)


def read_presets(pdir):
    if os.path.exists(os.path.join(pdir, '.ima')):
        presets = eval(open(os.path.join(pdir, '.ima')).read())
        useful.msg.write('read_presets:', presets, '<br>')
        presets['save'] = [1]
        return presets
    return dict()


def write_presets(pdir, presets, force=False):
    if force or os.path.exists(os.path.join(pdir, '.ima')):
        useful.msg.write('write_presets:', presets, '<br>')
        open(os.path.join(pdir, '.ima'), 'w').write(str(presets))


def update_presets(pdir, values):
    if os.path.exists(os.path.join(pdir, '.ima')):
        presets = read_presets(pdir)
        presets.update(values)
        write_presets(pdir, presets)


def promote_picture(pif, mod_id, var_id):
    pif.restrict('a')
    photo_id = f'{mod_id.lower()}-{var_id.lower()}'
    credit = pif.dbh.fetch_photo_credit(f'{config.ImgDir.VAR.rel}', f'{photo_id}.*')
    pif.ren.message('promoting picture for', mod_id, 'var', var_id, 'to',
                    credit['photographer.id'] if credit else 'uncredited')
    for pic in glob.glob(f'{config.ImgDir.VAR.rel}/?_{photo_id}.*'):
        ofn = pic[pic.rfind('/') + 1:]
        nfn = ofn[:ofn.find('-')] + ofn[ofn.find('.'):]
        useful.fil.mover(pic, f'{config.ImgDir.MAN.rel}/{nfn}', ov=True)
    # transfer credit
    if credit:
        pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(credit['photographer.id'],
                        config.ImgDir.MAN.rel, mod_id))

    model = pif.dbh.fetch_casting(mod_id)
    model = pif.dbh.make_man_item(model)
    pif.ren.message('Icon:', mod_id, '|'.join(model.iconname))
    create_icon(pif, mod_id)
    return pif.ren.format_template("blank.html", content='complete')


def demote_picture(pif, mod_id, var_id):
    pif.restrict('a')
    credit = pif.dbh.fetch_photo_credit(config.ImgDir.MAN.rel, mod_id.lower() + '.*')
    pif.ren.message('demoting picture for', mod_id, 'var', var_id, 'to',
                    credit['photographer.id'] if credit else 'uncredited')
    for pic in glob.glob(f'{config.ImgDir.MAN.rel}/?_{mod_id.lower()}.*'):
        ofn = pic[pic.rfind('/') + 1:]
        nfn = ofn[:ofn.rfind('.')] + '-' + var_id.lower() + pic[pic.rfind('.'):]
        useful.fil.mover(pic, f'{config.ImgDir.VAR.rel}/{nfn}', ov=True)
    # transfer credit
    if credit:
        pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(credit['photographer.id'],
                        config.ImgDir.VAR.rel, f'{mod_id.lower()}-{var_id.lower()}.*'))
    return ''


def simple_save(ofi, opth):
    if isinstance(ofi, Image.Image):
        ofi.save(opth)
    else:
        open(opth, "wb").write(ofi)


def read_credit_patterns(pif, photog):
    ents = pif.dbh.depref('credit_pattern', pif.dbh.fetch_credit_patterns())
    prefs = {}
    paths = {}
    for ent in ents:
        if ent['photographer_id'] == photog:
            prefs.setdefault(ent['pattern'], list())
            prefs[ent['pattern']].append(ent['directory'])
            paths.setdefault(ent['directory'], list())
            paths[ent['directory']].append(ent['pattern'])
    return prefs, paths


def get_credit_prefixes(pif):
    return [(x['directory'], x['photographer_id'], x['pattern']) for x in
            pif.dbh.depref('credit_pattern', pif.dbh.fetch_credit_patterns())]


def get_credit_file(pif):
    dirs = {}
    for ent in pif.dbh.depref('credit_pattern', pif.dbh.fetch_credit_patterns()):
        dirs.setdefault(ent['directory'], dict())
        dirs[ent['directory']][ent['pattern']] = ent['photographer_id']
    return dirs


def get_tilley_file(pif):
    mans = {}
    for ent in pif.dbh.depref('credit_pattern', pif.dbh.fetch_credit_patterns()):
        if ent['photographer_id'] == 'DT' and ent['directory'].startswith('man/'):
            mans.setdefault(ent['directory'][4:], list())
            mans[ent['directory'][4:]].append(ent['pattern'])
    return mans


def webp_to_png(pth, fn):
    nfn = fn[:fn.rfind('.')] + '.png'
    ofi = useful.sub.pipe_chain(
        None, [['/usr/local/bin/dwebp', pth + '/' + fn, '-o', '-']], stderr=useful.sub.open_write_dev_null(), verbose=True)
    # useful.msg.write('WTP', pth + '/' + fn, pth + '/' + nfn)
    open(pth + '/' + nfn, 'wb').write(ofi)
    os.unlink(pth + '/' + fn)
    return nfn
