#!/usr/local/bin/python

import config
import mbdata
import models
import render
import useful


def make_model_table_pic_link_man_item(pif, manitem, flago=None):
    # input manitem:  id, (picture_id), made, country, link, linkid, name, descs, made, unlicensed, first_year, (type)
    flago = flago or pif.flago
    img = [manitem.picture_id if manitem.picture_id else manitem.id]
    for s in manitem.descs:
        if s.startswith('same as '):
            img.append(s[8:].lower())
    manitem.img = pif.ren.img.format_required(
        img, made=manitem.made, largest=mbdata.ImgSiz.LARGE if pif.form.get_bool('large') else manitem.prefix)
    manitem.flag = (
        pif.ren.img.format_flag(manitem.country, flago[manitem.country], also={'align': 'right'})
        if manitem.country in flago else pif.ren.img.format_art('mbx.gif')
        if manitem.unlicensed == '-' else '')
    # pif.ren.comment('FLAG?', manitem.id, manitem.country, manitem.flag)
    manitem.lname = (
        f'{useful.fmt.link(manitem.link + manitem.linkid, manitem.img)}<br><b>{manitem.name}</b></a>'
        if manitem.link else f'{manitem.img}<br><b>{manitem.name}</b>') + (
        f'<br>{manitem.subname}' if manitem.subname else '')
    manitem.desclist = ''
    # useful.msg.comment(manitem.id, manitem.descs)
    if not manitem.nodesc:
        for s in manitem.descs:
            if s in mbdata.casting_arts:
                manitem.desclist += f"<br>{pif.ren.img.format_icon(mbdata.casting_arts[s] + '.gif')}"
            elif s:
                manitem.desclist += f"<br><i>{s}</i>\n"
    # manitem.shown_id = manitem.get('alias.id') or manitem.id']
    manitem.shown_id = manitem.id
    if pif.is_allowed('a'):
        manitem.modelicons = useful.fmt.link(f'/id/{manitem.id}/edit/', useful.sym.link('gray'))
    return manitem


def generate_model_table_pic_link_man_item(pif, mdict, mlist):
    for mod_id in mlist:
        yield make_model_table_pic_link_man_item(pif, mdict[mod_id])


def make_man_item_with_product_link(pif, item):
    item.ldir = item.pdir.replace('pic', 'lib')
    item.stars = []
    item.icons = []
    if item.no_casting:
        item.stars.append(useful.sym.comment_icon.get('m', ''))
    elif not item.picture_only:
        if item.no_specific_image:
            item.stars.append(useful.sym.comment_icon.get('i', ''))
        if item.no_variation:
            item.stars.append(useful.sym.comment_icon.get('v', ''))
    if pif.is_allowed('a'):
        # breaks packs
        if isinstance(item, models.LineItem):
            ref_link = useful.fmt.editor_link('lineup_model', year=item.year, mod_id=item.mod_id)
        elif isinstance(item, models.PackModelItem):
            ref_link = useful.fmt.editor_link('pack_model', id=item.id)
            item.icons.append(useful.fmt.link(f'/id/{item.mod_id}/vars/?edt=1', useful.sym.link('gray')))
        else:
            ref_link = ''
        item.icons.append(useful.fmt.link(ref_link, useful.sym.edit('gray')))
        if hasattr(item, 'mod_id'):
            # fn = item.mod_id.replace('.', '_') + ('-' + item.sub_id if item.sub_id else '')
            # d={ldir}&n={pic}&c={pic}
            item.icons.append(useful.fmt.link('/upload/', args={'d': item.ldir, 'n': item.product, 'c': item.product},
                              txt=useful.sym.upload('gray')))
    if item.not_made:
        item.icons.append(useful.sym.comment_icon.get('n', ''))
    if item.is_reused_product_picture:  # pragma: no cover
        item.icons.append(useful.sym.comment_icon.get('r', ''))
    if item.is_product_picture:
        item.icons.append(useful.sym.comment_icon.get('c', ''))

    item.vstr = ''
    if item.show_vars:
        # imgstr descriptions
        for vdict in item.show_vars:
            item.vstr = f'<center>{vdict["imgstr"]}</center>\n<span class="modelname">{item.name or item.subname}</span>'
            if item.href:
                item.vstr = useful.fmt.link(item.href, item.vstr) + '\n'
            if item.subname and item.name:
                item.lname += f'<br>{item.subname}'
            if item.subnames:
                item.vstr += "<br>" + "<br>".join(item.subnames)
            if vdict.get('description'):
                item.vstr += f'<table class="vartable"><tr><td class="varentry">{vdict["description"]}</td></tr></table>\n'
            item.vstr += "</center>"
    else:
        item.vstr = f'<center>{item.imgstr}</center>\n<span class="modelname">{item.name or item.subname}</span>'
        if item.href:
            item.vstr = useful.fmt.link(item.href, item.vstr) + '\n'
        if item.subname and item.name:
            item.vstr += f'<br>{item.subname}'
        if item.subnames:
            item.vstr += "<br>" + "<br>".join(item.subnames)
        if item.descriptions:
            item.vstr += '<table class="vartable">'
            for var in item.descriptions:
                item.vstr += f'<tr><td class="varentry">{var}</td></tr>'
            item.vstr += "</table>"
        item.vstr += "</center>"

    return item


