#!/usr/local/bin/python

import basics
import config
import mbdata
import mbmods
import render
import useful


def create_section(pif, attribute_type):
    adds = {x[0][0]: x[1] for x in mbdata.model_adds}

    def prep_mod(mod):
        manitem = pif.dbh.make_man_item(mod)
        manitem.img = pif.ren.img.format_required([manitem.id], prefix=mbdata.ImgSiz.TINY, pdir=config.ImgDir.MAN.top)

        eimg = pif.ren.img.find_path(f"{manitem.id}-{mod['attribute_picture.picture_id']}",
                                     prefix=attribute_type, pdir=config.ImgDir.ADD.top)
        img_id = f"{manitem.id.lower()}_{mod['attribute_picture.picture_id']}"
        add = adds.get(mod['attribute_picture.attr_type'], 'Picture')

        ostr = (
            f'<center><h3>{add}</h3>\n<table><tr><td>{pif.ren.img.format_src(eimg)}<br>'
            f'</td></tr></table>{mod["attribute_picture.description"] or ""}<p></center>\n')
        manitem.see = useful.fmt.modal_link(img_id, mod['attribute_picture.description'])
        return manitem, useful.fmt.modal(f'm.{img_id}', ostr)

    mods = pif.dbh.fetch_attribute_pictures_by_type(attribute_type, 'attribute_picture.mod_id')
    ents, modals = ((), ()) if not mods else zip(*[prep_mod(x) for x in mods])
    lsec = render.Section(
        section=pif.dbh.make_sec_item(pif.dbh.fetch_sections(page_id=pif.page_id)[0]),
        range=[render.Range(entry=[render.Entry(data=x) for x in ents])],
        footer='\n'.join(modals)
    )
    return lsec


def errors(pif):
    pif.ren.set_page_extra(pif.ren.modal_js)
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/errors/', 'Error Models')
    pif.ren.set_button_comment(pif)

    lsec = create_section(pif, 'e')

    llineup = render.Matrix(section=[lsec], columns=lsec.columns)
    return pif.ren.format_template('thumbs.html', matrix=llineup.prep())


def prepro(pif):
    pif.ren.set_page_extra(pif.ren.modal_js)
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/prepro', 'Prototype and Preproduction Models')
    pif.ren.set_button_comment(pif)

    lsec = create_section(pif, 'p')

    llineup = render.Matrix(section=[lsec], columns=lsec.columns)
    return pif.ren.format_template('thumbs.html', matrix=llineup.prep())


def code2(pif):
    if pif.form.get_id('mod_id'):
        return code2_model(pif)

    def prep_mod(pif, mod, cat):
        count = mod['count(*)']
        manitem = pif.dbh.make_man_item(mod)
        manitem.img = pif.ren.img.format_required([manitem.id], prefix=mbdata.ImgSiz.TINY, pdir=config.ImgDir.MAN.top)
        manitem.see = useful.fmt.link(
            f'/id/{manitem.id}/code2/', f'{count} Variation{useful.plural(count)}', args={'cat': cat})
        return manitem

    section_id = pif.form.get_str('section')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/code2/', 'Code 2 Models')
    pif.ren.set_button_comment(pif)

    llineup = render.Matrix()
    for sect in pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id=pif.page_id)):
        lsec = render.Section(section=sect, anchor=sect.id)
        if not section_id or section_id == lsec.id:
            if section_id:
                pif.ren.hierarchy_append(f'/code2/{section_id}/', lsec.name)
            mods = pif.dbh.fetch_castings_by_category(sect.page_id, sect.category)
            lsec.range = [render.Range(entry=[render.Entry(data=prep_mod(pif, mod, sect.category)) for mod in mods])]
            llineup.section.append(lsec)

    return pif.ren.format_template('thumbs.html', matrix=llineup.prep())


