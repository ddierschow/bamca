#!/usr/local/bin/python

import enum
import glob
import os

import basics
import config
import mbdata
import mbmods
import render
import useful

# ---------------------------------------------------------------------


# columns, colspan, rowspan, picsize
# columns MUST NOT exceed 4!
# picsize MUST NOT exceed h!
# colspan must be <= columns!
class PackLayoutEnum(enum.Enum):

    def __new__(cls, value, columns, colspan, rowspan, picsize):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.columns = columns
        obj.colspan = colspan
        obj.rowspan = rowspan
        obj.picsize = picsize
        return obj

    def __init__(self, value, columns, colspan, rowspan, picsize):
        pass

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name] if cls.has(name) else default


pack_layout_keys = ['uid', 'columns', 'colspan', 'rowspan', 'picsize']
pack_layouts = {
    '02v': ('212m', 2, 1, 2, 'm'),
    '03v': ('213m', 2, 1, 3, 'm'),
    '04v': ('214m', 2, 1, 4, 'm'),  # 06v
    '05h': ('431l', 4, 3, 1, 'l'),
    '05s': ('322l', 3, 2, 2, 'l'),
    '05v': ('215m', 2, 1, 5, 'm'),
    '06s': ('323l', 3, 2, 3, 'l'),
    '07s': ('433l', 4, 3, 3, 'l'),
    '08s': ('322la', 3, 2, 2, 'l'),
    # '08v': ('434n', 4, 3, 4, 'm'),
    '10h': ('432l', 4, 3, 2, 'l'),
    # '10v': ('324m', 3, 2, 4, 'm'),
    '1xh': ('111h', 1, 1, 1, 'h'),
    '2xh': ('221h', 2, 2, 1, 'h'),
    '3xh': ('331h', 3, 3, 1, 'h'),
    '4xh': ('441h', 4, 4, 1, 'h'),
    '1x1': ('111ha', 1, 1, 1, 'h'),
    # '2x1': ('211l', 2, 1, 1, 'l'),
    # '2x2': ('212l', 2, 1, 2, 'l'),
    '2x3': ('213l', 2, 1, 3, 'l'),  # 05l
    # '2x4': ('214l', 2, 1, 4, 'l'),
    # '2x5': ('215l', 2, 1, 5, 'l'),
    # '2x6': ('216l', 2, 1, 6, 'l'),
}
PackLayout = PackLayoutEnum('PackLayout', pack_layouts)

# ---- pack list ------------------------------------------------------


