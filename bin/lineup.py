#!/usr/local/bin/python

import csv
import json
import os
import re
import sys

import basics
import config
import imglib
import mbdata
import mbmods
import render
import useful


# 1953-1969  pic/prod/lrw
# 1970-1982  pic/prod/lsf
# 1983-1992  pic/prod/univ
# 1993-1997  pic/prod/tyco
# 1998-2004  pic/prod/mtlaurel
# 2005-2015  pic/prod/elseg
# 2016-      pic/prod/mworld

# A 1981 1987 1991-1993 1997 2000-2001
# B 2000-2001
# D 1999-2001
# J 1977-1992
# L 2008-2011
# R 1982-2018
# U 1982-2018
# W 1953-1981

# X.01 | Packaging                              | pub      |
# X.02 | Catalogs                               | pub      |
# X.03 | Advertisements                         | pub      |
# X.11 | Series                                 | series   |
# X.14 | Collectors                             | series   |
# X.15 | Moving Parts                           | series   |
# X.17 | Promotional                            | promo    |
# X.19 | Convoy                                 | series   |
# X.21 | Early Lesney Toys                      | ks       |
# X.22 | Major Packs                            | ks       |
# X.23 | King Size                              | ks       |
# X.24 | Real Working Rigs                      | ks       |
# X.25 | Super Rigs                             | ks       |
# X.31 | Models of Yesteryear                   | yy       |
# X.32 | Dinky                                  | yy       |
# X.33 | Giftware                               | yy       |
# X.34 | Collectibles                           | yy       |
# X.41 | Accessory Packs                        | acc      |
# X.42 | Sky Busters                            | sb       |
# X.51 | Buildings                              | bld      |
# X.52 | Playsets                               | bld      |
# X.53 | Carrying Cases                         | acc      |
# X.60 | Presentation Sets                      | pack     |
# X.61 | Gift Sets / Battle Kings               | pack     |
# X.62 | 2-Packs / Hitch n Haul                 | pack     |
# X.63 | 3-Packs                                | pack     |
# X.65 | 5-Packs                                | pack     |
# X.66 | Licensed 5-Packs                       | pack     |
# X.67 | Themed 5-Packs / Action Launchers      | pack     |
# X.68 | Larger Packs                           | pack     |
# X.71 | Roadways                               | pub      |
# X.72 | Games and Puzzles                      | pub      |
# X.73 | Books                                  | pub      |
# X.78 | Displays                               | acc      |

# Australia also had the MB76-79 in 1981.
# The Australian amalgamated range of the mid-1980s (where they mixed the ROW and USA ranges for their 1-75),
# and the 1997 Aussie exclusive 1-75 models? They often get forgotten.

# Germany had a few exclusive 1-75 versions for their market in 1977.


def calc_lineup_model(pif, lsec, year, region, mod):
    id_re = re.compile(r'(?P<a>[a-zA-Z]+)(?P<n>\d+)')
    mod.image_format = lsec.link_format
    mod.anchor = f"{region.replace('.', '')}.{mod.number}"
    mod.class_name = ''
    mod.product = ''
    mod.prod_id = ''
    mod.href = ''
    mod.is_reused_product_picture = 0
    mod.is_product_picture = 0
    mod.halfstar = 0
    mod.displayed_id = ''  # '&nbsp;'
    if not mod.pdir:
        pdir = lsec.pic_dir
        mod.pdir = pdir = pdir or pif.ren.img.pic_dir
    mod.spdir = config.ImgDir.get_short(mod.pdir, mod.pdir)

    if not lsec.no_firsts and str(year) == mod.man.first_year:
        mod.class_name = 'revcasting' if mod.man.casting_revised else 'newcasting'

    # at this point it might better to use mod.man.model_type but i'm not sure
    if mod.pack.id:
        mod.prod_id = mod.pack.id
        if mod.image_format:
            mod.product = mod.pack.id
        if pif.ren.img.find_path([mod.product], pdir=mod.pdir, largest=mbdata.ImgSiz.GIGANTIC):
            mod.is_product_picture = 1
        if mod.pack.section_id == 'playset':
            mod.href = f"/play/{mod.pack.id}/?page={mod.pack.page_id}"
        elif mod.pack.section_id == 'carry':
            mod.href = f"/carry/{mod.pack.id}/?page={mod.pack.page_id}"
        else:
            mod.href = f"/pack/{mod.pack.id}/?page={mod.pack.page_id}"
    elif mod.pub.id:
        mod.prod_id = mod.pub.id
        mod.product = f'{mod.pub.id}_01'
        if pif.ren.img.find_path([mod.product], pdir=mod.pdir, largest=mbdata.ImgSiz.GIGANTIC):
            mod.is_product_picture = 1
        mod.href = f"/pub/{mod.pub.id}/"
    elif mod.page.id:  # series
        mod.prod_id = mod.product = mod.page.id
        mod.href = f"/series/{mod.mod_id[7:]}/"
        if mod.sub_id:
            mod.href += f"#{mod.sub_id}"
            # mod.product += f"-{mod.sub_id}"
    elif mod.man.id:
        # modify this if rank_id exists
        mod.prod_id = mod.man.id
        if mod.image_format:
            imgfmt = (mod.image_format.replace('w', pif.form.get_strl('region'))
                      if not region.startswith('X') and int(mod.year) > 1970 else mod.image_format)
            mod.product = imgfmt % mod.number
        if pif.ren.img.find_path([mod.product], suffix='jpg', pdir=mod.pdir, largest='m'):
            mod.is_product_picture = 1
        # seems to do the wrong thing with xsecs, see 2023 X.17 #11
        if mod.base_id:
            mod.href = f"/id/{mod.man.id}/p/{mod.base_id}/"
        else:
            mod.href = f"/id/{mod.man.id}/?dir={mod.spdir}&pic={mod.product}" + (
                       "&ref=&sec=&ran=" if mod.not_made else
                       f"&ref={mod.vs.ref_id}&sec={mod.vs.sec_id}&ran={mod.vs.ran_id}")
        mod.halfstar = int(mod.multi_vars)

    mod.product = mod.product.replace('.', '_')
    mod.large_img = pif.ren.img.format_required(
        mod.product, suffix='jpg', pdir=mod.pdir, largest='m', also={'class': 'largepic'})

    if lsec.default_ids:
        mod.shown_id = mod.man.default_id(mod.mod_id)
        disp_format = '%s'
    else:
        mod.shown_id = '' if mod.no_id else mod.number
        disp_format = lsec.disp_format
    if 'ID' in disp_format:
        id_m = id_re.match(mod.prod_id)
        if id_m:
            mod.displayed_id = disp_format.replace('ID', f"{id_m.group('a')}-{id_m.group('n')}")
    elif disp_format and mod.shown_id:
        mod.displayed_id = disp_format % (mod.shown_id)
    mod.upload_link = useful.fmt.link("/upload/", mod.large_img,
                                      args={'d': mod.pdir.replace('pic', 'lib'), 'n': mod.product})
    return mod