# targeted for removal
# used in lineup
def add_man_item_table_product_link(pif, item):
    make_man_item_with_product_link(pif, item)
    ostr = (
        f'<center><table class="modeltop" id="{item.anchor}"><tr>'
        f'<td class="modelstars">{"".join(item.stars)}</td>'
        f'<td class="modelnumber">{item.displayed_id}</td>'
        f'<td class="modelicons">{"".join(item.icons)}</td>'
        '</tr></table>\n'
        f'{item.vstr}\n'
        f'{item.additional}\n')
    return ostr


def make_model_table_list_entry_man_item(pif, manitem):
    if manitem:
        # input manitem:  id, (picture_id), made, country, link, linkid, name, descs, made, unlicensed, scale, (type)
        manitem.lname = manitem.shortname
        if manitem.link:
            manitem.lname = useful.fmt.link(manitem.link + manitem.linkid, manitem.lname)
        manitem.box_sm = useful.sym.square(hollow=True)
    return manitem


# targeted for removal
# used in others.compare
def add_model_pic_link_short(pif, id):
    ostr = f'<center><b>{id}</b><br><a href="/id/{id}/">' + pif.ren.img.format_required(
        [id], prefix=mbdata.ImgSiz.SMALL, pdir=config.ImgDir.MAN.top) + '</a></center>'
    return ostr


def make_adds(pif, mod_id, var_id=''):
    photo_credits = {x['photo_credit.name']: x['photographer.name']
                     for x in pif.dbh.fetch_photo_credits(path=config.ImgDir.ADD.rel)}
    attribute_pictures = pif.dbh.fetch_attribute_pictures(mod_id)
    attribute_pictures = dict([
        (x['attribute_picture.attr_type'].lower() + '_' + x['attribute_picture.mod_id'].lower() + '-' +
         x['attribute_picture.picture_id'] + '.', x) for x in attribute_pictures if x['attribute_picture.picture_id']])

    img_id = (mod_id + ('-' + var_id if var_id else '')).lower()
    # pdir = '.' + (config.ImgDir.VAR if var_id else config.ImgDir.ADD)
    pdir = config.ImgDir.ADD.rel
    adds = mbdata.var_adds if var_id else mbdata.model_adds
    outd = []
    for add in adds:
        imgs = pif.ren.img.find_list(img_id, wc='-*', suffix='*', prefix=add[0], pdir=pdir)
        if imgs:
            elem = {'title': add[1] + useful.plural(imgs), 'entry': [], 'columns': add[3]}
            for img in imgs:
                fn = img[:img.find('.')]
                ent = {'img': pif.ren.img.format_src(pdir + '/' + img),
                       'credit': photo_credits.get(fn, ''), 'desc': ''}
                for apic in attribute_pictures:
                    # This is terrible and I'm a terrible person but I don't want to think too much right now.
                    if apic in img and attribute_pictures[apic]['attribute_picture.description']:
                        if attribute_pictures[apic]['attribute.title']:
                            ent['desc'] = ("%(attribute.title)s: %(attribute_picture.description)s" %
                                           attribute_pictures[apic])
                        else:
                            ent['desc'] = "%(attribute_picture.description)s" % attribute_pictures[apic]
                elem['entry'].append(ent)
            outd.append(elem)
    return outd


