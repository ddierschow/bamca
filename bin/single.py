#!/usr/local/bin/python

import os

import basics
import config
import imglib
import mbdata
import mbmods
import render
import useful

# http://www.bamca.org/id/MB895/?dir=pic/prod/mworld&pic=2017u079&ref=year.2017&sub=67
# fun fact: MB128 has the most different values for "manufacture" (6).


def make_compares(pif, mod_id, relateds):
    ret = []
    for x in relateds:
        if x['casting_related.section_id'] in ['sf', 'rw', 'tr']:
            lnk = useful.fmt.link(f"/compare/#{x['casting_related.compare_id']}", 'Comparisons for this model')
            if lnk not in ret:
                ret.append(lnk)
    return ret


def make_relateds(pif, mod_id, relateds):

    def prep_related(related):
        mod_id = related['casting_related.related_id']
        name = related['base_id.rawname'].replace(';', ' ')
        descs = [x for x in related.get('casting_related.description', '').split(';') if x]
        img = useful.fmt.link(f'/id/{mod_id}/', pif.ren.img.format_required(
            [mod_id] + [x[8:] for x in descs if x.startswith('same as ')],
            made=not (related['base_id.flags'] & config.Flag.MODEL_NOT_MADE),
            pdir=config.ImgDir.MAN.rel, largest=mbdata.ImgSiz.SMALL.value))
        return {'id': mod_id, 'img': img, 'name': name, 'descs': descs}

    return [prep_related(x) for x in relateds
            if x['casting_related.section_id'] == 'single' and x['casting_related.related_id'] != mod_id]


def show_single_link(pif, href, names):
    title = names if isinstance(names, str) else ' - '.join([x for x in names if x])
    return useful.fmt.link(href, mbdata.angle_re.sub('', title))


def reduce_variations(pif, mod_id, vars):
    '''Reduce all relevant vars to a list.
    Each entry has 0) list of var ids; 1) a picture; 2) a description.'''
    vard = {}
    for var in vars:
        if var['v.var']:
            vtd = var['v.text_description']
            vard.setdefault(vtd, [list(), list()])  # eek
            vard[vtd][0].append(var['v.var'])
            vard[vtd][1].append(var['v.picture_id'] if var['v.picture_id'] else var['v.var'])
    return sorted([[
        sorted(vard[vtd][0]),
        pif.ren.img.find_path(
            mod_id, nobase=True, vars=vard[vtd][1], prefix=mbdata.ImgSiz.SMALL.value, pdir=config.ImgDir.MAN.rel),
        vtd] for vtd in vard])


def show_external_links(pif, x_links):

    def ll_link(x, pfx):
        if x[f'{pfx}.flags'] & config.Flag.LINK_LINE_RAW_HTML:  # example: 10352
            return x[f'{pfx}.url'].replace('{}', x[f'{pfx}.name'])
        return useful.fmt.link(x[f'{pfx}.url'], x[f'{pfx}.name'])

    return [f"{ll_link(x, 'l1')} at {ll_link(x, 'l2')}" if x['l1.associated_link'] else ll_link(x, 'l1') for x in x_links]