def create_lineup(pif, mods, year, lsec, fdebug=False):
    # useful.msg.comment('CLS', year, lsec.__dict__)
    region = lsec.id
    vssec = region.replace('.', '')
    is_extra = region.startswith('X')
    regions = [vssec] if is_extra else mbdata.Region.tree(region) + ['']
    if is_extra:
        mods = [x for x in mods
                if x.region == region and (not x.vs.ref_id or x.vs.sec_id == vssec)]
    else:
        mods = [x for x in mods if not x.region.lower().startswith('x')]

    # 1. lay down model list from current region only.
    mods.sort(key=lambda x: (x.number, x.display_order,))
    ref_id = f'year.{year}'

    modlist = []
    foundlist = []
    for mod in mods:
        if (mod.number, mod.display_order,) not in foundlist:
            if ((not mod.vs.ran_id or not mod.vs.ran_id.isdigit() or
                    int(mod.vs.ran_id) == mod.number) and
                    ((is_extra and region == mod.region and
                      mod.vs.sec_id == vssec or not mod.vs.sec_id) or
                     not is_extra)):
                pass  # we're good, now add it below
            elif mod.not_made:
                # see 2019:3 vs :99.  if #3 has vs and #99 doesn't, that ^ can't show #99.
                mod.var.clear()
            else:
                continue
            # useful.msg.comment('CL', lsec, year, region, mod)
            modlist.append(calc_lineup_model(pif, lsec, year, region, mod))
            foundlist.append((mod.number, mod.display_order,))

    # 2. edit model list for only entries we're interested in
    mods = [mod for mod in mods if mod.vs.sec_id is None or (
        (not mod.vs.ran_id.isdigit() or int(mod.vs.ran_id) == mod.number) and
        (mod.vs.ran_id.isdigit() or mod.vs.sec_id in regions))
    ]

    # 3. put it in a usable order
    def mod_sort_key(x):
        return (x.number, x.display_order,
                0 if (is_extra or x.vs.sec_id is None or x.vs.sec_id.startswith('X') or x.vs.sec_id.isdigit()) else
                regions.index(x.vs.sec_id),)

    mods.sort(key=mod_sort_key)

    # 4. traverse region tree to figure out variation(s)
    for curmod in modlist:
        set_vars(mods, curmod, regions, ref_id, fdebug)

    # 5. declare victory and grab a beer
    return modlist


def set_vars(rmods, curmod, regions, ref_id, fdebug=False):
    '''Given a model and a lineup, try to figure out where to
    insert that model into the lineup.  This is not easy.'''

    def debug_out(*args):
        if fdebug:
            useful.msg.write(*args)

    if fdebug:
        useful.msg.write('--------------------------------------------------------')
        useful.msg.write('SETVAR', regions, ref_id)
        # useful.msg.write('CURMOD:', useful.defang(curmod), str(curmod.__dict__))
        for rmod in rmods:
            if (rmod.number == curmod.number and
                    rmod.display_order == curmod.display_order):
                useful.msg.write(
                    'RMOD:', rmod.number, 'ord', rmod.display_order,
                    'vs.ref_id', rmod.vs.ref_id, 'vs.sec_id', rmod.vs.sec_id, 'var', rmod.var.var,
                    rmod.var.text_description, 'pic', rmod.var.picture_id)

    quittable = False
    for region in regions:
        debug_out('CHECK', region)
        for rmod in rmods:
            if ((region.startswith('X') and not rmod.vs.sec_id) or
                    (rmod.number == curmod.number and
                     rmod.display_order == curmod.display_order and
                     rmod.vs.sec_id == region)):
                # add to cvarlist
                for var in curmod.cvarlist:
                    if rmod.var.var in var['var_ids']:
                        debug_out('NO UPDATE')
                        break  # "I seen the airport." -- Stephens
                    elif rmod.var.text_description == var['desc']:
                        debug_out('UPDATE', rmod.var.var, rmod.var.text_description)
                        var['var_ids'].append(rmod.var.var)
                        pic_id = rmod.var.picture_id if rmod.var.picture_id else rmod.var.var
                        if pic_id not in var['picture_ids']:
                            var['picture_ids'].append(pic_id)
                        var['vars'] = ','.join(var['var_ids'])
                        break
                else:
                    pic_id = rmod.var.picture_id if rmod.var.picture_id else rmod.var.var
                    curmod.cvarlist.append({'var_ids': [rmod.var.var], 'desc': rmod.var.text_description,
                                            'picture_ids': [pic_id], 'vars': rmod.var.var})
                    curmod.sec_id = rmod.vs.sec_id
                    debug_out('ADD', rmod.var.var, rmod.var.text_description)

                    if rmod.vs.sec_id == region:
                        quittable = True
            else:
                debug_out('NO ADD')
        if quittable:
            break
    debug_out('<br>')
    return curmod


def get_lineup_sections(pif, year, region, section_types):
    secs = pif.dbh.make_sec_items(pif.dbh.fetch_sections(
        where=f"not flags & {config.Flag.SECTION_HIDDEN}"
        if pif.ren.diff_run or not (pif.ren.is_alpha or pif.ren.is_beta) else '',
        page_id=f'year.{year}'))
    if not secs:
        raise useful.SimpleError(
            """I'm sorry, that lineup was not found.  Please use your "BACK" button or try something else.""", status=404)

    xsecs = [x for x in secs if x.id.startswith('X') and x.category in section_types]
    secs = [x for x in secs if not x.id.startswith('X')]

    for region in mbdata.Region.tree(region):
        lsecs = [x for x in secs if x.id.startswith(region)]
        if lsecs:
            break
    else:
        region = ''
        lsecs = [{}]
    return region, lsecs[0], lsecs[1:] if 'man' in section_types else [], xsecs