def make_page_list(pif, format_type, fmt_link):
    pif.ren.set_button_comment(pif)
    secs = pif.dbh.fetch_sections_by_page_type(format_type)
    entries = []
    for sec in secs:
        hidden = sec['flags'] & config.Flag.PAGE_INFO_HIDDEN or sec['page_info.flags'] & config.Flag.PAGE_INFO_HIDDEN
        dropped = hidden and (not (pif.ren.is_alpha or pif.ren.is_beta) or pif.ren.diff_run)
        if '.' in sec['page_id'] and not dropped:
            entries.append(render.Entry(text=useful.fmt.hidden(fmt_link(sec), hidden)))
    lsec = render.Section(
        section=[x for x in secs if x['page_id'] == format_type][0], range=[render.Range(entry=entries)], columns=5)
    llineup = render.Matrix(id='main', section=[lsec])
    return pif.ren.format_template('packpages.html', llineup=llineup.prep())


def make_base_logos(pif, logo_type):
    l1, l2 = mbdata.BaseLogo.logo_type(logo_type)
    return [
        pif.ren.img.format_icon(f'l_base-{l1}', mbdata.BaseLogo[l1].value) if l1 else '',
        pif.ren.img.format_icon(f'l_base-{l2}', mbdata.BaseLogo[l2].value) if l2 else '']


def make_man_items_with_vars(pif, manitems, size):
    for manitem in manitems:
        manitem.prefix = size
        manitem = make_model_table_pic_link_man_item(pif, manitem)
        for varitem in manitem.variations:
            varitem.c2 = pif.ren.img.format_icon("l_code2", also={'class': 'lefty'}) if varitem.variation_type == "2" else ""
            details = [(t, varitem.get_attr(f'text_{d}')) for d, t in
                       [('base', 'Base'), ('body', 'Body'), ('interior', 'Interior'), ('wheels', 'Wheels'),
                        ('windows', 'Windows'), ('text', 'Base Text'), ('with', 'With')]] + [
                ('First Release', useful.fmt.date(varitem.get_attr('date')))]
            varitem.details = [(t, v) for t, v in details if v]
            varitem.base_logos = ' '.join(make_base_logos(pif, varitem.iattrs['logo_type']))
            varitem.img = pif.ren.img.format_required(varitem.mod_id, largest=size, nobase=True, vars=varitem.picture_id)
            varitem.link = f'/id/{varitem.mod_id}/{varitem.var}/'
            varitem.name = manitem.name
            varitem.prefix = size
    return manitems


def get_mack_numbers(pif, cid, mod_type, aliases):
    aliases = [(x['alias.flags'], x['alias.id']) for x in aliases if x['alias.type'] == 'mack']
    if mod_type == cid[0:2] and mod_type in ('RW', 'SF'):
        aliases.append((config.Flag.ALIAS_PRIMARY, cid,))
    mack_nums = []
    for alias in aliases:
        mack_id = mbdata.get_mack_number(alias[1])
        if mack_id and mack_id[1]:
            mack_nums.append(((alias[0] & config.Flag.ALIAS_PRIMARY) != 0,) + mack_id)
    mack_nums.sort(key=lambda x: x[2])
    # if aliases.flags == 2, put it first or bold it or something
    return [('<b>' if x[0] else '') + '-'.join([str(y) for y in x[1:] if y]).upper() + ('</b>' if x[0] else '')
            for x in mack_nums]