def code2_model(pif):
    mod_id = pif.form.get_id('mod_id')
    cat_id = pif.form.get_str('cat')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/code2/', 'Code 2 Models')
    pif.ren.set_button_comment(pif)

    manitem = pif.dbh.make_man_item(pif.dbh.fetch_casting(mod_id))
    img = pif.ren.img.format_required(mod_id, largest=mbdata.ImgSiz.MEDIUM, pdir=config.ImgDir.MAN.top)
    header = f'<center>{img}<br><b>{manitem.id}: {manitem.name}</b></center><p>'
    sect = pif.dbh.fetch_section(page_id=pif.page_id, category=cat_id)
    if not sect:
        raise useful.SimpleError('No models found.', status=404)
    lsec = render.Section(section=sect)
    pif.ren.hierarchy_append(f'/code2/{lsec.id}/', lsec.name)
    pif.ren.hierarchy_append(f'/code2/id/{manitem.id}/?cat={cat_id}', manitem.id)
    vars = pif.dbh.make_var_items(pif.dbh.fetch_variation_by_select(mod_id, pif.page_id, '', category=cat_id))

    def prep_mod(varitem):
        varitem.link = f'/id/{varitem.mod_id}/{varitem.var.upper()}/'
        varitem.categories = ''
        varitem.img = pif.ren.img.format_required(varitem.mod_id, prefix=mbdata.ImgSiz.SMALL, nobase=True, vars=varitem.var)
        return varitem

    lsec.range = [render.Range(entry=[render.Entry(data=prep_mod(x)) for x in vars])]
    llineup = render.Matrix(section=[lsec], header=header)
    return pif.ren.format_template('code2.html', matrix=llineup.prep())


# Brazil, Bulgaria, China, England, Hong Kong, Hungary, Japan, Macau, Thailand, no origin, [blank]
def plants(pif):
    if pif.form.get_str('plant'):
        return plant_models(pif)

    def prep_entry(plant):
        code = plant.name if plant.name != '_' else ''
        img = pif.ren.img.format_art(f'flag_{code}') if code else pif.ren.img.format_no_pic()
        return render.Entry(text=useful.fmt.link(f'?plant={code or "unset"}', f'{img}<br>{plant.value}'))

    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/plant/', 'By Manufacturing Plant')
    pif.ren.set_button_comment(pif)

    llineup = render.Matrix(section=[render.Section(columns=3, range=[
        render.Range(id='ix', entry=[prep_entry(x) for x in mbdata.Plant])])])

    return pif.ren.format_template('simplix.html', matrix=llineup.prep())


def plant_models(pif):

    plant_id = pif.form.get_str('plant')
    if plant_id == 'unset':
        plant_id = ''
    pif.ren.title = plant_name = mbdata.Plant.get(plant_id, 'origin not set')
    pif.ren.set_button_comment(pif)
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/plant/', 'By Manufacturing Plant')
    pif.ren.hierarchy_append(f'/plant/{plant_id}/', plant_name)

    def prep_mod(mod):
        manitem = pif.dbh.make_man_item(mod)
        manitem.img = pif.ren.img.format_required([manitem.id], prefix=mbdata.ImgSiz.TINY, pdir=config.ImgDir.MAN.top)
        manitem.see = useful.fmt.link(
            f'/id/{manitem.id}/vars/?manufacture={mbdata.Plant.get(plant_id, "unset")}',
            txt=f'{manitem.count} Variation{useful.plural(manitem.count)}')
        return manitem

    llineup = render.Matrix(
        section=[render.Section(range=[render.Range(entry=[
            render.Entry(data=prep_mod(x)) for x in pif.dbh.fetch_castings_by_plant(plant_name if plant_id else '')])])])
    return pif.ren.format_template('thumbs.html', matrix=llineup.prep())