def show_series_appearances(pif, matrixes, relateds):
    # order by year?
    # group series where necessary
    # on collectors series / mvp add number?

    matrixes.sort(key=lambda x: (x.page_info.description, x.section.name))
    dedup_mat = {}
    appears = []

    for appear in matrixes:
        appear.title = ([appear.section.name, appear.page_info.description]
                        if appear.page_info.hide_title
                        else [appear.page_info.title, appear.page_info.description, appear.section.name,
                              f'#{int(appear.range_id) if isinstance(appear.range_id, str) and appear.range_id.isdigit() else
                                  appear.range_id}'])
        if appear.section.group_singles:
            dedup_mat[(appear.page_info.id, appear.section.id)] = appear
        else:
            appears.append(appear)
    appears.extend(dedup_mat.values())
    appears = [show_single_link(pif, f"/series/{appear.page_info.id[7:]}/#{appear.section_id}",
                                appear.title) for appear in appears]

    relateds = [x for x in relateds if x['casting_related.section_id'] == 'pub']
    pubs = [show_single_link(pif, f"/pub/{appear['base_id.id']}/",
                             [appear['base_id.rawname'].replace(';', ' '), appear['base_id.first_year']])
            for appear in relateds]
    return appears + pubs


def show_code2_appearances(pif, mod_id, vscounts):
    return [show_single_link(pif, f"/code2/id/{mod_id}/?cat={x['variation_select.category']}",
                             f"{x['category.name']} ({x['count(*)']} variation{useful.plural(x['count(*)'])})")
            for x in vscounts if x['count(*)'] and x['category.flags'] & config.Flag.MODEL_CODE_2]


def show_pack_appearances(pif, packs):
    # doesn't do pagename properly
    pack_d = {x.id: x for x in packs}
    return [show_single_link(pif, f"/pack/{pack.id}/?page={pack.page_id}",
            [pack.rawname, pack.section.name, mbdata.Region.get(pack.region, 'Worldwide'), pack.first_year])
            for pack_id, pack in sorted(pack_d.items())]


def show_left_bar_content(pif, model, prod, raw_variations):
    # This function holds ALL admin capability for this page.
    ref = prod.ref
    pic = prod.pic
    pdir = prod.pdir
    mod_id = model.id
    mod_lc = model.id.lower()
    lines = []
    if pif.is_allowed('a'):  # pragma: no cover
        lines.extend([
            useful.fmt.link(f'/id/{mod_id}/recalc/', 'Recalculate'),
            useful.fmt.link(f'/editor/casting/?id={mod_id}', 'Casting'),
            useful.fmt.link(f'/mass/vehicle_type?mod_id={mod_id}', 'Vehicle Type'),
            useful.fmt.link(f'{useful.fmt.editor_link("attribute_picture", mod_id=mod_id)}', 'AttrPics'),
            useful.fmt.link(f'/mass/related/?mod_id={mod_id}', 'Relateds'),
            useful.fmt.link(f'/mass/alias/?mod_id={mod_id}', 'Aliases'),
            useful.fmt.link(f'/id/{mod_id}/vars/?edt=1', 'Variations'),
            useful.fmt.link(f'/id/{mod_id}/vedit/', 'Attr Edit'),
            useful.fmt.link(f'/id/{mod_id}/vars/?vdt=1', 'Details'),
            useful.fmt.link(f'/id/{mod_id}/vars/?vds=1', 'Descriptions'),
            useful.fmt.link(f'/mass/var/?mbusa=MBUSA&mod={mod_id}', 'MBUSA'),
            useful.fmt.link(f'/search/var/?ask=1&id={mod_id}', 'Search'),
            useful.fmt.link(f'/id/{mod_lc}/pics/', 'Pics'),
            useful.fmt.link(f'/id/{mod_id}/vars/lrg=1&pic1=1&hc=1&picown=1&ci=1&c1=1&c2=1', 'Creds'),
            useful.fmt.link(f'/id/{mod_id}/links/', 'Links'),
        ])
    if os.path.exists(useful.fil.relpath(config.LibDir.MAN.rel, mod_lc)):
        if pif.is_allowed('v'):  # pragma: no cover
            lines.append(f'<a href="/traverse/?d={useful.fil.relpath(config.LibDir.MAN.rel, mod_lc)}">Library</a> '
                         f' <a href="https://www.google.com/search?q={model.name.replace(" ", "+")}">G</a>')
        if pif.is_allowed('a'):  # pragma: no cover
            lines.append(
                f'<a href="/upload/?d={useful.fil.relpath(config.LibDir.MAN.rel, mod_lc)}&m={mod_lc}">Library Upload</a>')

            til = imglib.get_tilley_file(pif).get(mod_id.lower(), [''])[0]
            url = f"/traverse?mr=1&lty=mss&til=1&credit=DT&p={til}*&d={config.LibDir.MAN.rel}/{mod_id.lower()}"
            lines.append(
                f'<a href="{url}" target="_blank">Tilley List</a> '
                f'<a href="/id/{mod_id}/pics/?t=1">Im</a>')

    ref_link = ''
    if pif.is_allowed('a'):  # pragma: no cover
        prodstar = useful.sym.star('black', hollow=True)
        if ref.startswith('year.'):
            ref_link = useful.fmt.editor_link('lineup_model', year=ref[5:], mod_id=mod_id)
        elif ref.startswith('matrix.'):
            ref_link = useful.fmt.editor_link('matrix_model', page_id=ref, mod_id=mod_id)
        elif ref.startswith('packs.'):
            ref_link = useful.fmt.editor_link('pack_model', pack_id=pif.form.get_str('sec'), mod_id=mod_id)
        if pic:
            lines.append('')
            prodstar = useful.sym.star('white')
            ldir = pdir.replace('pic', 'lib')
            prod = useful.fmt.link(f"/upload/?d={ldir}&n={pic}&c={pic}", useful.sym.upload())
            if prodpic := pif.ren.img.find_path(pic, pdir=pdir, largest="m"):
                x, y = imglib.get_size(prodpic)
                prodpicname = prodpic[prodpic.rfind('/') + 1:]
                prod = (
                    f'{useful.sym.star("yellow" if x > 400 else "black" if x == 400 else "red")}\n{prod}'
                    f' <a href="/imawidget/?act=1&d=./{pdir}&f={prodpicname}&trash=1">{useful.sym.x()}</i></a>')
            else:
                prod = f'{prodstar}\n{prod}'
            if ref_link:
                prod += useful.fmt.link(ref_link, f' {useful.sym.edit()}')
            prod = (
                f'{pic}<br>{prod}'
                f' <a href="/imawidget/?d={pdir}&f=m_{pic}.jpg">{useful.sym.paintbrush()}</a>')
            lines.append(prod)
        lines.append('')

        var_pics, var_texts, missing_ids = mbmods.show_list_var_pics(pif, mod_id)
        if missing_ids:
            lines.append(f'\n<span class="red">{missing_ids}</span>')
        lines.extend(var_pics)
        lines.append('')

        attrs = pif.dbh.fetch_attributes(mod_id)
        fmt_bad, messages, missing = model.check_mod_description_formatting(pif, attrs)
        lines.append(f'<!-- {str(messages)} {str(missing)} -->')
        lines.append(useful.sym.yesno(not fmt_bad))
        var_cnt, var_counts = var_texts
        lines.append(''.join([
            useful.sym.star(
                'gray' if not model.get_attr(mbdata.AttrInfo.text_fmts()[k]) else 'red' if not v else
                'green' if v == var_cnt else 'yellow', also=f'title="{mbdata.AttrInfo.text_titles()[k]}"', alsoc='smallish')
            for k, v in var_counts.items()]))
        lines.append('')

        for var in sorted([x['v.var'] for x in raw_variations]):
            ln = f'<a href="/id/{mod_id}/{var}/?edt=1">{var}</a> '
            if var:
                ln += ''.join([x.upper() for x in mbdata.ImgSiz.sizes() if os.path.exists(
                    useful.fil.relpath('.', config.ImgDir.VAR.rel, f'{x}_{mod_id}-{var}.jpg').lower())])
                ln += f' <a href="/id/{mod_id}/{var}/?edt=1">{useful.sym.edit()}</a>\n'
                ln += useful.fmt.link(
                    f'/upload/?d={useful.fil.relpath(config.LibDir.MAN.rel, mod_lc)}&'
                    f'm={mod_id}&v={var}&l=1&c={mod_id}+variation+{var}', useful.sym.upload()) + '\n'
                ln += useful.fmt.link(
                    f'/traverse/?g=1&d={useful.fil.relpath(config.LibDir.MAN.rel, mod_lc)}&man={mod_id}&var={var}',
                    useful.sym.folder(color='white')) + '\n'
            lines.append(ln)
        lines.append('')

        for attr in attrs:
            lines.append(attr['attribute.attribute_name'])
    return lines


def make_boxes(pif, mod_id, box_types, mack_nums):
    mod_id = box_types[0]['box_type.mod_id']
    base_box_types = [box['box_type.box_type'][0] for box in box_types]
    # rewrite this.  glob for alternate boxes.  well, maybe.
    entries = [{
        'desc':
            useful.fmt.link('/box/', txt=f'{box_type} style box', args={'mod': mod_id, 'ty': box_type}),
        'img':
            useful.fmt.link(
                '/box/',
                txt=pif.ren.img.format_sized([f'{mod_id}-{box_type}'], pdir=config.ImgDir.BOX.rel, required=True),
                args={'mod': mod_id, 'ty': box_type}),
    } for box_type in sorted(list(set(base_box_types)))]
    return {'title': f'Box Style{useful.plural(entries)}', 'entry': entries, 'columns': 2}


def show_lineup_appearances(pif, appearances):
    if not appearances:
        return {}

    yd = {}
    rs = set()
    for appear in appearances:
        reg = appear.region
        yd.setdefault(appear.year, dict())
        yd[appear.year].setdefault(reg, set())
        yd[appear.year][reg].add(appear.number)
        rs.add(reg[0])
    rl = [x for x in mbdata.Region.regionlist() + ['X'] if x in rs]
    entries = []

    if not yd:
        return {}

    for yr in sorted(yd.keys()):
        entry = {'': f'<b>{yr}</b>'}
        for reg in rl:
            if reg == 'X':
                for yreg in yd[yr]:
                    if yreg.startswith('X'):
                        show_as = useful.sym.check('black')
                        appear = f"{yreg.replace('.', '')}.{sorted(yd[yr][yreg])[0]}"
                        entry[reg] = f'<a href="/year/{yr}/U/?lty=all#{appear}">{show_as}</a>'
                        break
            else:
                entry[reg] = ', '.join([
                    useful.fmt.link(f'/year/{yr}/{reg}/?lty=all#{reg}.{appear}', str(appear))
                    for appear in sorted(yd[yr][reg])]) if yd[yr].get(reg) else '&nbsp;'
        entries.append(entry)

    llistix = render.Listix(
        id='lappear', name='', section=[render.Section(
            id='la', name='', colist=[''] + [x for x in mbdata.Region.regionlist() + ['X'] if x in rs],
            headers=mbdata.Region, range=[render.Range(entry=entries)],
        )], container='single',
    )
    return llistix


def make_plants(pif, mod_id, plants):
    columns = []
    headers = {}
    entry = {}

    for plant in plants:
        flag = ('none', pif.ren.img.find_path('no', art=True),) if plant['manufacture'] == 'no origin' else (
            'unset', '') if plant['manufacture'] == '' else pif.ren.img.show_flag(mbdata.Plant(plant['manufacture']).name)
        url = f"/id/{mod_id}/vars/?manufacture={plant['manufacture'].replace(' ', '+') or 'unset'}"
        columns.append(plant['manufacture'])
        headers[plant['manufacture']] = useful.fmt.link(
            url, useful.fmt.img_src(flag[1], also={'title': plant['manufacture']}) if flag[1] else flag[0])
        entry[plant['manufacture']] = useful.fmt.link(url, str(plant['count']))

    llistix = render.Listix(
        id='lplants', name='',
        section=[render.Section(
            id='la', name='', colist=columns, headers=headers,
            range=[render.Range(entry=[entry])],
        )], container='single',
    )
    llistix.shown = len(plants) > 0
    return llistix


@basics.cgi_page
def cgi_show_single(pif):
    if pif.form.get_bool('random'):
        man_id = pif.dbh.fetch_casting_random()
        raise useful.Redirect(f'/id/{man_id}/')
    return main(pif, pif.form.get_id('id'))


def main(pif, model_id):
    model = pif.dbh.fetch_casting(model_id, extras=True)
    if not model:
        raise useful.SimpleError("That ID wasn't found.", status=404)
    model = pif.dbh.make_man_item(model)
    mod_id = model.id

    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/database/#id', 'By ID')
    pif.ren.hierarchy_append(f'/id/{mod_id}/', mod_id)
    pif.ren.title = f'{model.casting_type} {model.id}: {model.name}'
    pif.get_vehicle_types()

    prod = mbmods.get_product_info(pif)
    lineup_appearances = sorted(pif.dbh.make_line_items(pif.dbh.fetch_casting_lineups(mod_id)), key=lambda x: x.year)
    matrix_appearances = pif.dbh.make_mat_items(pif.dbh.fetch_matrix_appearances(mod_id))
    pack_appearances = sorted(pif.dbh.make_pack_items(pif.dbh.fetch_pack_model_appearances(mod_id)),
                              key=lambda x: x.first_year)
    raw_variations = variations = []
    if prod.ref:
        raw_variations = pif.dbh.fetch_variation_by_select(mod_id, prod.ref, sec_id=prod.sec_list, ran_id=prod.ran)
        variations = reduce_variations(pif, mod_id, raw_variations)

    prod_title = prod.title
    prod_img = pif.ren.img.format_sized(prod.pic, pdir=prod.pdir, largest=mbdata.ImgSiz.MEDIUM.value)
    prod_img_credit = useful.fmt.credit(pif.dbh.fetch_photo_credit(prod.pdir, prod.pic))

    sections_recs = pif.dbh.fetch_sections_for_page_like('year.%')
    sections = {}
    for section in sections_recs:
        if section['columns'] and not section['display_order']:
            sections.setdefault(section['page_id'][5:], [])
            sections[section['page_id'][5:]].append(section)

    prodnames = sorted(set([x.name for x in matrix_appearances + lineup_appearances]))
    model.imgid = [model.id]
    vehicle_types = [mbdata.VehicleType.get_icon(x) for x in model.vehicle_type]
    descs = []
    for s in model.descs:
        if s.startswith('same as '):
            model.imgid.append(s[8:])
        if s in mbdata.casting_arts:
            vehicle_types.append(mbdata.casting_arts[s])
        elif s:
            descs.append(f"<i>{s}</i>")
    model.descs = descs
    model.img = pif.ren.img.format_required(
        model.imgid, made=model.made, pdir=config.ImgDir.MAN.rel,
        largest=mbdata.ImgSiz.MEDIUM.value if prod_img else mbdata.ImgSiz.LARGE.value)
    model_img_credit = pif.dbh.fetch_photo_credit(f'{config.ImgDir.MAN.rel}', model.imgid[0])
    model.credit = useful.fmt.credit(model_img_credit)
    if model.country:
        model.country_flag = pif.ren.img.format_flag(model.country)
        model.country_name = pif.flago[model.country]

    aliases = pif.dbh.fetch_aliases(mod_id, 'mack')
    model.makes = [mbmods.make_make(pif, x) for x in pif.dbh.fetch_casting_makes(mod_id)]
    # move these to left pane
    boxstyles = pif.dbh.fetch_box_type_by_mod(model.id)
    boxes = [make_boxes(pif, mod_id, boxstyles, [x['alias.id'] for x in aliases])] if boxstyles else []
    adds = boxes + mbmods.make_adds(pif, mod_id)
    plants = make_plants(pif, mod_id, pif.dbh.fetch_variation_plant_counts(mod_id))
    relateds = pif.dbh.fetch_casting_relateds(mod_id) + pif.dbh.fetch_casting_relateds(rel_id=mod_id)
    mack_nums = mbmods.get_mack_numbers(pif, mod_id, model.model_type, aliases)
    model.notes = '<br>'.join([x for x in model.notes.split(';') if x] + (['Never released.'] if model.not_made else []))
    base_names = sorted(set([x['base_name'] for x in pif.dbh.fetch_variation_base_names(mod_id) if x['base_name']]))
    vscounts = pif.dbh.fetch_variation_select_counts(mod_id)

    icon_add = {'suffix': 'gif', 'also': {'class': 'centered'}, 'tail': '<p>', 'nopad': True}
    left_bar_icons = [
        pif.ren.img.format_icon(''),  # type_id
        pif.ren.img.format_optional(mod_id, pdir=config.ImgDir.MAN_ICON.rel, prefix='i_', **icon_add)] + [
        pif.ren.img.format_optional(vtype, pdir=config.ImgDir.ICON.rel, **icon_add) for vtype in vehicle_types] + [
        pif.ren.img.format_optional(mod_id, pdir=config.ImgDir.MAN_ICON.rel, prefix='b_', **icon_add) +
        pif.ren.img.format_optional(mod_id, pdir=config.ImgDir.MAN_ICON.rel, prefix='f_', **icon_add)
    ]

    # ------- render ------------------------------------

    pif.ren.set_button_comment(pif, keys={'id': 'id', 'pic': 'pic', 'dir': 'dir', 'ref': 'ref'})
    context = {
        'title': f'{mbdata.ModelType[model.model_type].title} {mod_id}: {model.name}',
        'note': '',
        'type_id': '',
        'icon_id': mod_id,
        'vehicle_type': vehicle_types,
        'rowspan': '4',
        'left_bar_icons': left_bar_icons,
        'left_bar_content': '<br>\n'.join(show_left_bar_content(pif, model, prod, raw_variations)),
        'right_side_image':
            pif.ren.img.format_optional(mod_id, pdir=config.ImgDir.ADD.rel, prefix='v_', also={'class': 'righty'}),
        'model': model,
        'variations': variations,
        'prod_title': ' - '.join([x for x in prod_title if x]),
        'product_image': prod_img,
        'product_img_credit': prod_img_credit,
        'product_pic': prod.pic,
        'mack_nums': mack_nums,
        'appearances': show_lineup_appearances(pif, lineup_appearances),
        'matrixes': show_series_appearances(pif, matrix_appearances, relateds),
        'code2s': show_code2_appearances(pif, mod_id, vscounts),
        'packs': show_pack_appearances(pif, pack_appearances),
        'prodnames': prodnames,
        'show_comparison_link': False,  # pif.dbh.fetch_casting_related_exists(mod_id, model.model_type.lower()),
        'external_links': show_external_links(pif, pif.dbh.fetch_links_single(f'single.{mod_id}')),
        'relateds': make_relateds(pif, mod_id, [x for x in relateds if x['casting_related.section_id'] == 'single']),
        'compares':
            make_compares(pif, mod_id, [x for x in relateds if x['casting_related.section_id'] in ['sf', 'rw', 'tr']]),
        'adds': adds,
        'plants': plants,
        'base_names': base_names,
        'info_cols': useful.count_exist([model.makes, mack_nums, model.scale, model.country, model.first_year]),
        'man_cat': useful.fmt.link(f'/ids/{model.section_id}/#{mod_id}', model.section.name),
        'revised': model.casting_revised,
        # 'group': pif.ren.img.find_path(mod_id, prefix='g', pdir=config.ImgDir.ADD.rel)
    }
    return pif.ren.format_template('single.html', **context)