def make_pack_list(pif, format_type, sec='', year='', region='', lid='', material='', verbose=False):
    # need to adapt this for id-var
    pif.ren.set_button_comment(pif)
    years = set()
    regions = set()
    materials = set()
    title = pif.form.search('title')
    sections = pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id=pif.page_id))

    pack_ids_found = []
    llineup = render.Listix()
    sec_id = sec if sec else sections[0].id if sections else '5packs'
    num_mods = 2 if sec_id == '2packs' else 10 if sec_id == '10packs' else 5
    page_id = pif.form.get_str('page')
    packs = pif.dbh.make_pack_items(pif.dbh.fetch_packs(page_id=pif.page_id))
    sizes = make_imgsizes(pif, pif.ren.img.pic_dir)
    heads = {'pic': '', 'name': 'Name', 'year': 'Year', 'product_code': 'Product Code', 'material': 'Material',
             'edlink': 'Pack ID', 'region': 'Rg', 'country': 'Cy', 'layout': 'Ly', 'thumb': 'Th', 'stars': 'Models',
             'rel': 'Related', 'id': 'ID', 'regionname': 'Region', 'note': 'Note'}

    for lsection in sections:
        if sec and lsection.id != sec:
            continue

        cols = (
            (['edlink'] if verbose else ['id'] if lsection.show_ids else []) +
            ['pic', 'name', 'year', 'product_code', 'material'] +
            (['region', 'country', 'layout', 'thumb', 'stars', 'rel'] if verbose else ['regionname']) + ['note'])

        entries = list()
        for pack in packs:
            if pack.section_id == lsection.id:
                if not verbose and pack.id in pack_ids_found:
                    continue
                pack_ids_found.append(pack.id)
                years.add(pack.first_year)
                regions.add(pack.region)
                materials.add(pack.material)
                if ((year and (year < pack.first_year or year > pack.end_year)) or
                        (region and region != pack.region) or
                        (lid and not pack.id.startswith(lid)) or
                        (material and material != pack.material) or
                        not useful.search_match(title, pack.name)):
                    continue

                pack.year = (f"{pack.first_year}-{pack.end_year}"
                             if (pack.end_year and pack.end_year != pack.first_year) else pack.first_year)
                pack.layout = (pack.layout if PackLayout.has(pack.layout) else f'<font color="red">{pack.layout}</font>')
                pack.page = page_id
                pack.regionname = mbdata.Region[pack.region].value
                pack.pic = useful.sym.comment_icon.get('c') if imgsizes(
                    pif, pif.ren.img.pic_dir, pack.id.lower(), sizes) else ''
                pack.material = mbdata.Material.get(pack.material, '')
                if pack.not_made:
                    pack.product_code = useful.sym.comment_icon.get('n')
                else:
                    # pack.name = f'<a href="?page={pack.page}&id={pack.id}">{pack.name}</a>'
                    pack.name = f'<a href="/pack/{pack.id}/">{pack.name}</a>'
                if verbose:
                    modify_pack_admin(pif, pack)
                entries.append(pack)
        if not entries and not pif.is_allowed('a'):
            continue
        entries.sort(key=lambda x: (getattr(x, pif.form.get_str('order', 'first_year')), x.rawname, x.first_year))
        lsec = render.Section(section=lsection, colist=cols, headers=heads, note='',
                              range=[render.Range(entry=entries, note='', styles=dict(zip(cols, cols)))])
        if pif.is_allowed('a'):  # pragma: no cover
            if format_type == 'packs':
                lsec.name += ' ' + useful.fmt.button('see', "/pack/", args={'page': page_id, 'sec': lsec.id})
            lsec.name += ' ' + useful.fmt.button('add', "/mass/pack/", args={'section_id': sec_id, 'num': num_mods})

        llineup.section.append(lsec)
    context = {
        'page_id': pif.page_id,
        'years': sorted(years),
        'regions': [(x, mbdata.Region[x]) for x in sorted(regions)],
        'materials': [(x, mbdata.Material.get(x, 'unknown')) for x in sorted(materials)],
        'llineup': llineup.prep(),
        'section_id': sec_id,
        'num': num_mods,
        # 'lid': calc_pack_select(pif, packs),
    }
    return pif.ren.format_template('packlist.html', **context)


def modify_pack_admin(pif, pack):
    pmodels = distill_models(pif, pack, pif.page_id)
    pack.stars = [useful.sym.star(
        'green' if not pmodels[x].get('id') else
        'red' if not pmodels[x].get('vs.var_id') else
        'yellow' if pmodels[x]['imgstr'].find('-') < 0 else
        'black') for x in sorted(pmodels)]
    pack.edlink = (
        '<a href="/mass/pack/?verbose=1&'
        f'section_id={pack.section_id}&pack={pack.id}&var={pack.var}&num=">{pack.longid}</a>')
    relateds = pif.dbh.fetch_packs_related(pack.id)
    pack.rel = ' '.join(sorted([x['pack.id'] for x in relateds]))


# ---- single pack ----------------------------------------------------