def create_lineup_sections(pif, year, region, section_types, fdebug=False):
    year = useful.correct_year(year)
    region = mbdata.correct_region(region, year)
    if not region:
        raise useful.SimpleError(
            """I'm sorry, that lineup was not found.  Please use your "BACK" button or try something else.""", status=404)

    region, mainsec, secs, xsecs = get_lineup_sections(pif, year, region, section_types)
    limits = pif.dbh.fetch_lineup_limits()

    # generate main section
    mainsec.year = year
    mainsec.region = region
    mainsec.mods = []
    mainsec.first_year = int(limits['min(year)'])
    mainsec.last_year = int(limits['max(year)'])

    if 'man' in section_types:
        modlist = create_lineup(pif, pif.dbh.fetch_lineup_models(year, region), year, mainsec, fdebug)

        # carve up modlist by section
        if secs:
            endv = modlist[-1].number
            for sec in reversed(secs):
                sec.id = f'{region}_{sec.display_order}'
                sec.graphics = pif.ren.img.format_optional([
                    f"{sec.img_format[:4]}{region}s{sec.display_order:02}".lower()])
                sec.end = endv
                sec.mods = [x for x in modlist if x.number > sec.start and x.number <= endv]
                endv = sec.start
        else:
            mainsec.id = f'{region}_1'
            mainsec.graphics = pif.ren.img.format_optional([f'{mainsec.img_format[:4]}{region}s'])
            mainsec.mods = modlist

    # generate extra sections
    lmods = pif.dbh.fetch_lineup_models(year, [x.id for x in xsecs])
    for sec in xsecs:
        # lmods = pif.dbh.fetch_lineup_models(year, sec.id)
        sec.mods = create_lineup(pif, lmods, year, sec, fdebug)

    return mainsec, secs, xsecs


def render_lineup_model(pif, mod, comments, unroll=False, large=False):
    mod.anchor = mod.anchor or f'{mod.number}'
    ostr = ''
    if mod.is_product_picture:
        comments.add('c')
    if large:
        ostr += f'<table><tr><td width=400>{mod.upload_link}</td><td><center>'
    if unroll and mod.man.id and mod.cvarlist:
        for cvar in mod.cvarlist:
            ostr += render_lineup_model_var(pif, mod, comments, show_var=cvar['var_ids'][0])
    else:
        ostr += render_lineup_model_var(pif, mod, comments)
    style_id = mod.style_id
    class_name = f'{mod.class_name}{' bg_' + style_id if style_id else ''}'
    if large:
        # ostr += '<br>' + useful.fmt.button("edit", useful.fmt.editor_link('lineup_model', id=mod.lineup_model.id))
        ostr += '<br>'.join([
            'name' + pif.form.put_text_input(f'description.{mod.id}', 64, value=mod.name),
            'style' + pif.form.put_text_input(f'style_id.{mod.id}', 4, value=mod.style_id),
            pif.form.put_checkbox(f'halfstar.{mod.id}', [(1, 'multi')], checked=[mod.halfstar]),
            '</center></td></tr></table>'])
    return render.Entry(
        text=ostr,
        # display_id=mod.style_id,
        # style=mod.style,
        class_name=class_name,
        also=mod.also,
        data=mod,
    )


def render_lineup_model_var(pif, mod, comments, show_var=None):
    imglist = []
    varlist = []
    imgname = mod.mod_id.replace('.', '_')
    if mod.not_made:
        imglist.append(imgname)
        comments.add('n')
    elif mod.page.id:
        imglist.append(imgname)
        if mod.sub_id:
            imglist.insert(0, f"{imgname}-{mod.sub_id}")
    elif mod.mod_id:
        imglist.append(imgname)
        for x in mod.cvarlist:
            if not show_var or show_var in x['var_ids']:
                varlist.extend(x['picture_ids'])
    imgstr = pif.ren.img.format_required(imglist, prefix=mbdata.ImgSiz.SMALL, vars=[x for x in varlist if x],
                                         pdir=config.ImgDir.MAN.top)
    mod.imgstr = imgstr
    mod.descriptions = [x['desc'] for x in mod.cvarlist if not show_var or show_var in x['var_ids']]
    mod.no_specific_image = 0
    if mod.uses_variations() and not mod.not_made:
        if len(varlist) < 1:
            comments.add('v')
            mod.no_variation = 1
        elif mod.man.id and '-' not in imgstr:
            comments.add('i')
            mod.no_specific_image = 1
        # also if there is no description string

    desclist = list()
    for var in mod.descriptions:
        if var and var not in desclist:
            desclist.append(var)
    mod.descriptions = desclist

    # mod: imgstr name number pdir product vars
    ostr = mbmods.add_man_item_table_product_link(pif, mod)
    # mod.vars_link = useful.fmt.link(f'/id/{mod.mod_id}/vars/?edt=1', useful.sym.link('gray'))
    return ostr


def render_lineup_year_sections(pif, mainsec, secs, xsecs, large=False, multi=False):
    lsec = render.Section(section=mainsec)
    unroll = pif.form.get_bool('unroll')
    year = mainsec.year
    # region = mainsec.region
    lsec.range = []
    img = pif.ren.img.format([f'{year}s'])
    if img:
        lsec.name += f'<br>{img}'
    if large:
        lsec.columns = 1
    if secs:
        for sec in secs:
            # copy more stuff here
            lran = render.Range(entry=[
                render_lineup_model(pif, x, pif.ren.foot_icons, unroll=unroll, large=large)
                for x in sec.mods if not multi or len(x['cvarlist']) > 1],
                name=sec.name,
                id=sec.id,
                note=sec.note,
                graphics=pif.ren.img.format_optional([f"{sec.img_format[:5]}s{sec.display_order:02}".lower()]))
            lsec.range.append(lran)
    else:
        lsec.range = [render.Range(entry=[
            render_lineup_model(pif, x, pif.ren.foot_icons, unroll=unroll, large=large)
            for x in mainsec.mods if not multi or len(x['cvarlist']) > 1],
            id=mainsec.id,
            note=mainsec.note)]

    def sec_name(sec):
        if not pif.is_allowed('a'):  # pragma: no cover
            return useful.fmt.hidden(sec.name, sec.is_hidden)
        return ' '.join([
            useful.fmt.hidden(sec.name, sec.is_hidden),
            useful.fmt.link(useful.fmt.editor_link('section', page_id=sec.page_id, id=sec.id),
                            useful.sym.edit(color='gray')),
            useful.fmt.link(
                useful.fmt.editor_link('lineup_model', page_id=pif.page_id, region=sec.id, add=1),
                useful.sym.square_plus('gray'))])

    sections = [lsec] + [render.Section(
        name=sec_name(x),  # this should be in Range but for some reason that has stopped working
        range=[render.Range(
            entry=[render_lineup_model(pif, y, pif.ren.foot_icons, unroll=unroll, large=large) for y in x.mods],
            id='X', note=x.note)], columns=x.columns) for x in xsecs]
    llineup = render.Matrix(id='year', section=sections)

    if large:
        llineup.header = f'<form action="/mass/lineup_desc/" method="post">\n{pif.create_token()}\n'
        llineup.footer = f'{pif.form.put_button_input()}</form>\n'
    return llineup