def fmt_var_pic(f, n):
    return (f'<span class="{useful.okno(f == n)}">{f}/{n}</span>') if n else '-'


def fmt_var_pics(found, needs):
    if isinstance(found, list) or isinstance(found, tuple):
        return [fmt_var_pic(*x) for x in zip(found, needs)]
    if isinstance(found, dict):
        return [fmt_var_pic(found[x], needs[x]) for x in ['a'] + mbdata.var_types]
    return fmt_var_pic(found, needs)


def calc_var_type(pif, varitem):
    if isinstance(varitem, dict):
        ty_var = ''
        if not varitem['picture_id']:
            if any([varitem['manufacture'].startswith(x) for x in mbdata.Plant.other()]):
                ty_var = 'p'
            elif (any([(x.get('category.flags') or 0) & config.Flag.MODEL_CODE_2 for x in varitem['vs']]) or
                  mbdata.code2_cats & set(varitem['category'].split())):
                ty_var = '2'
            elif varitem['var'].startswith('f'):
                ty_var = 'f'
            elif any([x['category'] == 'MB' for x in varitem['vs']]):
                ty_var = 'c'
            else:
                ty_var = '1'
        return ty_var

    return (
        'p' if any([varitem.manufacture.startswith(x) for x in mbdata.Plant.other()]) else
        '2' if (any([x.vs_cat_flags & config.Flag.MODEL_CODE_2 for x in varitem.vs]) or
                mbdata.code2_cats & set(varitem.category)) else
        'f' if varitem.var.startswith('f') else
        'c' if any([x.vs_cat == 'MB' for x in varitem.vs]) else
        '1')


def calc_var_pics(pif, var):
    has = {k: int(len(var.get_attr(v)) > 0) for k, v in mbdata.AttrInfo.text_attrs().items()}
    is_found = False
    if var.var == var.picture_id:
        is_found = int(bool(pif.ren.img.find_path(
            pdir=config.ImgDir.MAN.top, nobase=True,
            prefix=mbdata.ImgSiz.SMALL, suffix='jpg', fnames=var.mod_id, vars=var.var)))
    return (calc_var_type(pif, var), is_found, has)


def count_list_var_pics(pif, mod_id):
    vars = pif.dbh.make_var_items(pif.dbh.fetch_variations(mod_id))
#    for cr in pif.dbh.fetch_casting_relateds(mod_id=mod_id, section_id='single', flags=config.Flag.CASTING_RELATED_SHARED):
#        vars.extend(pif.dbh.make_var_items(pif.dbh.fetch_variations(cr['casting_related.related_id'])))
    needs = {x: 0 for x in ['a'] + mbdata.var_types}
    found = {x: 0 for x in ['a'] + mbdata.var_types}
    count = {k: 0 for k, v in mbdata.AttrInfo.text_attrs().items()}
    id_set = set()
    for var in vars:
        ty_var, is_found, has = calc_var_pics(pif, var)

        for k in mbdata.AttrInfo.text_attrs():
            count[k] += has[k]
        if var.var == var.picture_id:
            needs['a'] += 1
            found['a'] += is_found
            needs[ty_var] += 1
            found[ty_var] += is_found

        var_id = var.var
        if var_id[0].isdigit():
            while not var_id[-1].isdigit():
                var_id = var_id[:-1]
            id_set.add(int(var_id))

    return (found, needs, (len(vars), count), id_set)


def show_list_var_pics(pif, mod_id):
    founds, needs, cnts, id_set = count_list_var_pics(pif, mod_id)
    missing_ids = (
        ', '.join([str(x) for x in sorted(set(range(min(id_set), max(id_set) + 1)) - id_set)])) if id_set else ''
    return fmt_var_pics(founds, needs), cnts, missing_ids