def do_single_pack(pif, format_type, pid):
    pif.ren.hide_title = True
    pif.ren.add_tail('icons')
    packs = pif.dbh.make_pack_items(pif.dbh.fetch_pack(pid))
    if not packs:
        raise useful.SimpleError(
            f"That {'pack' if format_type == 'packs' else 'playset'} doesn't seem to exist.", status=404)
    pif.ren.hierarchy_append('', packs[0].rawname.replace(';', ' '))

    llineup = render.Matrix(tail=[''])
    for pack in packs:
        if pack.first_year.isdigit():
            pif.ren.bamcamark = mbdata.bamcamark(int(pack.first_year))
        pack_id = pack.id
        page_id = pack.page_id
        db_relateds = pif.dbh.fetch_packs_related(pack_id)
        relateds = [
            {
                'link': useful.fmt.link("/pack/", r['base_id.rawname'].replace(';', ' '),
                                        args={'page': pif.form.get_str('page'), 'id': r['pack.id']}),
                'product_code': r['pack.product_code'],
                'region': mbdata.Region.get(r['pack.region'], ''),
                'country': mbdata.Country[r['pack.country']].value if r['pack.country'] in mbdata.Country else '',
                'material': mbdata.Material.get(r['pack.material'], ''),
                'description': r['base_id.description'],
            }
            for r in db_relateds
        ]

        pmodels = distill_models(pif, pack, pack.page_id)
        if pack.layout.isdigit() and len(pack.layout) == 4:
            layout = [int(x) for x in pack.layout[:3]] + pack['layout'][3:]
        elif not pmodels:
            layout = PackLayout['1xh']
        else:
            layout = PackLayout.get(pack.layout, PackLayout['4xh'])

        entries = [render.Entry(
            text=show_pack(pif, pack, layout.picsize), class_name=f'bg_lg width_{layout.picsize}',
            display_id='0', colspan=layout.colspan, rowspan=layout.rowspan)]
        for mod in sorted(pmodels.keys()):
            pmod = pmodels[mod]
            pif.ren.comment("do_single_pack mod", pmod)
            pmod.sub_id = ''

            if pmod.no_specific_casting:
                pmod.no_casting = 1
                pmod.name = pmod.subname
                pmod.subname = ''
                pif.ren.add_foot_icon('m')
            else:
                if pmod.imgstr.find('-') < 0:
                    pif.ren.add_foot_icon('i')
                if not pmod.vs.var_id:
                    pmod.no_variation = 1
                    pif.ren.add_foot_icon('v')

            useful.msg.comment(pmod.__dict__)
            entries.append(
                render.Entry(data=show_pack_model(pif, pmod), class_name=pmod.style_id or 'wh', display_id=1))

        llineup.section.append(render.Section(id='', columns=layout.columns, anchor=pack.id,
                                              range=[render.Range(entry=entries)]))

    left_bar_content = make_left_bar_content(pif, page_id, pack) if pif.is_allowed('a') else ''

    # icon_add = {'suffix': 'gif', 'also': {'class': 'centered'}, 'tail': '<p>', 'nopad': True}
    left_bar_icons = [pif.ren.img.format_icon('p_' + packs[0].section_id)]

    pif.ren.set_button_comment(pif, keys={'d': 'id'})
    context = {
        'title': packs[0].name,
        'note': packs[0].note,
        'type_id': 'p_' + packs[0].section_id,
        'icon_id': '',  # pack_id,
        'vehicle_type': '',
        'rowspan': 4,
        'left_bar_icons': left_bar_icons,
        'left_bar_content': left_bar_content,
        'llineup': llineup.prep(),
        'relateds': relateds,
    }
    return pif.ren.format_template('pack.html', **context)