def render_lineup_year(pif, mainsec, secs, xsecs, large=False):
    # unroll = pif.form.get_bool('unroll')
    footer = ''
    year = mainsec.year
    # region = mainsec.region
    llineup = render_lineup_year_sections(pif, mainsec, secs, xsecs, large=large, multi=pif.form.get_bool('multi'))
    footer += '<div style="padding: 12px;">'
    if year > mainsec.first_year:
        footer += useful.fmt.button("previous_year", f"/year/{year - 1}/{pif.form.get_stru('region')}/")
    if year < mainsec.last_year:
        footer += useful.fmt.button("following_year", f"/year/{year + 1}/{pif.form.get_stru('region')}/")
    footer += '</div>'
    pif.ren.set_footer(footer)
    pif.ren.bamcamark = mbdata.bamcamark(year)
    return pif.ren.format_template('simplix.html', matrix=llineup.prep(),
                                   large=large, unroll=pif.form.get_bool('unroll'))


def render_lineup_text(pif, mainsec, secs, xsecs):
    output = []
    for sec in [mainsec] + secs + xsecs:
        output.append(sec.name)
        for mod in sec.mods:
            for cvar in mod.cvarlist or [{'desc': ''}]:
                output.append(f"{mod.displayed_id:4} {mod.mod_id:<8}  {mod.name:<40}  {cvar['desc']}")
        output.append('')
    return '\n'.join(output) + '\n'


def render_lineup_checklist(pif, mainsec, secs, xsecs):
    entries = []
    for sec in [mainsec] + secs + xsecs:
        entries.append(dict(name=sec.name))
        for mod in sec.mods:
            for cvar in mod.cvarlist or [{'desc': ''}]:
                entries.append(dict(number=mod.displayed_id, mod_id=mod.mod_id, name=mod.name,
                                    desc=cvar['desc'], x=useful.sym.square(hollow=True)))

    cols = ['x', 'number', 'mod_id', 'name', 'desc']
    titles = ['', '#', 'Model ID', 'Name', 'Description']
    lsection = render.Section(
        colist=cols, headers=dict(zip(cols, titles)),
        range=[render.Range(entry=entries)])
    llistix = render.Listix(section=[lsection])
    return pif.ren.format_template('simplix.html', listix=llistix)


def render_lineup_csv(pif, mainsec, secs, xsecs):
    out_file = sys.stdout
    field_names = ["Number", "Model ID", "Name", "Description"]
    writer = csv.DictWriter(out_file, fieldnames=field_names)
    writer.writeheader()
    for sec in [mainsec] + secs + xsecs:
        writer.writerow(dict(zip(field_names, ['section', sec.name, '', ''])))
        for mod in sec.mods:
            for cvar in mod.cvarlist or [{'desc': ''}]:
                writer.writerow(dict(zip(field_names, [mod.number, mod.mod_id, mod.name, cvar['desc']])))
    return ''


def render_lineup_json(pif, mainsec, secs, xsecs):
    # sec_keys = ['year', 'id', 'category', 'name', 'note', 'range']
    # ran_keys = ['id', 'category', 'name', 'note']
    # mod_keys = ['displayed_id', 'made', 'mod_id', 'name']
    # var_keys = ['desc', 'vars']

    mainsec.range = []
    if secs:
        mainsec.range = secs
    mainsec.range += xsecs
    sec = pif.dbh.make_sec_item(mainsec)
    sec.range = []
    sec.year = mainsec.year
    for mran in mainsec.range:
        ran = pif.dbh.make_sec_item(mran)
        ran.model = []
        for mmod in mran.mods:
            mod = pif.dbh.make_line_item(mmod)
            mod.displayed_id = mmod.displayed_id
            # mod.made = mmod.made
            if mmod.cvarlist:
                for mvar in mmod.cvarlist:
                    mod.var = pif.dbh.make_var_item(mvar)
            ran.model.append(mod)
        sec.range.append({
            'id': sec.id,
            'category': sec.category,
            'name': sec.name,
            'note': sec.note,
            'model': [{
                'displayed_id': x.displayed_id,
                # 'made': x.made,
                'mod_id': x.mod_id,
                'name': x.name,
            } for x in ran.model]
        })
    llineup = {'section': [{
        'year': sec.year,
        'id': sec.id,
        'category': sec.category,
        'name': sec.name,
        'note': sec.note,
        'range': sec.range,
    }]}
    return json.dumps(llineup)


def year_lineup_main(pif, listtype, year, region):
    pif.ren.add_tail('icons')
    section_types = pif.form.get_list('lty')

    if not section_types or section_types == ['all']:
        section_types = dict(mbdata.lineup_types).keys()

    pif.ren.hierarchy_append(
        f'/year/{year}/{region}/?lty=all',
        f'{year} {mbdata.Region.get(region, "")}')
    pif.ren.set_button_comment(pif, keys={'yr': 'year', 'rg': 'region'})

    mainsec, secs, xsecs = create_lineup_sections(pif, year, region, section_types, fdebug=pif.form.get_bool('verbose'))

    # now that we have our sections calculated, format them.
    if listtype == mbdata.ListType.CSV.value:
        return render_lineup_csv(pif, mainsec, secs, xsecs)
    elif listtype == mbdata.ListType.JSON.value:
        return render_lineup_json(pif, mainsec, secs, xsecs)
    elif listtype == mbdata.ListType.TEXT.value:
        return render_lineup_text(pif, mainsec, secs, xsecs)
    elif listtype == mbdata.ListType.CHECKLIST.value:
        return render_lineup_checklist(pif, mainsec, secs, xsecs)
    # normal and/or large
    return render_lineup_year(pif, mainsec, secs, xsecs,
                              large=(listtype == mbdata.ListType.LARGE.value))


# --------- prodpics --------------------------------