def custom_create_section(pif, attribute_type):
    adds = {x[0][0]: x[1] for x in mbdata.model_adds}
    credits = {x['photo_credit.name'][2:]: x['photographer.name']
               for x in pif.dbh.fetch_photo_credits(path=config.ImgDir.ADD.rel)
               if x['photo_credit.name'].startswith(attribute_type)}

    def prep_mod(attr_pic):
        mod_id = attr_pic['attribute_picture.mod_id']
        img_id = mod_id.lower() + ('-' + attr_pic['attribute_picture.picture_id'] or '')
        add = adds.get(attr_pic['attribute_picture.attr_type'], 'Picture')
        img = pif.ren.img.find_path(
            img_id, prefix=attr_pic['attribute_picture.attr_type'], pdir=config.ImgDir.ADD.top)
        img_credit = credits.get(img_id, '')
        img_credit = f'<div class="credit">Photo credit: {img_credit}</div>\n' if img_credit else ''
        ostr = f'<center><h3>{add}</h3>\n<table><tr><td>{pif.ren.img.format_src(img)}<br>\n{img_credit}'
        ostr += f'</td></tr></table>{attr_pic["attribute_picture.description"] or ""}<p></center>\n'
        return (useful.fmt.modal_link(img_id, attr_pic['attribute_picture.description']),
                useful.fmt.modal(f'm.{img_id}', ostr))

    mods = pif.dbh.fetch_attribute_pictures_by_type(attribute_type, 'attribute_picture.mod_id')
    modd = {}
    modals = []
    for mod in mods:
        manitem = pif.dbh.make_man_item(mod)
        if manitem.id not in modd:
            modd[manitem.id] = manitem
            modd[manitem.id].see = []
        img, modal = prep_mod(mod)
        modd[manitem.id].see.append(img)
        modals.append(modal)

    for manitem in modd.values():
        manitem.img = pif.ren.img.format_required([manitem.id], prefix=mbdata.ImgSiz.TINY, pdir=config.ImgDir.MAN.top)
        manitem.see = useful.fmt.ul_list(manitem.see)
    return render.Section(
        section=pif.dbh.fetch_section(page_id=pif.page_id), range=[render.Range(
            entry=[render.Entry(data=v) for k, v in sorted(modd.items())])],
        footer='\n'.join(modals)
    )


def custom(pif):
    pif.ren.set_page_extra(pif.ren.modal_js)
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/custom/', 'Customizations')
    pif.ren.set_button_comment(pif)

    lsec = custom_create_section(pif, 'a')

    llineup = render.Matrix(section=[lsec], columns=lsec.columns)
    return pif.ren.format_template('thumbs.html', matrix=llineup.prep())


@basics.cgi_page
def cgi_main(pif):
    if pif.page_id == 'errors':
        return errors(pif)
    if pif.page_id == 'prepro':
        return prepro(pif)
    if pif.page_id == 'code2':
        return code2(pif)
    if pif.page_id == 'plant':
        return plants(pif)
    if pif.page_id == 'custom':
        return custom(pif)


# ---- compare -------------------------------


@basics.cgi_page
def cgi_compare_main(pif):
    csecs = pif.dbh.fetch_sections(page_id=pif.page_id)
    llineup = {'section': []}
    for sec in csecs:

        cmods = pif.dbh.fetch_casting_related_compares(section_id=sec['id'])
        cmods.sort(key=lambda x: x['c2.first_year'])
        lsec = {'name': sec['name'], 'note': sec['note'], 'range': []}
        llineup['section'].append(lsec)
        modsets = {}
        for mod in [m for m in cmods if m['cr.section_id'] == sec['id']]:
            mod['name'] = mod['c2.rawname'].replace(';', ' ')
            mod['model_id'] = mod['cr.related_id']
            modsets.setdefault(mod['cr.model_id'], [])
            img = pif.ren.img.format_optional(
                f"{mod['cr.model_id']}{('-%s' % mod['cr.picture_id'] if mod['cr.picture_id'] else '')}",
                prefix='z_', nopad=True)
            modsets[mod['cr.model_id']].append(
                (mod['model_id'], mod['name'], mod['cr.description'].split(';'), img, mod['cr.compare_id']))

        for main_id in sorted(modsets.keys()):
            modset = modsets[main_id]
            names = list()
            for id, name, descs, img, cid in modset:
                if name not in names:
                    names.append(name)
            lran = {'name': ', '.join(names), 'entry': [], 'anchor': cid}
            lsec['range'].append(lran)
            for id, name, descs, img, cid in modset:
                lent = [mbmods.add_model_pic_link_short(pif, id), [x for x in descs if x], img, cid]
                lran['entry'].append(lent)

    return pif.ren.format_template('compare.html', lcompare=llineup)


# ---- repo size -----------------------------


@basics.cgi_page
def cgi_repo_size(pif):
    pif.ren.title = 'Repo File Sizes'

    def mk_entry(x):
        x['total'] = sum([x[y] for y in mbdata.repo_exts])
        return x

    import fsizes
    lsection = render.Section(
        colist=['ver'] + sorted(mbdata.repo_exts) + ['total'],
        range=[render.Range(entry=[mk_entry(x) for x in fsizes.chart])],
        header='',
        footer='')
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)