def make_left_bar_content(pif, page_id, pack):
    cat = (':5P' if page_id in ('packs.5packs', 'packs.lic5packs') else
           ':10P' if page_id == 'packs.10packs' else
           ':3P' if page_id == 'packs.3packs' else '')
    lib_set_dir = pif.ren.img.lib_dir.replace('prod', 'set')
    lib_man_dir = config.LibDir.MAN
    lines = [
        '',
        f'<span style="font-size: x-small;">{page_id}/{pack.id}{cat}</span>',
        '',
        f'<b><a href="{useful.fmt.editor_link("pack", id=pack.id)}">Pack</a></b>',
        f'<b><a href="/traverse/?d={pif.ren.img.lib_dir}">Library</a></b>',
        f'<b><a href="/mass/pack/?verbose=1&section_id={pack.section_id}&pack={pack.id}&num=">Edit</a></b>',
        '',
        # would like to pass in picsize (layout.picsize)
        f'<b><a href="/upload/?d=./{pif.ren.img.lib_dir}&n={pack.id}">Package</a></b>',
        f'<b><a href="/upload/?d=./{lib_set_dir}&n={pack.id}">Contents</a></b>',
        f'<b><a href="/upload/?d=./{lib_man_dir}&n={pack.id}&m={pack.id}&c={pack.id}">Man</a></b>',
        '',
    ]
    joiner = "\n<br>"  # because f-strings
    return f'<center>{joiner.join(lines)}</center>\n'


def make_imgsizes(pif, pdir):
    sizes = {}
    for fn in glob.glob(os.path.join(pdir, '?_*.jpg')):
        fn = fn[fn.rfind('/') + 1:-4]
        sizes.setdefault(fn[2:], [])
        sizes[fn[2:]].append(fn[0])
    return sizes


def imgsizes(pif, pdir, pic_id, sizes=None):
    sl = []
    if sizes:
        for k, v in sizes.items():
            if k == pic_id or k.startswith(pic_id + '-'):
                sl.extend(v)
    else:
        fl = [x[x.rfind('/') + 1:-4] for x in glob.glob(os.path.join(pdir, f'?_{pic_id}*.jpg'))]
        sl = [x[0] for x in fl if x[2:] == pic_id or x[2:].startswith(pic_id + '-')]
    return (' '.join(sorted(set(sl)))).upper()


def distill_models(pif, pack, page_id):
    pack_id = pack.longid
    pml = pif.dbh.fetch_pack_models(pack_id=pack.id, pack_var=pack.var, page_id=page_id)
    model_list = pif.dbh.make_pack_model_items(pml)
    pack.pic += imgsizes(pif, pif.ren.img.pic_dir, pack_id.lower())
    linmod = pif.dbh.fetch_lineup_model(where={"mod_id": f"'{pack_id}'"})
    pack.thumb = useful.sym.square(hollow=True, checked=linmod)
    if ''.join(pif.ren.img.find_file(pack_id, pdir=config.ImgDir.MAN.top, prefix=mbdata.ImgSiz.SMALL.value)):
        pack.thumb += useful.sym.star('black')
    pmodels = {}

    for mod in model_list:
        mod.not_made = mod.picture_only = mod.no_specific_image = mod.no_casting = mod.no_variation = 0
        mod.show_vars = mod.is_product_picture = mod.is_reused_product_picture = 0
        mod.href = ''
        mod.style_id = 'bg_' + mod.style_id
        mod.pdir = pif.ren.img.pic_dir
        mod.spdir = config.ImgDir.get_short(mod.pdir, mod.pdir)
        sec_ids = ['.', '', f"{pack_id}.", f"{pack_id}.{mod.display_order}"]
        if f"{mod.vs.sec_id}.{mod.vs.ran_id}" in sec_ids:
            mod.imgl = [f'{mbdata.ImgSiz.SMALL.value}_{mod.mod_id}', mod.mod_id,
                        f'{mbdata.ImgSiz.SMALL.value}_{pack.id}-{mod.mod_id}', f'{pack.id}-{mod.mod_id}',
                        ]
            for s in mod.man.descs:
                if s.startswith('same as '):
                    mod.imgl.extend([f'{mbdata.ImgSiz.SMALL.value}_{s[8:]}', s[8:]])
            if not mod.vs.ref_id:
                mod.vs.ref_id = ''
            if not mod.vs.sec_id:
                mod.vs.sec_id = ''
            mod.pic_id = mod.vs.sec_id or mod.pack_id
            if not mod.no_specific_casting:
                mod.href = (
                    f"/id/{mod.mod_id}/?dir={mod.spdir}&pic={mod.pic_id}&ref={mod.vs.ref_id}&"
                    f"sec={mod.vs.sec_id}&ran={mod.vs.ran_id}")
                mod.href = f"/id/{mod.mod_id}/p/{mod.pic_id}/"
            mod.vars = []
            mod.pics = []
            if mod.display_order not in pmodels:
                pmodels[mod.display_order] = mod
            if mod.v.picture_id:
                pmodels[mod.display_order].pics.append(mod.v.picture_id)
            else:
                pmodels[mod.display_order].pics.append(mod.vs.var_id)
            if mod.vs.var_id:
                pmodels[mod.display_order].vars.append(mod.vs.var_id)
    for dispo in pmodels:
        pmodels[dispo].imgstr = pif.ren.img.format_required(
            pmodels[dispo].imgl, pdir=config.ImgDir.MAN.top, prefix=mbdata.ImgSiz.SMALL.value,
            vars=pmodels[dispo].pics)
    return pmodels