def run_product_pics(pif, region):
    syear = f"year.{pif.form.get_str('syear', '0000')}"
    eyear = f"year.{pif.form.get_str('eyear', '9999')}"
    pages = [x for x in pif.dbh.fetch_page_years() if x['page_info.id'] >= syear and x['page_info.id'] <= eyear]
    pages = {x['page_info.id']: x for x in pages}
    gather_rank_pages(pif, pages, region)
    region_list = mbdata.Region.tree(region)

    llineup = render.Matrix(id=pif.page_id)
    lsec = render.Section(columns=1, id='lineup')
    # hdr = ""

    for page in sorted(pages.keys()):
        lmodlist = pif.dbh.make_line_items(pif.dbh.fetch_simple_lineup_models(page[5:], region))
        lmodlist = [x for x in lmodlist if x.region[0] in region_list]
        lmoddict = {x.number: x for x in lmodlist}
        min_num = 1
        max_num = pages[page]['max_lineup_number']
        if pif.form.get_str('num'):
            min_num = pif.form.get_int('num')
        if pif.form.get_str('enum'):
            max_num = pif.form.get_int('enum')
        lsec.columns = max(lsec.columns, max_num + 1)
        lran = render.Range(id=pages[page]['page_info.id'])
        ent = render.Entry(
            text=f'<a href="?year={page[5:]}&region={region}&lty=all&submit=1">{page[5:]}</a>', display_id='1')
        lran.entry.append(ent)
        for mnum in range(min_num, max_num + 1):
            ifmt, pdir = get_product_image(pages[page], mnum)  # this isnt working - no section
            spdir = config.ImgDir.get_short(pdir, pdir)
            lmod = lmoddict.get(mnum, {})
            if not lmod:
                continue
            lmod_id = lmod.mod_id
            lpic_id = pic_id = ''
            lreg = pif.form.get_stru('region')
            if pic_id:
                lpic_id = pic_id = pic_id.replace('W', lreg).replace('w', lreg.lower())
                product_image_path, product_image_file = pif.ren.img.find_file(
                    pic_id, suffix='jpg', pdir=pdir, largest='l')
            elif ifmt:
                lpic_id = ifmt.replace('w', lreg.lower()) % mnum
                product_image_path, product_image_file = pif.ren.img.find_file(
                    [lpic_id], suffix='jpg', pdir=pdir, largest='l')
            else:
                lpic_id = ''
                product_image_path, product_image_file = '', ''
                pic_id = None
            if not lmod or lmod.not_made:
                pic_id = None
            halfstar = lmod and lmod.multi_vars
            lnk = f"/id/{lmod_id}/?dir={spdir}&pic={lpic_id}&ref={page}&sub=&id="
            istar = '&nbsp;' if not lmod else imglib.format_image_star(
                pif, product_image_path, product_image_file, pic_id, halfstar)
            title = f"{mnum}: {lmod.name}"
            ent = render.Entry(
                text=useful.fmt.link(lnk, istar, also={'title': title}),
                display_id=str(int(mnum % 10 == 0 or page[-1] == '0'))
                # style='bl' if not mnum % 10 or page[-1] == '0' else 'yl' if mnum % 10 == 5 or page[-1] == '5' el 'wt'
            )
            lran.entry.append(ent)
        lsec.range.append(lran)

    llineup.section.append(lsec)
    return llineup


def gather_rank_pages(pif, pages, region):
    # all this is to grab pic_dir and img_format from section.  that's it.
    region_list = mbdata.Region.tree(region)
    sections = [pif.dbh.make_sec_item(x) for x in pif.dbh.fetch_sections_for_page_like('year.%')
                if x['id'][0] in region_list]
    sections.sort(key=lambda x: x.start, reverse=True)
    for rg in region_list:
        for page in pages:
            pages[page].setdefault('section', list())
            for section in sections:
                if section.id.startswith(rg) and section.page_id == page:
                    pages[page]['section'].append(section)
    # now each page should have the right sections and in the right order
    # the first section found where start < num is the right one
    # though really we only care about the first one


def get_product_image(page, mnum):
    if page:
        if page['section']:
            section = page['section'][0]
            # useful.msg.comment('get_product_image section', section['page_id'], section['id'])
            return section.link_format, page['page_info.pic_dir']
        # useful.msg.comment('get_product_image no section')
    # else:
        # useful.msg.comment('get_product_image no page')
    return 'xxx%02d', 'unknown'


def product_pic_lineup_main(pif):
    pif.ren.styles.append('prodpic')
    pif.ren.title = f"{mbdata.Region.get(pif.form.get_str('region'), 'Matchbox')} Lineup"
    llineup = run_product_pics(pif, pif.form.get_str('region').upper())
    return pif.ren.format_template('simplix.html', matrix=llineup.prep())


# --------- by ranks --------------------------------


def generate_rank_lineup(pif, rank, region, syear, eyear):
    # verbose = pif.ren.verbose
    regionlist = mbdata.Region.tree(region) + ['']
    lmodlist = pif.dbh.make_line_items(pif.dbh.fetch_lineup_models_by_rank(rank, syear, eyear))
    lmodlist.sort(key=lambda x: x.year)
    years = dict()
    for mod in lmodlist:
        year = int(mod.year)
        if mod.region in regionlist:
            years.setdefault(year, list())
            years[year].append(mod)

    for year in sorted(years.keys()):
        yield set_vars(years[year], years[year][0], regionlist, f'year.{year}')


def run_ranks(pif, mnum, region, syear, eyear):
    if not mnum:
        raise useful.SimpleError('Lineup number must be a number from 1 to 125.  Please back up and try again.', status=406)
    pif.ren.comment('lineup.run_ranks', mnum, region, syear, eyear)

    pages = {x['page_info.id']: x for x in pif.dbh.fetch_page_years()}
    gather_rank_pages(pif, pages, region)

    lmodlist = generate_rank_lineup(pif, mnum, region, syear, eyear)

    llineup = render.Matrix(id=pif.page_id)
    sect = pif.dbh.make_sec_item(dict(columns=5, flags=0, id='lineup'))
    lsec = render.Section(columns=5, id='lineup')
    # hdr = f"Number {mnum}"

    lran = render.Range(id='range')
    for mod in lmodlist:
        if mod:
            ifmt, pdir = get_product_image(pages.get(mod.page_id, {}), mnum)
            mod.image_format = sect.img_format = ifmt
            mod.disp_format = '%s.'
            mod.pdir = pdir
            mod.anchor = f'{mod.number}'
            mod = calc_lineup_model(pif, sect, mod.year, region, mod)
            mod.displayed_id = str(mod.year)
            ent = render_lineup_model(pif, mod, pif.ren.foot_icons)
            if mod.year == mod.man.first_year:
                ent.class_name += ' newcasting'
            lran.entry.append(ent)
        else:
            lran.entry.append(render.Entry())
    lsec.range.append(lran)

    llineup.section.append(lsec)
    pif.ren.set_button_comment(pif, keys={'yr': 'year', 'rg': 'region'})
    return llineup