def make_make(pif, make):
    return {
        'image': (pif.ren.img.format(make['casting_make.make_id'], prefix='u', pdir=config.ImgDir.MAKE.top)
                  if make['casting_make.make_id'] else ''),
        'id': make['casting_make.make_id'],
        'name': 'Unlicensed' if make['casting_make.make_id'] == 'unl' else make.get('vehicle_make.name', ''),
        'company_name': make.get('vehicle_make.company_name', ''),
        'flags': (make.get('vehicle_make.flags') or 0) | (make.get('casting_make.flags') or 0),
        'link': f"/make/{make['casting_make.make_id']}/",
    }


class ProductInfo(object):
    def __init__(self, pif):
        self.pdir = ''
        if prod_id := pif.form.get_str('prd'):
            bid, var = prod_id.split('-', 1) if '-' in prod_id else (prod_id, '')
            base_id = pif.dbh.fetch_base_id(bid)
            self.pic = prod_id
            self.mtype = base_id['model_type'] if base_id else 'SE' if bid[:4].isdigit() and bid[4] in 'cms' else 'LI'

            match self.mtype:
                case 'SE':
                    mm = pif.dbh.depref('matrix_model', pif.dbh.fetch_matrix_model_by_base_id(bid))
                    if mm:
                        self.pdir = mm['section.pic_dir'] or mm['page_info.pic_dir']
                        self.ref = mm['page_id']
                        self.sec = mm['section_id']
                        self.ran = mm['range_id']
                        self.title = [mm['page_info.title'], mm['section.name'], mm['name']]

                case 'LI':
                    lm = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model({'base_id': bid}))
                    if lm:
                        lm = lm[0]
                        region = lm['region'] if (lm['region'] != 'W' or not lm['region'].startswith('X')) else 'U'
                        self.pdir = lm['section.pic_dir'] or lm['page_info.pic_dir']
                        self.ref = lm['page_id']
                        self.sec = region
                        self.ran = lm['number']
                        self.title = [lm['page_info.title'], lm['section.name'], lm['name']]

                case 'MP':
                    pack = pif.dbh.depref('pack', pif.dbh.fetch_pack(bid, var))
                    if pack:
                        self.pdir = pack[0]['section.pic_dir'] or pack[0]['page_info.pic_dir']
                        self.ref = pack[0]['page_id']
                        self.sec = prod_id
                        self.ran = ''
                        self.title = [pack[0]['section.name'], pack[0]['base_id.first_year'], pack[0]['base_id.rawname']]

        # old skool
        if not self.pdir:
            self.pic = pif.form.get_str('pic')
            self.pdir = pif.form.get_dir('dir')
            self.ref = pif.form.get_id('ref')
            self.sec = pif.form.get_str('sec')
            self.ran = pif.form.get_str('ran')
            self.title = []
            self.mtype = 'LI' if self.ref.startswith('year') else 'SE' if self.ref.startswith('matrix') else 'MP'

        if not self.pdir.startswith('pic/') or '/' in self.pic:  # hack protection
            self.pdir = self.pic = ''
        self.reg = (
            self.sec if self.sec else
            self.pic[4] if (self.ref.startswith('year') and len(self.pic) > 4 and self.pic[:4].isdigit()) else
            '')
        if self.reg.startswith('X') and not self.reg.startswith('X.'):
            self.reg = f'X.{self.reg[1:]}'
        self.reg_list = mbdata.Region.tree(self.reg) + ['']
        self.sec_list = mbdata.Region.tree(self.sec) + ['']
        self.ref_type = (
            'LI' if self.ref.startswith('year.') else
            'SE' if self.ref.startswith('matrix.') else
            'MP' if self.ref.startswith('packs.') else
            '')
        # useful.msg.write(self.__dict__)


def get_product_info(pif):
    return ProductInfo(pif)