# columns (id, page_id, section_id, name, first_year, end_year, region, layout, product_code, material, country)
def show_pack(pif, pack, picsize):
    pack_id = pack.longid

    prod_credit = pif.dbh.fetch_photo_credit(pif.ren.img.pic_dir, pack_id, verbose=True)
    pack.credit = prod_credit['photographer.name'] if prod_credit else ''
    prod_pic = pif.ren.img.find_path(pack_id, largest=picsize)

    cont_dir = pif.ren.img.pic_dir.replace('prod', 'set')
    cont_pic = pif.ren.img.find_path(pack_id, largest=picsize, pdir=cont_dir)

    pics = []
    if prod_pic:
        ostr = prod_pic
        pics.append(prod_pic)
    if cont_pic:
        ostr = cont_pic
        pics.append(cont_pic)
    ostr = pif.ren.img.format_selector(pics, 'ps') + '<br>'
    ostr += pif.ren.img.format_selectable(pics, 'ps')
    if pack.credit:
        ostr += f'<div class="credit">Photo credit: {pack.credit}</div>'

    # Ideally this would come from section.flags but we don't have that here.
    # So this is a giant FAKE OUT
    if pack.var:
        ostr = f'<b>{pack.longid}</b><br>{ostr}'

    year = pack.first_year if pack.first_year else ''
    if pack.first_year and pack.end_year and pack.end_year != pack.first_year:
        year += '-' + pack.end_year
    prod_title = [pack.name]
    if year:
        prod_title.append(year)
    ostr += f'<h4 class="prodtitle">{' - '.join(prod_title)}</h4>'

    pack.country = mbdata.Country[pack.country].value if pack.country in mbdata.Country else ''
    pack.material = mbdata.Material.get(pack.material, '')
    if pack.product_code:
        ostr += f'{pack.product_code}<br>'
    if pack.region:
        ostr += f'{mbdata.Region[pack.region].value}<br>'
    ostr += '<p>'
    if pack.first_year and pack.end_year and pack.end_year != pack.first_year:
        ostr += f'<b>{pack.first_year}-{pack.end_year}</b><br>'
    dets = [x for x in [pack.country, pack.material] if x]
    ostr += ' - '.join(dets)
    return f'<center>{ostr}</center>'


def show_pack_model(pif, pmod):
    pmod.anchor = pmod.number = ''
    pmod.descriptions = []
    if pmod.v.text_description:
        # pmod['v.text_description'] += (' (' + pmod['v.date'] + ')' if pmod.get('v.date') else '')
        pmod.descriptions = [pmod.v.text_description]  # fix this
    pmod.product = ''
    if pmod.imgstr.find('-') < 0:
        pmod.no_specific_image = 1

    desclist = list()
    for var in pmod.descriptions:  # dedup
        if var and var not in desclist:
            desclist.append(var)

    pmod.descriptions = desclist

    if 1:  # not pmod.disp_format or not pmod.shown_id:
        pmod.displayed_id = '&nbsp;'
    else:
        pmod.displayed_id = pmod.disp_format % pmod.shown_id
    pmod.picture_id = ''

    return mbmods.make_man_item_with_product_link(pif, pmod)