def rank_lineup_main(pif):
    pif.ren.hierarchy_append(
        '/year/rank/%s/?n=1&region=%s&syear=%s&eyear=%s&lty=all' % (
            pif.form.get_str('num'), pif.form.get_str('region'), pif.form.get_str('syear'), pif.form.get_str('eyear')),
        f"{mbdata.Region.get(pif.form.get_str('region'), '')} #{pif.form.get_int('num')}")
    pif.ren.title = f'Matchbox Number {pif.form.get_int('num')}'
    llineup = run_ranks(pif, pif.form.get_int('num'), pif.form.get_str('region', 'U').upper(),
                        pif.form.get_str('syear', '1953'), pif.form.get_str('eyear', '2024'))
    return pif.ren.format_template('simplix.html', matrix=llineup.prep(),
                                   large=False, unroll=pif.form.get_bool('unroll'))


# --------- select lineup ---------------------------

def select_lineup(pif, region, year):
    ypc = 20
    lran = render.Range()
    lsec = render.Section(range=[lran])
    llineup = render.Matrix(section=[lsec], header='<form>\n', footer='</form>')
    years = pif.dbh.fetch_lineup_years()
    while years:
        lines = pif.form.put_radio('year', [(x['year'], x['year']) for x in years[:ypc]], checked=year, sep='<br>\n')
        lran.entry.append(render.Entry(text=lines))
        years = years[ypc:]
    lran.entry.append(
        render.Entry(
            text=pif.form.put_radio(
                'region', [(x, mbdata.Region[x].value)
                           for x in mbdata.Region.regionlist()[1:]], checked=region, sep='<br>\n') +
            '<p>List type: ' + pif.form.put_select('listtype', [
                ("", "Normal"), ("txt", "Text"), ("ckl", "Checklist"), ("csv", "CSV"), ("jsn", "JSON"),
                ("lrg", "Large"), ("myr", "Multi-Year")])))
    lran.entry.append(render.Entry(
        text=pif.form.put_checkbox(
            'lty', mbdata.lineup_types, checked=[x[0] for x in mbdata.lineup_types], sep='<br>\n') +
        f'<p>{pif.form.put_button_input()}'))
    lsec.columns = len(lran.entry)
    return pif.ren.format_template('simplix.html', matrix=llineup.prep())


# --------- multiyear lineup ------------------------


def run_multi_file(pif, year, region, nyears):
    year = useful.correct_year(year)
    nyears = 5
    # as yet not rewritten
    pages = pif.dbh.fetch_pages('id in (' + ','.join([f"'year.{x}'" for x in range(year, year + nyears)]) + ')')

    # modlistlist = []
    max_mods = 0
    y = year
    nyears = len(pages)
    for page in pages:
        yregion = mbdata.correct_region(region, y)
        page['year'] = str(y)
        reg, mainsec, _, _ = get_lineup_sections(pif, y, yregion, ['man'])
        page['region'] = reg
        page['sec'] = mainsec
        page['img_format'] = mainsec.img_format
        mods = pif.dbh.fetch_lineup_models(y, reg)
        page['mods'] = create_lineup(pif, mods, y, mainsec)
        max_mods = max(max_mods, len(page['mods']))
        y += 1

    llineup = render.Matrix(id=pif.page_id)
    mainsec = pages[0]['sec']
    lsec = render.Section(columns=nyears, id='lineup')
    # hdr = lsec['name']

    lran = render.Range(id='range')
    pif.ren.comment("run_file: range", lran)
    for inum in range(max_mods):
        for iyr in range(nyears):
            pdir = pages[iyr]['pic_dir']
            if pages[iyr]['mods']:
                mod = pages[iyr]['mods'].pop(0)
                # mod.disp_format = lsec.get('disp_format', '')
                mod.shown_id = mod.number
                mod.image_format = pages[iyr]['img_format']
                mod.pdir = pdir
                mod.anchor = f'{mod.number}'
                # mod.region = region
                mod = calc_lineup_model(pif, pages[iyr]['sec'], year + iyr, region, mod)
                mod.display_id = mod.style_id
                if mod.man.id and year + iyr == int(mod.man.first_year):
                    mod.class_name = 'newcasting'
                mod.displayed_id += f' ({year + iyr})'
                lran.entry.append(render_lineup_model(pif, mod, pif.ren.foot_icons))
            else:
                lran.entry.append(render.Entry())
    lsec.range.append(lran)

    llineup.section.append(lsec)
    pif.ren.set_button_comment(pif, keys={'yr': 'year', 'rg': 'region'})
    return llineup


def render_multiyear(pif, nyears=5):
    region = pif.form.get_stru('region')
    year = pif.form.get_str('year')
    pif.ren.hierarchy_append(f'/year/{year}/{region}/?lty=all', f"{year} {mbdata.Region.get(region)}")
    pif.ren.title = f'Matchbox {year}-{int(year) + nyears - 1}'
    llineup = run_multi_file(pif, year, region, nyears)
    return pif.ren.format_template('simplix.html', matrix=llineup.prep(), large=False,
                                   unroll=pif.form.get_bool('unroll'))


# --------- remember the main -----------------------


@basics.cgi_page
def cgi_main(pif):
    return main(pif, year=pif.form.get_str('year'), region=pif.form.get_str('region'))


def main(pif, year='', region=''):
    listtype = pif.form.get_str('listtype')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/year/', 'Annual Lineup')

    if year and not year.isdigit():
        raise useful.SimpleError('Year is incorrect.  It must be a number.', status=406)
    if region and not mbdata.Region.has(region):
        raise useful.SimpleError('Region not recognized.', status=406)

    if pif.form.has('prodpic'):
        return product_pic_lineup_main(pif)
    elif pif.form.get_int('byrank'):
        pif.ren.set_content_type(mbdata.ListType.get_mime_type(listtype))
        return rank_lineup_main(pif)
    elif year:
        if listtype == mbdata.ListType.CSV.value:
            pif.ren.filename = f'mb{year}.csv'
        pif.ren.set_content_type(mbdata.ListType.get_mime_type(listtype))
        if listtype == mbdata.ListType.MULTIYEAR.value:
            return render_multiyear(pif)
        return year_lineup_main(pif, listtype, year, region or 'U')
    pif.ren.title = 'Select Lineup'
    return select_lineup(pif, region.upper() or 'U', year or '0')


# --------- command line stuff ----------------------


def yearlist(pif):
    for year in range(1953, 2018):
        rl = set()
        for reg in mbdata.Region.regionlist()[1:]:
            rl.add(mbdata.correct_region(reg, year))
        print(year, rl)


def cklup(pif):
    mainsec, secs, xsecs = create_lineup_sections(
        pif, pif.form.get_str('year', '1966'), pif.form.get_str('region', 'W'), dict(mbdata.lineup_types).keys())

    for sec in [mainsec] + secs:
        print(sec['id'])
        for mod in sec.get('mods', []):
            print(' ', mod['number'], mod['display_order'], mod['name'])
            for vard in mod['cvarlist']:
                print('    ', vard['desc'])

    for sec in xsecs:
        print(sec['id'])
        for mod in sec['mods']:
            print('   ', mod['number'], mod['display_order'], mod['name'])


def year_lineup(pif, year, region):
    section_types = dict(mbdata.lineup_types).keys()
    mainsec, secs, xsecs = create_lineup_sections(pif, year, region, section_types, fdebug=False)
    # llineup = {'id': 'year', 'section': [], 'name': '', 'tail': []}
    print(render_lineup_text(pif, mainsec, secs, xsecs))


def clone_lineup(pif, year, old_region, new_region=''):
    old_region = old_region.upper()
    new_region = new_region.upper()
    for mod in pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_models_bare(year, old_region)):
        if old_region != new_region and new_region:
            del mod['id']
            mod['base_id'] = mod['base_id'].replace(old_region, new_region)
            mod['sub_id'] = mod['sub_id'].replace(old_region.lower(), new_region.lower())
            mod['region'] = new_region
            pif.dbh.insert_lineup_model(mod)
        print(mod)


def rank_lineup(pif, number, region, syear, eyear):
    llineup = run_ranks(pif, number, region.upper(), syear, eyear)
    print(render_lineup_text(pif, llineup['section'][0], llineup['section'][1:], []))


def list_lineups(pif):
    section_types = ['man']  # dict(mbdata.lineup_types).keys()
    regionlist = [x for x in mbdata.Region.regionlist() if x != 'W']
    limits = pif.dbh.fetch_lineup_limits()
    first_year = int(limits['min(year)'])
    last_year = int(limits['max(year)'])
    for year in range(first_year, last_year + 1):
        regions = sorted(set([mbdata.correct_region(x, year) for x in regionlist]))
        if not regions:
            regions = ['R', 'U']
        for region in regions:
            mainsec, secs, xsecs = create_lineup_sections(pif, year, region, section_types)
            render_lineup_year_sections(pif, mainsec, secs, xsecs)
    print()


def generate_promos(pif, year):
    lineup_page_id = f'year.{year}'
    vars = pif.dbh.fetch_variations_by_date(year, wildcard=True)
    for var in vars:
        if set(['TF', 'PR']) & set(var['variation.category'].split(' ')):
            nvs = {
                'mod_id': var['variation.mod_id'],
                'var_id': var['variation.var'],
                'ref_id': lineup_page_id,
                'sec_id': 'X17',
                'ran_id': '',
                'category': 'PR',
            }
            print(nvs)
            print(pif.dbh.write('variation_select', values=nvs, newonly=True, tag='WriteVarSel'))
    print()
    vslist = sorted(pif.dbh.fetch_variation_selects_by_ref(ref_id=lineup_page_id, sec_id='X17'),
                    key=lambda x: x['variation.date'])
    for number, vs in enumerate(vslist, start=1):
        lm = {
            'base_id': f'{year}X17{number:02}',
            'mod_id': vs['base_id.id'],
            'number': number,
            'sub_id': '',
            'display_order': number,
            'flags': 0,
            'style_id': 'lg',
            'region': 'X.17',
            'year': year,
            'page_id': lineup_page_id,
            'name': vs['base_id.rawname'].replace(';', ' '),
        }
        nvs = {
            'id': vs.get('variation_select.id'),
            'mod_id': vs['base_id.id'],
            'var_id': vs['variation.var'],
            'ref_id': lineup_page_id,
            'sec_id': 'X17',
            'ran_id': number,
            'category': 'PR',
        }
        print(vs['variation.date'])
        print(lm)
        print(pif.dbh.insert_lineup_model(lm))
        print(nvs)
        print(pif.dbh.update_variation_select(nvs))


def generate_lineup(pif, ref_id):
    vslist = sorted(pif.dbh.fetch_variation_selects_by_ref(ref_id=ref_id), key=lambda x: x['variation.date'])
    if ref_id.startswith('year.'):
        print('#number|mod_id|style|name')
        for vs in vslist:
            # print(vs.mod_id, 'gy'), vs.base_id.rawname
            print(f"{vs['variation.note']}|{vs['variation_select.mod_id']}|gy|{vs['base_id.rawname']}")
    elif ref_id.startswith('matrix.'):
        print('#section_id|display_order|page_id|range_id|mod_id|name')
        for ind, vs in enumerate(vslist, start=1):
            print(f"{vs['variation_select.sec_id']}|{ind}|{ref_id}|{ind}|"
                  f"{vs['variation_select.mod_id']}|{vs['base_id.rawname']}")
    else:
        print("don't understand", ref_id, "yet")


# def check_lineup(pif, *args):
#     def do_lup(pif, year, region):
#         lup = run_file(pif, region, str(year))
#         totals['i'] += lup['var_info']['i']
#         totals['p'] += lup['var_info']['p']
#         print('%d  %s  %3d  %3d' % (year, region, lup['var_info']['i'], lup['var_info']['p']))
#
#     totals = {'i': 0, 'p': 0}
#
#     st = 1953
#     en = 2018
#     if args:
#         st = int(args[0])
#         if len(args) > 1:
#             en = int(args[1])
#         else:
#             en = st
#     for year in range(st, en + 1):
#         pif.page_id = 'year.%d' % year
#         lup = do_lup(pif, year, 'U')
#         if year >= 1982:
#             lup = do_lup(pif, year, 'R')
#         if year in (1999, 2000, 2001):
#             lup = do_lup(pif, year, 'D')
#         if year in (2000, 2001):
#             lup = do_lup(pif, year, 'B')
#             lup = do_lup(pif, year, 'A')
#         if year >= 2008 and year <= 2011:
#             lup = do_lup(pif, year, 'L')
#     print('        %4d %4d' % (totals['i'], totals['p']))