# ---- main -----------------------------------------------------------


@basics.cgi_page
def cgi_packs_main(pif):
    return packs_main(pif, pif.form.get_id('id'))


def packs_main(pif, pid=None):

    def fmt_link(sec):
        return useful.fmt.link(
            f'/packs/{sec["id"]}/', pif.ren.img.format_icon(f"p_{sec['id']}", also={'class': 'centered'}) +
            f"<center>{sec['name']}</center>")

    pif.ren.set_page_extra(pif.ren.image_selector_js)
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/pack/', 'Multi-Model Packs')
    if pid:
        return do_single_pack(pif, 'packs', pid)
    elif pif.form.has('page'):
        return make_pack_list(
            pif, 'packs',
            verbose=pif.is_allowed('m', pif.form.get_int('verbose')),
            **pif.form.get_dict(['sec', 'year', 'region', 'lid', 'material']))
    elif pif.form.has('sec'):
        pif.ren.hide_title = True
        sections = pif.dbh.fetch_sections_by_page_type('packs', pif.form.get_str('sec'))
        if not sections:
            return mbmods.make_page_list(pif, 'packs', fmt_link)
        pif.page_id = sections[0]['page_info.id']
        return make_pack_list(
            pif, 'packs',
            verbose=pif.is_allowed('m', pif.form.get_int('verbose')),
            **pif.form.get_dict(['sec', 'year', 'region', 'lid', 'material']))
    return mbmods.make_page_list(pif, 'packs', fmt_link)


# ---- play ----------------------------------


@basics.cgi_page
def cgi_play_main(pif):
    return play_main(pif, pif.form.get_id('id'))


def play_main(pif, pid=None):
    pif.ren.set_page_extra(pif.ren.image_selector_js)
    pif.set_page_info('playset.ps')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/play/', 'Playsets')
    if pid:
        # pif.form.set_val('id', pif.form.get_list('id')[0])  # with no id this blows
        # pid = useful.clean_id(pif.form.get_str('id'))
        return do_single_pack(pif, 'playset', pid)
    return make_pack_list(pif, 'playset',
                          verbose=pif.is_allowed('m', pif.form.get_int('verbose')),
                          **pif.form.get_dict(['sec', 'year', 'region']))


cmds = [
]


# ---- carry ---------------------------------


@basics.cgi_page
def cgi_carry_main(pif):
    return carry_main(pif, pif.form.get_id('id'))


def carry_main(pif, pid=None):  # identical to play, except, ya know, not.
    pif.ren.set_page_extra(pif.ren.image_selector_js)
    pif.set_page_info('carry.cc')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/carry/', 'Carrying Cases')
    if pid:
        return do_single_pack(pif, 'carry', pid)
    return make_pack_list(pif, 'carry',
                          verbose=pif.is_allowed('m') and pif.form.get_int('verbose'),
                          **pif.form.get_dict(['sec', 'year', 'region']))


cmds = [
]


# ---- giftware ------------------------------


@basics.cgi_page
def cgi_giftware_main(pif):
    return giftware_main(pif, pif.form.get_id('id'))


def giftware_main(pif, pid=None):  # identical to play, except, ya know, not.
    pif.ren.set_page_extra(pif.ren.image_selector_js)
    pif.set_page_info('giftware.gw')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/giftware/', 'Giftware')
    if pid:
        return do_single_pack(pif, 'giftware', pid)
    return make_pack_list(pif, 'giftware',
                          verbose=pif.is_allowed('m') and pif.form.get_int('verbose'),
                          **pif.form.get_dict(['sec', 'year', 'region']))


cmds = [
]


# ---- ---------------------------------------


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list(cmds=cmds, page_id='editor', dbedit='')