def show_sections(pif):
    secs = pif.dbh.depref('section', pif.dbh.fetch_sections(where='page_id like "year.%" and id like "X.%"'))
    sec_ids = set()
    pages = {}
    for sec in secs:
        sec['showflag'] = '-' if sec['flags'] & 1 else 'X'
        sec_ids.add(sec['id'][2:])
        pages.setdefault(sec['page_id'][5:], dict())
        pages[sec['page_id'][5:]][sec['id'][2:]] = sec
    sec_ids = sorted(sec_ids)

    def hdr():
        print('page |', ' | '.join(sec_ids), '|')

    hdr()
    print('-----+' + len(sec_ids) * '----+')
    for page_id in sorted(pages):
        if not (int(page_id) % 40):
            hdr()
        print(page_id, '|', ' | '.join(
            [pages[page_id].get(sec_id, {}).get('showflag', ' ') + ' ' for sec_id in sec_ids]) + ' |')


def lineup_pics(pif, *args):
    missing = 'm' in args
    pic_dirs = {x['id']: x['pic_dir'] or '' for x in pif.dbh.fetch_pages(where="id like 'year.%'")}
    years = useful.expand_number_list([x for x in args if x.replace('-', '').isdigit()])
    regions = [x for x in args if not x.isdigit() and x.isupper()]
    if not years:
        lim = pif.dbh.fetch_lineup_limits()
        years = range(int(lim['min(year)']), int(lim['max(year)']) + 1)
    if not regions:
        regions = mbdata.Region.regionlist()
    for yr in years:
        pdir = pic_dirs[f'year.{yr}']
        found = {}
        lml = pif.dbh.make_line_items(pif.dbh.fetch_simple_lineup_models(year=yr))
        for lm in lml:
            reg = lm.region
            if reg in regions:
                found.setdefault(reg, list())
                fn = f"{pdir}/m_{lm.base_id.replace('W', reg).lower()}.jpg"
                if (lm.not_made or os.path.exists(fn)) and not missing:
                    found[reg].append(lm.number)
                elif not (lm.not_made or os.path.exists(fn)) and missing:
                    found[reg].append(lm.number)
        for reg in sorted(found):
            print(yr, reg, ' '.join(useful.collapse_number_list(found[reg])))


def detect_lineup(pif, year):
    for vs in pif.dbh.fetch_variation_selects(ref_id=f'year.{year}'):
        # 1|MB1227  |1|2020 Honda E
        casting = pif.dbh.fetch_casting(vs['mod_id'])
        casting = pif.dbh.make_man_item(casting)
        var = pif.dbh.fetch_variation_bare(vs['mod_id'], vs['var_id'])[0]
        print(f"{var['variation.note']}|{vs['mod_id']}|1|{casting.name}")


def import_series(pif, matrix_page, matrix_section, year, lineup_section):
    for mm in pif.dbh.fetch_matrix_models(page_id=matrix_page, section=matrix_section):
        values = {
            'base_id': f'{year}{lineup_section.replace(".", "")}{mm["range_id"]}',
            'mod_id': mm["mod_id"],
            'sub_id': '',
            'number': mm["range_id"],
            'display_order': mm["display_order"],
            'flags': 0,
            'style_id': 'lg',
            'region': lineup_section,
            'year': year,
            'page_id': f'year.{year}',
            'name': mm["name"],
            'subname': '',
        }
        print(values)
        if not pif.dbh.fetch_lineup_model(
                where={'year': year, 'number': f'"{mm["range_id"]}"', 'region': f'"{lineup_section}"'}):
            print(pif.dbh.insert_lineup_model(values))
        else:
            print('already')
    for vs in pif.dbh.fetch_variation_selects_for_ref(matrix_page, matrix_section):
        del vs['variation_select.id']
        vs['variation_select.ref_id'] = f'year.{year}'
        vs['variation_select.sec_id'] = lineup_section.replace('.', '')
        print(pif.dbh.update_variation_select(vs))


def set_base_id(pif, year=None):
    secs = {x['page_id'][5:] + x['id']: x['link_format'] for x in pif.dbh.fetch_sections_by_page_type('lineup')
            if not x['id'].startswith('X')}
    for lm in pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_models_bare(year=year)):
        yr = str(lm['year'])
        rg = lm['region'].replace('.', '')
        bid = f"{yr}{rg}{lm['number']:02}".lower() if lm['region'].startswith('X') else secs[f"{yr}{rg}"] % lm['number']
        if lm['base_id'] != bid:
            print(f"# {bid} {lm['base_id']}")
            print(f"update lineup_model set base_id='{bid}' where id={lm['id']};")
            lm['base_id'] = bid
            pif.dbh.update_lineup_model(f"id={lm['id']}", lm)


def display_order_insert(pif, year, region, insert_value):
    for lm in pif.dbh.fetch_lineup_models_bare(year, region):
        if lm['lineup_model.display_order'] >= int(insert_value):
            pif.dbh.update_lineup_model_values(
                f"id={lm['lineup_model.id']}", {'display_order': lm['lineup_model.display_order'] + 1}, verbose=1)


cmds = [
    ('s', year_lineup, "show: year region [number]"),
    ('c', clone_lineup, "clone: year old_region new_region"),
    ('r', rank_lineup, "ranks: number region syear eyear"),
    ('l', list_lineups, "list lineups"),
    ('g', generate_lineup, "generate lineup"),
    ('gp', generate_promos, "generate promos: year"),
    ('dl', detect_lineup, "detect lineup: year"),
    # ('x', check_lineup, "check lineup"),
    ('s', show_sections, "show sections"),
    ('pic', lineup_pics, "pics"),
    ('is', import_series, "import series: matrix_page matrix_section year lineup_section"),
    ('sb', set_base_id, "set base id"),
    ('doi', display_order_insert, "display order insert: year region display_order_value"),
]


# --------- -----------------------------------------


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list(cmds=cmds, page_id='editor', dbedit='')
