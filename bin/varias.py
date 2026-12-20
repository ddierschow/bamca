#!/usr/local/bin/python

import csv
import filecmp
import glob
from io import StringIO
import json
import os
import re

import basics
import config
import imglib
import mbdata
import mbmods
import models
import render
import useful


# var id patterns: aad add adda addaa dd dda ddaa ddaaa ddd ddda dddaa

# Welcome to the train wreck.  We're very happy here.

id_attributes = ['mod_id', 'var', 'picture_id', 'imported_var', 'imported_from', 'references', '_repic', '_credit']
note_attributes = ['area', 'date', 'note', 'category']
internal_desc_attributes = ['description', 'base', 'body', 'deco', 'interior', 'wheels', 'windows']
desc_attributes = ['description', 'base', 'body', 'interior', 'wheels', 'windows', 'with', 'text']
text_attributes = ['text_var'] + [f'text_{x}' for x in desc_attributes]
hidden_attributes = id_attributes + ['imported', 'flags', 'variation_type', 'logo_type', 'deco_type']
detail_attributes = ['base', 'body', 'deco', 'deco_type', 'interior', 'wheels', 'windows']
base_attributes = ['additional_text', 'base_name', 'base_number', 'base_scale', 'tool_id', 'company_name', 'copyright',
                   'production_id', 'manufacture', 'base_reads']
system_attributes = ['_any', '_catdefs', '_categories', '_catlist', '_code', '_copy_base_from', '_credit',
                     '_dir', '_has_pic', '_lnk', '_picture', '_repic']
not_individual_attributes = (text_attributes + note_attributes + hidden_attributes + base_attributes +
                             system_attributes + ['vs', 'link', 'categories'])
internal_attributes = (['mod_id', 'var', 'picture_id', 'imported_var', 'imported_from'] + note_attributes +
                       internal_desc_attributes + hidden_attributes + detail_attributes + base_attributes)
form_attributes = note_attributes + detail_attributes + base_attributes + ['logo_type']

list_columns = ['ID', 'Description', 'Details', 'Picture']
detail_columns = ['ID', 'Description', 'Ty', 'Cat', 'Date', 'Ver', 'Im', 'Or', 'Cr', 'Pic', 'L', 'M', 'S', 'T', 'Lo',
                  'Ba', 'Bo', 'In', 'Wh', 'Wi', 'W/', 'BT']


# ----- display single variation --------------------------


def single_variation_left_bar_icons(pif, manitem, varitem, categories):
    icon_add = {'suffix': 'gif', 'also': {'class': 'centered'}, 'tail': '<p>', 'nopad': True}
    return [
        pif.ren.img.format_optional(manitem.id, pdir=config.ImgDir.MAN_ICON.top, prefix='i_', **icon_add)] + [
        pif.ren.img.format_optional(mbdata.VehicleType.get_icon(x), pdir=config.ImgDir.ICON.top, **icon_add)
            for x in manitem.vehicle_type] + [
        pif.ren.img.format_optional(manitem.id, pdir=config.ImgDir.MAN_ICON.top, prefix='b_', **icon_add)] + [
        pif.ren.img.format_optional(categories[x]['image'], pdir=config.ImgDir.ICON.top, **icon_add)
            for x in varitem._catlist if categories[x]['image']] + [
        pif.ren.img.format_optional('l_code2', pdir=config.ImgDir.ICON.top, **icon_add) if varitem.is_code_2 else '']


def single_variation_left_bar(pif, varitem, edit):

    libdir = useful.fil.relpath(config.LibDir.MAN.rel, varitem.mod_id.lower())
    lines = []
    if pif.is_allowed('a'):  # pragma: no cover
        lines += [
            useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/', "See") if edit else
            useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/?edt=1', "Edit"),
            useful.fmt.link(useful.fmt.editor_link('casting', id=varitem.mod_id), "Casting"),
            useful.fmt.link(useful.fmt.editor_link('variation', mod_id=varitem.mod_id, var=varitem.var), "Variation"),
            useful.fmt.link(f'?recalc=1&mod={varitem.mod_id}', "Recalc"),
            useful.fmt.link(
                f'/mass/lineup_model/?mod_id={varitem.mod_id}&var_id={varitem.var}&year={varitem.date[:4]}',
                "Add Lineup"),
            useful.fmt.link(
                f'/mass/matrix_model/?mod_id={varitem.mod_id}&var_id={varitem.var}',
                "Add Matrix"),
            useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/?delete=1', "Delete"),
            useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/?rmpic=1', "Remove Picture"),
            useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/promote/', "Promote"),
        ]
    if pif.is_allowed('u'):  # pragma: no cover
        lines += [useful.fmt.link(f'/upload/?m={varitem.mod_id}&v={varitem.var}&d={libdir}', "Upload")]

    if pif.is_allowed('a'):
        lines += ['']
        if varitem.is_verified:
            lines += [useful.sym.check('white')]
        if varitem.is_wrong_id:
            lines += [useful.sym.x('red')]
        if varitem.date:
            lines.extend([useful.fmt.link('/' + fn, fn[fn.rfind('/') + 1:])
                          for fn in sorted(glob.glob(f'lib/docs/mbusa/{varitem.date}-[1-9].png'))])
    return '<br>'.join(lines)


def retrieve_varitems(pif, mod_id, cats):
    return [mangle_variation(pif, pif.dbh.make_var_item(*x), cats)
            for x in pif.dbh.fetch_variations_deconstructed(mod_id)]


def retrieve_single_varitem(pif, mod_id, var_id, categories, addnew=False):
    varrecs, detrecs = pif.dbh.fetch_variation_deconstructed(mod_id, var_id, nodefaults=False)
    if varrecs:
        return mangle_variation(pif, pif.dbh.make_var_item(varrecs[0], detrecs.get(var_id, {})), categories)
    elif addnew:
        return mangle_variation(pif, models.VarItem({'v.var': var_id, 'v.mod_id': mod_id}), categories)
    raise useful.SimpleError("That variation was not found.", status=404)


def show_single_variation(pif, manitem, var_id, edit=False, addnew=False):
    if not manitem:
        raise useful.SimpleError("That casting was not found.", status=404)
    mod_id = manitem.id

    pif.get_vehicle_types()
    if edit and pif.is_allowed('a'):
        return edit_single_variation(pif, manitem, var_id, addnew)

    categories = {x['id']: x for x in pif.dbh.fetch_categories()}
    varitem = retrieve_single_varitem(pif, mod_id, var_id, categories, addnew=addnew)
    attr_pics, attributes = get_attributes(pif, mod_id)
    for attr in attributes['names']:
        varitem.iattrs.setdefault(attr, '')
    selects, varsels, catdefs = get_varsels(pif, mod_id)
    varitem.vs = pif.dbh.make_vs_items(varsels.get(var_id, []))
    varitem.references = ' '.join(list(set(selects.get(var_id, []))))
    attribute_keys = sorted(list(varitem.iattrs.keys()) + [d for d in attributes if d not in varitem.iattrs])
    detail_attrs = [d for d in attribute_keys if d not in not_individual_attributes]

    left_bar_content = single_variation_left_bar(pif, varitem, False)

    # show image, with credit
    img = pif.ren.img.format_required(
        mod_id, pdir=pif.ren.img.pic_dir, vars=varitem.picture_id, nobase=True, largest=mbdata.ImgSiz.HUGE.value)
    var_img_credit = pif.dbh.fetch_photo_credit(config.ImgDir.VAR.rel, mod_id, varitem.picture_id, verbose=False)
    varitem._credit = var_img_credit['photographer.id'] if var_img_credit else ''

    # render details
    def show_details(data):
        dets = [show_detail(pif, d, attributes, varitem, attr_pics, cats=categories)
                for d in data if d in list(varitem.iattrs.keys()) + id_attributes + note_attributes + text_attributes]
        return [x for x in dets if x]

    lsec = render.Section(colist=['title', 'value'], id='single', noheaders=True, range=[
        render.Range(name='Description Texts', id='det', entry=show_details(text_attributes[2:]))])
    llistix1 = render.Listix(id='desc', section=[lsec], container='vars')

    lsec = render.Section(colist=['title', 'value'], id='single', noheaders=True, range=[
        render.Range(name='Detail Attributes', id='det', entry=show_details(detail_attrs)),
        render.Range(name='Information on Base', id='det', entry=show_details(base_attributes))])
    llistix2 = render.Listix(id='detail', section=[lsec], container='vars')

    mod_tiny = pif.ren.img.format_required(
        manitem.picture_id or manitem.id, pdir=config.ImgDir.MAN.top, largest=mbdata.ImgSiz.TINY.value)
    casting = f'{useful.fmt.link(f"/id/{manitem.id}/", f"{mod_tiny}<br>{manitem.id}")}<br>'
    appearances = show_appearances(pif, mod_id, var_id, pif.is_allowed('a'))
    upload = f'/upload/?m={mod_id}&v={var_id}' + (f'&d={manitem.libdir}' if pif.is_allowed('u') else '')

    code = mbdata.Plant.get_value(varitem.manufacture, varitem.manufacture)
    plant_flag = pif.ren.img.format_flag(code) if code else ''

    varitem.makes = [mbmods.make_make(pif, x) for x in pif.dbh.fetch_casting_makes(varitem.mod_id)]
    shown_categories = sorted(set([categories[x.vs_cat]['name'] for x in varitem.vs if x.vs_cat] +
                                  [categories[x]['name'] for x in varitem.category if x]))

    base_logos = mbmods.make_base_logos(pif, varitem.iattrs['logo_type'])

    # TODO: Add var-specific pictures to the bottom

    # ------- render ------------------------------------

    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.increment_select_js + pif.ren.modal_js)
    pif.ren.set_button_comment(pif, {'man': mod_id, 'var_id': var_id})
    context = {
        'title': pif.ren.title,
        'note': '',
        'base_id': manitem.id,
        'rowspan': '4',
        'left_bar_icons': single_variation_left_bar_icons(pif, manitem, varitem, categories),
        'left_bar_content': left_bar_content,
        'description': varitem.text_description,
        'image': img,
        'credit': useful.fmt.credit(var_img_credit),
        'desc': llistix1,
        'details': llistix2,
        'appearances': appearances,
        'adds': mbmods.make_adds(pif, mod_id, var_id),
        'upload': upload,
        'addnew': addnew,
        'variation': varitem,
        'info_cols': useful.count_exist([1, varitem.makes, varitem.area, varitem.date, varitem.manufacture]),
        'categories': shown_categories,
        'manufacture_flag': plant_flag,
        'base_logos': [x for x in base_logos if x],
        'casting': casting,
        'mbusa': ('<hr>'.join([x['mbusa.description'] for x in pif.dbh.fetch_mbusa_entries(varitem.mod_id, varitem.var)])
                  if pif.is_allowed('a') else ''),
    }
    return pif.ren.format_template('var.html', **context)


def edit_single_variation(pif, manitem, var_id, addnew=False):
    if not pif.is_allowed('a'):
        return show_single_variation(pif, manitem, var_id, addnew=addnew)
    if not manitem:
        raise useful.SimpleError("That casting was not found.", status=404)
    mod_id = manitem.id

    categories = {x['id']: x for x in pif.dbh.fetch_categories()}
    varitem = retrieve_single_varitem(pif, mod_id, var_id, categories, addnew=addnew)
    attr_pics, attributes = get_attributes(pif, mod_id)
    for attr in attributes['names']:
        varitem.iattrs.setdefault(attr, '')
    selects, varsels, catdefs = get_varsels(pif, mod_id)
    varitem.vs = pif.dbh.make_vs_items(varsels.get(var_id, []))
    varitem.references = ' '.join(list(set(selects.get(var_id, []))))
    attribute_keys = sorted(list(varitem.iattrs.keys()) + [d for d in attributes if d not in varitem.iattrs])

    left_bar_content = single_variation_left_bar(pif, varitem, True)

    footer = pif.form.put_button_input('save') + pif.form.put_button_reset('vars')

    # show image, with credit
    # hide private?
    photogs = [(x['id'], x['name']) for x in pif.dbh.fetch_photographers(config.Flag.ITEM_HIDDEN)]
    picture_variation = None
    if varitem.picture_id and varitem.picture_id != varitem.var:
        picture_variation = pif.dbh.depref('variation', pif.dbh.fetch_variation(mod_id, varitem.picture_id))
    img = ''.join([
        pif.ren.img.format_required(mod_id, pdir=pif.ren.img.pic_dir, vars=varitem.picture_id, nobase=True, prefix=s.value)
        for s in mbdata.ImgSiz.common_sizes()])
    var_img_credit = pif.dbh.fetch_photo_credit(config.ImgDir.VAR.rel, mod_id, varitem.picture_id, verbose=False)
    varitem._credit = var_img_credit['photographer.id'] if var_img_credit else ''

    # render details
    def edit_details(data):
        return [edit_detail(pif, d, attributes, manitem, varitem, attr_pics, photogs, picture_variation, categories)
                for d in data if d in list(varitem.iattrs.keys()) + id_attributes + note_attributes + text_attributes]

    lsec = render.Section(
        colist=['field', 'title', 'value', 'new'],
        headers={'title': 'Title', 'value': 'Value', 'field': 'Field', 'new': 'New', 'pic': 'Picture Var'},
        id='single')
    if picture_variation:
        lsec.colist.append('pic')
    lsec.range = [
        render.Range(name='Identification Attributes', id='det', entry=edit_details(id_attributes)),
        render.Range(name='Individual Attributes', id='det', entry=edit_details(
            [d for d in attribute_keys if d not in not_individual_attributes])),
        render.Range(name='Information on Base', id='det', entry=edit_details(
            base_attributes + ['logo_type', '_copy_base_from'])),
        render.Range(name='Notes', id='det', entry=edit_details(note_attributes) + [
            edit_detail(pif, 'mbusa', attributes, manitem, varitem, attr_pics, photogs, picture_variation, categories)]),
    ]
    llistix = render.Listix(id='single', section=[lsec], container='vars')

    appearances = show_appearances(pif, mod_id, var_id, pif.is_allowed('a'))
    upload = f'/upload/?m={mod_id}&v={var_id}' + (f'&d={manitem.libdir}' if pif.is_allowed('u') else '')

    # ------- render ------------------------------------

    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.increment_select_js + pif.ren.modal_js)
    pif.ren.set_button_comment(pif, {'man': mod_id, 'var_id': var_id})
    context = {
        'title': pif.ren.title,
        'note': '',
        'base_id': manitem.id,
        'rowspan': '4',
        'left_bar_icons': single_variation_left_bar_icons(pif, manitem, varitem, categories),
        'left_bar_content': left_bar_content,
        'description': varitem.text_description,
        'image': img,
        'credit': useful.fmt.credit(var_img_credit),
        'llistix': llistix,
        'appearances': appearances,
        'adds': mbmods.make_adds(pif, mod_id, var_id),
        'upload': upload,
        'addnew': addnew,
        'variation': varitem,
        'footer': footer,
    }
    return pif.ren.format_template('varedit.html', **context)


def format_varsel(var_sel):
    return (
        var_sel['ref_id'] +
        (('/' + var_sel['sec_id']) if var_sel['sec_id'] else '/' if var_sel['ran_id'] else '') +
        (('.' + var_sel['ran_id']) if var_sel['ran_id'] else '') +
        ((':' + var_sel['category.id']) if var_sel['category.id'] else ''))


def get_varsels(pif, mod_id):
    var_selects = pif.dbh.fetch_variation_selects(mod_id, bare=True)
    catdefs = {x['category.id']:
               {'name': x['category.name'], 'image': x['category.image'], 'flags': x['category.flags']}
               for x in var_selects}
    selects = {}
    varsels = {}
    for var_sel in var_selects:
        varsels.setdefault(var_sel['var_id'], [])
        varsels[var_sel['var_id']].append(var_sel)
        selects.setdefault(var_sel['var_id'], [])
        selects[var_sel['var_id']].append(format_varsel(var_sel))
    return selects, varsels, catdefs


def get_attributes(pif, mod_id):
    tinf = pif.dbh.get_table_data('variation')
    attr_pics = {x['attribute.attribute_name']: x
                 for x in pif.dbh.depref('attribute_picture', pif.dbh.fetch_attribute_pictures(mod_id))}
    attr_recs = pif.dbh.depref('attribute', pif.dbh.fetch_attributes(mod_id, with_global=True))
    attributes = {x['attribute_name']: x for x in attr_recs}
    attributes.update({x: {'title': tinf.title.get(x, x.replace('_', ' ').title())} for x in tinf.columns})
    attributes['names'] = [x['attribute_name'] for x in attr_recs]
    attributes['references'] = {'title': 'References', 'definition': 'varchar(256)'}
    attributes['category'] = {'title': 'Category', 'definition': 'varchar(256)'}
    attributes['text_var'] = {'title': 'Variation ID', 'definition': 'varchar(8)'}
    for vardesc in pif.dbh.describe('variation'):
        if vardesc['field'] in attributes:
            attributes[vardesc['field']]['definition'] = vardesc['type']
    return attr_pics, attributes


def show_appearances(pif, mod_id, var_id, errors=False):
    varsel = pif.dbh.fetch_variation_selects(mod_id, var_id)
    appears = []
    for vs_res in varsel:
        useful.msg.comment(vs_res)
        vs = pif.dbh.make_vs_item(vs_res)
        pi = pif.dbh.make_page_item(vs_res)
        se = pif.dbh.make_sec_item(vs_res)
        if vs.ref_id.startswith('matrix.'):
            if vs.sec_id:
                appears.append(useful.fmt.link(
                    f"/series/{vs.ref_id}/#{vs.sec_id}", f"{pi.title} - {se.name}"))
            else:
                appears.append(useful.fmt.link(f"/series/{vs.ref_id}/", pi.title))
        elif vs.ref_id.startswith('packs.'):
            # bugly.  for 2packs, this doesn't work so we have to work around it.
            if not vs_res['pack.id']:
                pack_id, pack_var = vs.sec_id.split('-') if '-' in vs.sec_id else (vs.sec_id, '')
                pack = pif.dbh.fetch_pack(pack_id, pack_var)
                if not pack:
                    continue
                pack = pif.dbh.make_pack_item(pack[0])
            else:
                pack = pif.dbh.make_pack_item(vs_res)
            appears.append(useful.fmt.link(
                f"/pack/{pack.id}/?page={pack.page_id}{'#' + pack.var if pack.var else ''}",
                f"{pi.title}: {pack.rawname} ({pack.first_year})"))
        elif vs.ref_id.startswith('playset.'):
            pack = pif.dbh.make_pack_item(vs_res)
            appears.append(useful.fmt.link(
                f"/play/{pack.id}/?page={pack.page_id}", f"{pi.title}: {pack.rawname} ({pack.first_year})"))
        elif vs.ref_id.startswith('year.') and vs_res['lineup_model.region']:
            lm = pif.dbh.make_line_item(vs_res)
            if mbdata.Region.has(lm.region):
                region = mbdata.Region[lm.region].value
            elif section := pif.dbh.fetch_section(page_id=lm.page_id, sec_id=lm.region):
                region = section['name']
            else:
                region = 'Worldwide'
            # if not vs.lineup_model.get('region'):
            #     vs.lineup_model['region'] = 'W'
            if lm.region.startswith('X'):
                lm.number = f"{lm.region.replace('.', '')}.{lm.number}"
                lm.region = 'U'
                appears.append(useful.fmt.link(
                    f"/year/{lm.year}/{lm.region}/#{lm.number}", f"{lm.year} {region} lineup"))
            elif not vs.sec_id or vs.sec_id == lm.region:
                appears.append(useful.fmt.link(
                    f"/year/{lm.year}/{lm.region}/#{lm.region}.{lm.number}",
                    f"{lm.year} {region} lineup number {lm.number}"))
        elif vs_res['ref_id'].startswith('pub.'):
            appears.append(useful.fmt.link(f"/pub/{vs.sec_id}/", vs_res.get('pub.rawname'), ''))
        elif vs_res['ref_id'] == 'code2':
            appears.append(useful.fmt.link(f'/code2/{vs.sec_id}/', f"{pi.title} - {se.name}"))
        elif not vs.ref_id:
            if (vs.vs_cat_flags or 0) & config.Flag.CATEGORY_INDEXED:
                appears.append(useful.fmt.link(f"/cat{vs.vs_cat}/", vs.vs_cat_name))
        elif errors:
            appears.append(f'<i>({vs_res["id"]}) {format_varsel(vs_res)}')
    return sorted(appears)


def show_detail(pif, field, attributes, varitem, attr_pics=None, cats=None):
    if field.startswith('variation.'):  # not sure where this is coming from.
        field = field[10:]
    if field in ('vs', 'link', 'categories') or field.startswith('_'):
        useful.msg.comment('show_detail not writing', field)
        return {}

    attr_pics = attr_pics or {}
    cats = cats or {}
    title = attributes.get(field, {}).get('title', '')
    value = varitem.iattrs.get(field, getattr(varitem, field, ''))

    # add modals
    if title_modal := show_detail_modal(pif, attr_pics.get(field, {}), varitem.mod_id):
        title += ' ' + useful.sym.q(also=f'''onclick="init_modal('m.{field}');"''', alsoc='modalbutton')
        title += useful.fmt.modal(f'm.{field}', title_modal)
    if value_modal := show_detail_modal(pif, attr_pics.get(field, {}), varitem.mod_id, varitem.var):
        value += ' ' + useful.sym.q(also=f'''onclick="init_modal('v.{field}');"''', alsoc='modalbutton')
        value += useful.fmt.modal(f'v.{field}', value_modal)

    # special snowflake processing
    match field:
        case 'category':
            value = '<br>'.join(sorted(set(
                [cats[x.vs_cat]['name'] for x in varitem.vs] + [cats[x]['name'] for x in varitem.category])))
        case 'deco':
            value = f'{value} - {mbdata.DecoType.get(varitem.iattrs['deco_type'], "")}'
    return {'title': title, 'value': value} if value else {}


# ----- variation editor ----------------------------------


def edit_detail(pif, field, attributes, manitem, varitem, attr_pics=None, photogs=None, pic_var=None, cats=None):
    attr_pics = attr_pics or {}
    photogs = photogs or []
    cats = cats or {}
    if field.startswith('variation.'):  # not sure where this is coming from.
        field = field[10:]
    match field:
        case '_copy_base_from':
            return {'field': '', 'title': 'Copy base info from', 'value': '',
                    'new': pif.form.put_text_input(f"cpbas.{varitem.var}", 16, 16)}
        case '_repic':
            return {'field': '', 'title': 'Move pictures to', 'value': '',
                    'new': pif.form.put_text_input(f"repic.{varitem.var}", 16, 16)}
        case '_credit':
            return {'field': '', 'title': 'Credit', 'value': '',
                    'new': pif.form.put_select(f"phcred.{varitem.var}", photogs, selected=varitem._credit, blank='')}
        case 'mbusa':
            mbusa = '<br>'.join([x['mbusa.description'] for x in pif.dbh.fetch_mbusa_entries(varitem.mod_id, varitem.var)])
            return {'field': '', 'title': 'MBUSA', 'value': '', 'new': mbusa}
    if field in ('vs', 'link', 'categories') or field.startswith('_'):
        useful.msg.comment('edit_detail not writing', field)
        return {}

    title = attributes.get(field, {}).get('title', '')
    value = varitem.iattrs.get(field, getattr(varitem, field, ''))
    if title_modal := show_detail_modal(pif, attr_pics.get(field, {}), varitem.mod_id):
        title += ' ' + useful.sym.q(also=f'''onclick="init_modal('m.{field}');"''', alsoc='modalbutton')
        title += useful.fmt.modal(f'm.{field}', title_modal)
    if value_modal := show_detail_modal(pif, attr_pics.get(field, {}), varitem.mod_id, varitem.var):
        value += ' ' + useful.sym.q(also=f'''onclick="init_modal('v.{field}');"''', alsoc='modalbutton')
        value += useful.fmt.modal(f'v.{field}', value_modal)
    pic_val = pic_var.get(field, '') if pic_var else ''
    table_data = pif.dbh.get_table_data('variation')
    field_width = table_data.fields[field].get('length') if field in table_data.fields else int(
        mbdata.sql_fieldwidth_re.search(attributes[field]['definition']).group('w')
        if '(' in attributes[field]['definition'] else 20)
    field_tag = f"{field}.{varitem.var}"

    def put_field(fvalue):
        return pif.form.put_text_input(field_tag, field_width, 64, value=fvalue)

    match field:
        case 'category':
            shown_categories = [
                cats[x.vs_cat]['name'] for x in varitem.vs if x.vs_cat] + [cats[x]['name'] for x in varitem.category if x]
            value = '<br>'.join(sorted(set(shown_categories)))
            new_value = put_field(' '.join(getattr(varitem, field, '')))
        case 'logo_type':
            l1, l2 = mbdata.BaseLogo.logo_type(varitem.iattrs[field])
            value = (
                pif.ren.img.format_icon(f'l_base-{l1}', mbdata.BaseLogo[l1].value) if l1 else '(unknown)' + ' ' +
                pif.ren.img.format_icon(f'l_base-{l2}', mbdata.BaseLogo[l2].value) if l2 else '(none)')
            new_value = (
                pif.form.put_select(field_tag, mbdata.BaseLogo.select(1), selected=l1) + ' ' +
                pif.form.put_select(field_tag, mbdata.BaseLogo.select(2), selected=l2))
        case 'deco':
            value = f'{value}<br>{mbdata.DecoType.get(varitem.iattrs['deco_type'], "")}'
            new_value = (
                put_field(varitem.iattrs.get(field, '')) + '<br>' +
                pif.form.put_select(
                    f'deco_type.{varitem.var}', mbdata.DecoType.select(), selected=varitem.iattrs['deco_type']))
        case 'var':
            flags = varitem.flags & (config.Flag.MODEL_VARIATION_VERIFIED | config.Flag.MODEL_ID_INCORRECT)
            flag_sel = pif.form.put_select(f'flags.{varitem.var}', [
                ('0', 'unverified'), (str(config.Flag.MODEL_VARIATION_VERIFIED), 'verified'),
                (str(config.Flag.MODEL_VARIATION_VERIFIED | config.Flag.MODEL_ID_INCORRECT), 'incorrect')], str(flags))
            new_value = (put_field(getattr(varitem, field, '')) +
                         f' {flag_sel} type {mbdata.var_type_names.get(varitem.variation_type, "unknown")}')
        case field if field in varitem.iattrs:
            new_value = put_field(varitem.iattrs.get(field, ''))
        case _:
            new_value = put_field(getattr(varitem, field, ''))
    return {'field': field, 'title': title, 'value': value, 'new': new_value, 'pic': pic_val}


def show_detail_modal(pif, attr_pic, mod_id, var_id=''):
    adds = {
        "b_": "Baseplate",
        "d_": "Detail",
        "i_": "Interior",
    }

    if not attr_pic:
        return ''
    add = adds.get(f"{attr_pic['attr_type']}_")
    if not add:
        return ''
    img_id = (mod_id + ('-' + var_id if var_id else '')).lower() + (
        '-' + attr_pic['picture_id'] if attr_pic['picture_id'] else '')
    pdir = config.ImgDir.VAR.top if var_id else config.ImgDir.ADD.top
    var_img_credit = pif.dbh.fetch_photo_credit(pdir, img_id, verbose=False)
    var_img_credit = var_img_credit['photographer.name'] if var_img_credit else ''

    img = pif.ren.img.find_path(img_id, prefix=attr_pic['attr_type'], pdir=pdir)
    caption = ''
    if attr_pic['description']:
        caption = attr_pic['description']
        if attr_pic['attribute.title']:
            caption = f"{attr_pic['attribute.title']}: {caption}"
    return show_var_image(pif, attr_pic, img, add, caption, var_img_credit)


def show_var_image(pif, attr_pic, img, title, caption='', var_img_credit=''):
    ostr = ''
    if img:
        ostr += f'<center><h3>{title}</h3>\n<table><tr><td>{pif.ren.img.format_src(img)}<br>'
        if var_img_credit:
            ostr += f'<div class="credit">{useful.fmt.credit(var_img_credit)}</div>'
        ostr += '</td></tr></table>'
        if attr_pic and attr_pic['description']:
            if attr_pic['attribute.title']:
                ostr += f"{attr_pic['attribute.title']}: "
            ostr += attr_pic['description']
        ostr += '<p></center>\n'
    return ostr


def save_variation(pif, mod, var_id):
    pif.restrict('a')
    var_bare = pif.dbh.depref('variation', pif.dbh.fetch_variation_bare(mod.id, var_id))
    var_bare = var_bare[0] if var_bare else {}
    phcred = var_sel = repic = cpbas = ''
    attributes = {x['attribute_name']: x for x in pif.dbh.depref('attribute', pif.dbh.fetch_attributes(mod.id))}
    pif.ren.comment("Save: ", attributes)
    var_dict = {'mod_id': pif.form.get_raw('mod'), 'picture_id': ''}
    det_dict = dict()
    for attr in form_attributes:
        # if 'id' in attributes.get(attr, {}):
        #     det_dict[attr] = pif.form.get_str(f'{attr}.{var_id}')
        # else:
        var_dict[attr] = pif.form.get_raw(f'{attr}.{var_id}')
    for key in pif.form.keys(end=f'.{var_id}'):
        attr = key[:key.rfind('.')]
        if attr == 'references':
            var_sel = pif.form.get_raw(key)  # make it work!
        elif attr == 'phcred':
            phcred = pif.form.get_raw(key)
        elif attr == 'repic':
            repic = pif.form.get_raw(key)
        elif attr == 'cpbas':
            cpbas = pif.form.get_raw(key)
        elif attr == 'picture_id':
            if pif.form.get_raw(key) != var_id:
                var_dict[attr] = pif.form.get_raw(key)
        elif attr == 'area':
            var_dict[attr] = ';'.join([mbdata.Country.get(x, x) for x in pif.form.get_raw(key).split(',')])
        elif attr == 'flags':
            var_dict[attr] = var_bare[attr]
            var_dict[attr] &= ~(config.Flag.MODEL_VARIATION_VERIFIED | config.Flag.MODEL_ID_INCORRECT)
            var_dict[attr] |= pif.form.get_int(key)
        elif attr == 'logo_type':
            var_dict[attr] = ''.join(pif.form.get_list(key))
        elif attr in internal_attributes:
            var_dict[attr] = pif.form.get_raw(key)
        else:
            det_dict[attr] = pif.form.get_raw(key)
    if cpbas:
        copy_base_info(pif, mod.id, var_dict, cpbas)
    useful.msg.write('var_dict', var_dict)
    useful.msg.write('det_dict', det_dict)
    if var_id != var_dict['var']:
        rename_variation(pif, var_dict['mod_id'], var_id, var_dict['var'])
    pif.dbh.write('variation', var_dict, tag='SaveVar')
    for attr in det_dict:
        pif.dbh.write('detail', {'mod_id': var_dict['mod_id'], 'var_id': var_dict['var'],
                      'attr_id': str(attributes[attr]['id']), 'description': det_dict[attr]}, tag='SaveVarDet')
    if var_sel:
        useful.msg.write('varsel', var_sel, '<br>')
        pif.dbh.update_variation_selects_for_variation(mod.id, var_dict['var'], var_sel.split())
    useful.msg.write('phcred', phcred, '<br>')
    pif.ren.message('Credit added: ',
                    pif.dbh.write_photo_credit(phcred, config.ImgDir.VAR.rel, mod.id, var_dict['var']))

    var_bare['vs'] = pif.dbh.fetch_variation_selects(mod_id=mod.id, var_id=var_dict['var'], bare=True) or []
    ty_var = mbmods.calc_var_type(pif, var_bare)  # needs vs
    if ty_var != var_bare['variation_type']:
        useful.msg.write(var_bare['mod_id'], var_bare['var'], ty_var)
        # pif.dbh.update_variation({'varation_type': ty_var}, {'mod_id': var['mod_id'], 'var': var['var']})
        wheres = pif.dbh.make_where(var_bare, cols=['mod_id', 'var'])
        pif.dbh.write('variation', {'variation_type': ty_var}, wheres, modonly=True, tag='FixVarType')
        pif.dbh.update_flag_sets(
            'variation', mask=config.Flag.MODEL_CODE_2, enable=ty_var == '2', where=wheres, tag='UpdateC2')

    if repic:
        rename_variation_pictures(pif, mod.id, var_dict['var'], mod.id, repic)
    mod.recalc_description(pif)


def rename_variation(pif, mod_id=None, old_var_id=None, new_var_id=None, *args, **kwargs):  # pragma: no cover
    if not mod_id or not old_var_id or not new_var_id:
        return
    verbose = False
    if pif.argv:
        useful.msg.write('rename_variation', mod_id, old_var_id, new_var_id)
    if old_var_id == new_var_id:
        return
    new_var = pif.dbh.fetch_variation_bare(mod_id, new_var_id)
    if new_var:
        raise useful.SimpleError('That variation already exists!', status=409)
    pif.dbh.update_variation({'var': new_var_id, 'imported_var': new_var_id},
                             {'mod_id': mod_id, 'var': old_var_id}, verbose=verbose)
    pif.dbh.update_variation({'picture_id': new_var_id}, {'mod_id': mod_id, 'picture_id': old_var_id}, verbose=verbose)
    pif.dbh.update_detail({'var_id': new_var_id}, {'var_id': old_var_id, 'mod_id': mod_id}, verbose=verbose)
    pif.dbh.write('variation_select', {'var_id': new_var_id}, where=f"var_id='{old_var_id}' and mod_id='{mod_id}'",
                  modonly=True, verbose=verbose, tag='RenameVar')
    # If we're renaming, I'd like to also rename the pictures.
    rename_variation_pictures(pif, mod_id, old_var_id, mod_id, new_var_id)


def rename_variation_pictures(pif, old_mod_id, old_var_id, new_mod_id, new_var_id):  # pragma: no cover
    old_mod_id = old_mod_id.lower()
    new_mod_id = new_mod_id.lower()
    old_var_id = old_var_id.lower()
    new_var_id = new_var_id.lower()
    if old_mod_id == new_mod_id and old_var_id == new_var_id:
        return
    patt1 = useful.fil.relpath('.', config.ImgDir.VAR.top, f'?_{old_mod_id}-{old_var_id}.*')
    patt2 = useful.fil.relpath('.', config.ImgDir.VAR.top, f'{old_mod_id}-{old_var_id}.*')
    pics = glob.glob(patt1) + glob.glob(patt2)
    new_name = f'{new_mod_id}-{new_var_id}'
    old_name = f'{old_mod_id}-{old_var_id}'
    for old_pic in pics:
        new_pic = old_pic.replace(f'-{old_var_id}.', f'-{new_var_id}.')
        new_pic = new_pic.replace(f'_{old_mod_id}-', f'_{new_mod_id}-')
        pif.ren.comment("rename", old_pic, new_pic)
        useful.msg.write("rename", old_pic, new_pic, "<br>")
        os.rename(old_pic, new_pic)
    pif.dbh.rename_photo_credit(config.ImgDir.VAR.rel, old_name, new_name)


def remove_picture(pif, mod_id, var_id):  # pragma: no cover
    pif.restrict('a')
    mv_id = f"{mod_id}-{var_id}".lower()
    patt1 = f'{config.ImgDir.VAR.rel}/?_{mv_id}.*'
    patt2 = f'{config.ImgDir.VAR.rel}/{mv_id}.*'
    pics = glob.glob(patt1) + glob.glob(patt2)
    for pic in pics:
        pif.ren.comment("delete", pic)
        useful.msg.write("delete", pic, "<br>")
        os.unlink(pic)
    cred = pif.dbh.fetch_photo_credit(config.ImgDir.VAR.rel, mv_id)
    if cred:
        pif.dbh.delete_photo_credit(cred['photo_credit.id'])


def delete_variation(pif, mod_id=None, var_id=None, *args, **kwargs):  # pragma: no cover
    pif.restrict('a')
    if mod_id and var_id:
        pif.dbh.delete_variation({'mod_id': mod_id, 'var': var_id})
        pif.dbh.delete_detail({'mod_id': mod_id, 'var_id': var_id})
        pif.dbh.delete_variation_select({'mod_id': mod_id, 'var_id': var_id})


vars_formatter = [
    mbdata.ListType.NORMAL.value,
    mbdata.ListType.LARGE.value,
    mbdata.ListType.DETAIL.value,
    mbdata.ListType.DESCR.value,
    mbdata.ListType.EDITOR.value,
    # mbdata.ListType.ADMIN.value,
    mbdata.ListType.CHECKLIST.value,
    mbdata.ListType.THUMBNAIL.value,
    # mbdata.ListType.TEXT.value,
    mbdata.ListType.CSV.value,
    mbdata.ListType.JSON.value,
]


# ----- variation search form -----------------------------


class VarSearchForm(object):

    # add output format to this
    output_types = [
        (mbdata.ListType.NORMAL.value, 'Normal'),
        (mbdata.ListType.CHECKLIST.value, 'Checklist'),
        (mbdata.ListType.THUMBNAIL.value, 'Thumbnail'),
        (mbdata.ListType.TEXT.value, 'Text'),
        (mbdata.ListType.CSV.value, 'CSV'),
        (mbdata.ListType.JSON.value, 'JSON'),
    ]

    def __init__(self, pif, manitem):
        self.page_id = pif.page_id
        self.mod_id = manitem.id
        cats = {x['id']: x for x in pif.dbh.fetch_categories()}
        self.mvars = {}
        for var, dets, vs in pif.dbh.fetch_variations_deconstructed(manitem.id):
            varitem = mangle_variation(pif, pif.dbh.make_var_item(var, dets, vs), cats)
            self.mvars[varitem.var] = varitem
        self.attr_pics, self.attributes = get_attributes(pif, self.mod_id)
        self.selects, self.varsels, self.catdefs = get_varsels(pif, self.mod_id)
        self.attr_recs = pif.dbh.depref('attribute', pif.dbh.fetch_attributes(self.mod_id, with_global=True))

    def read(self, form):
        self.attrs = {x: form.get_raw(x) for x in self.attributes}
        self.attrq = {x: (
            '' if x == 'manufacture' and form.get_str(x) == 'unset' else form.search(x))
            for x in list(self.attributes.keys()) + ['text_note', 'var'] if form.has(x)}
        self.nots = {key: form.get_bool(f'not_{key}') for key in self.attributes}
        self.contains = {key: form.get_raw(f'con_{key}') for key in self.attributes}
        self.ci = form.get_bool('ci')
        self.c1 = form.get_bool('c1') or not form.get_bool('hc')
        self.c2 = form.get_bool('c2') or not form.get_bool('hc')
        self.cateq = form.get_str('category', '')
        self.with_pics = form.get_bool('pic1') or not form.get_bool('hc')
        self.without_pics = form.get_bool('pic0') or not form.get_bool('hc')
        self.own_pics_only = form.get_bool('picown')
        self.varl = form.get_str("v")
        self.wheelq = form.get_str("var.wheels")
        self.sobj = form.search("var.s")
        self.recalc = form.has('recalc')
        self.verbose = form.get_bool('verbose')
        self.codes = []
        if self.c1:
            self.codes.append(1)
        if self.c2:
            self.codes.append(2)
        # useful.msg.write(str(self.__dict__))
        self.all = (
            not self.attrq and
            # self.ci = form.get_bool('ci')
            # self.c1 = form.get_bool('c1')
            not self.cateq and
            self.with_pics and
            self.without_pics and
            not self.varl and
            not self.wheelq and
            not self.sobj and
            self.codes == [1, 2]
        )
        ltypes = list(set(vars_formatter) & set(form.keys()))
        # useful.msg.comment('ltypes', ltypes)
        self.display_type = ltypes[0] if ltypes else mbdata.ListType.NORMAL.value
        return self

    def write(self, pif, values={}):
        # pif.ren.comment("attributes", self.attributes)
        # useful.msg.comment(pif.form)

        entries = [{'title': self.attributes[x]['title'],
                    'value': pif.form.put_text_input(x, 64, 128)} for x in text_attributes]
        entries.append({'title': 'Note', 'value': pif.form.put_text_input('text_note', 64, 64)})
        entries.append({
            'title': '', 'value':
            pif.form.put_checkbox('ci', [(1, 'Case insensitive')], checked=[1])  # + ' - ' +
            # pif.form.put_select('listtype', self.output_types, selected=mbdata.ListType.NORMAL.value)
        })
        lsections = [render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)],
                     noheaders=True, footer='<br>')]

        entries = []
        for key in sorted(set(self.attributes.keys()) - set(hidden_attributes) - set(text_attributes)):
            if key == 'category':
                cates = [('', '')] + [(x, self.catdefs.get(x, {'name': x})['name']) for x in values.get(key, []) if x]
                cates.sort(key=lambda x: x[1])
                value = (pif.form.put_button_up_down_select(key, -1) +
                         pif.form.put_select(key, cates, id=key) +
                         '&nbsp;' + pif.form.put_checkbox('c1', [(1, 'Show Code 1')], checked=[1]) +
                         '&nbsp;' + pif.form.put_checkbox('c2', [(2, 'Show Code 2')], checked=[2]))
            # elif key == 'deco_type':
            #     value = (pif.form.put_button_up_down_select(key, -1) +
            #              pif.form.put_select(key, sorted([
            #                  x for x in mbdata.DecoType.select() if x[0] and x[0] in values.get(key, [])]),
            #                  id=key, blank='') + '&nbsp;')
            elif key == 'manufacture':
                value = (pif.form.put_button_up_down_select(key, -1) +
                         pif.form.put_select(key, sorted(values.get(key, [])), id=key, blank='') +
                         '&nbsp;')
                # + pif.form.put_checkbox('mo', [(1, 'include ' + ', '.join(mbdata.Plant.other()))])
            elif not any(values.get(key, [])):
                continue
            else:
                value = (pif.form.put_button_up_down_select(key, -1) +
                         pif.form.put_select(key, sorted([x for x in values[key] if x]), id=key, blank=''))
            title = self.attributes[key]['title']
            title_modal = show_detail_modal(pif, self.attr_pics.get(key, {}), self.mod_id)
            if title_modal:
                title += ' ' + useful.sym.q(also=f'''onclick="init_modal('m.{key}');"''', alsoc='modalbutton')
                title += useful.fmt.modal(f'm.{key}', title_modal)
            entries.append({
                'title': title,
                'value': value,
                'contains': '' if key in ['category', 'deco_type'] else
                            'or contains ' + pif.form.put_text_input(f'con_{key}', 12),
                'not': pif.form.put_checkbox(f'not_{key}', [(1, 'not')])
            })

        submit = pif.form.put_button_input("filter", "submit") + '\n'
        submit += pif.form.put_button_input("list", mbdata.ListType.LARGE.value) + '\n'
        submit += pif.form.put_button_reset('vars') + pif.form.put_hidden_input(hc=1) + '\n'
        if pif.is_allowed('a'):
            submit += (pif.form.put_button_input("edit", mbdata.ListType.EDITOR.value) + '\n' +
                       '&nbsp;' + pif.form.put_checkbox('pic1', [(1, 'With Pictures')], checked=[1]) +
                       '&nbsp;' + pif.form.put_checkbox('pic0', [(1, 'Without Pictures')], checked=[1]) +
                       '&nbsp;' + pif.form.put_checkbox('picown', [(0, 'Own Pictures Only')]))
        entries.append({
            'title': '&nbsp;',
            'value': submit,
            'not': '&nbsp;'
        })

        lsections.append(render.Section(colist=['title', 'value', 'contains', 'not'],
                         range=[render.Range(entry=entries)], noheaders=True))
        return render.Listix(section=lsections, container='vars')

    def cate_match(self, varitem):
        category = varitem._catlist
        search_not = self.nots['category']
        # modelcode = varitem._code
        retval = True
        if self.cateq:
            retval = self.cateq in category
            if search_not:
                retval = not retval
        # useful.msg.write('cate_match', varitem.var, retval, self.cateq, code)
        return retval

    def wheel_match(self, varitem):
        retval = (not self.wheelq) or varitem.iattrs['wheels'] == self.wheelq or varitem.text_wheels == self.wheelq
        # useful.msg.write('wheel_match', varitem.var, retval)
        return retval

    def search_match(self, varitem):
        if not self.sobj:
            # useful.msg.write('search_match', varitem.var, True, self.sobj)
            return True
        for k in list(varitem.iattrs.keys()) + text_attributes + ['text_note'] + note_attributes:
            if k in text_attributes + ['text_note'] and useful.search_match(self.sobj, varitem.iattrs.get(k, '')):
                # useful.msg.write('search_match', varitem.var, True, self.sobj, k)
                return True
        # useful.msg.write('search_match', varitem.var, False, 'final')
        return False

    def desc_match(self, varitem):
        if not self.attrq:
            # useful.msg.write('desc_match', varitem.var, True, self.attrq, 'no attrq')
            return True
        for attr in self.attrq:
            # var_val = varitem.note if attr == 'text_note' else var.get_attr(attr)
            # query_val = ' '.join(self.attrq.get(attr, []))
            if attr in text_attributes + ['text_note']:
                attrval = (varitem.note if attr == 'text_note' else
                           varitem.var if attr == 'text_var' else
                           varitem.get_attr(attr))
                for obj in self.attrq[attr]:
                    if not self.ci and attrval.find(obj) < 0:
                        # useful.msg.write('desc_match', varitem.var, False, self.attrq, self.ci, attrval, '-', obj)
                        return False
                    if self.ci and attrval.lower().find(obj.lower()) < 0:
                        # useful.msg.write('desc_match', varitem.var, False, self.attrq, self.ci, attrval, '-', obj)
                        return False
        # useful.msg.write('desc_match', varitem.var, True, self.attrq, 'final')
        return True

    def field_match(self, varitem):
        # if not self.attrq:
        #     #useful.msg.write('field_match', varitem.var, True, 'no attrq')
        #     return True
        for attr in self.attributes:
            contains = self.contains.get(attr)
            query_val = ' '.join(self.attrq.get(attr, []))
            if contains or query_val:
                search_not = self.nots.get(attr)
                var_val = varitem.get_attr(attr, '')
                line_match = (query_val and query_val == var_val) or (contains and contains in var_val)
                if attr in text_attributes + ['text_note', 'category']:
                    continue
                elif line_match and search_not:
                    # useful.msg.write('field_match', varitem.var, False, var_val, query_val, 'neg')
                    return False
                elif not line_match and not search_not:
                    # useful.msg.write('field_match', varitem.var, False, var_val, query_val, 'pos')
                    return False
        # useful.msg.write('field_match', varitem.var, True, self.attrq, 'final')
        return True

    def id_match(self, varitem):
        retval = (not self.varl or (varitem.var in self.varl))
        # useful.msg.write('id_match', varitem.var, retval, self.varl)
        return retval

    def pic_match(self, varitem):
        retval = ((self.with_pics and varitem._has_pic or self.without_pics and not varitem._has_pic) and
                  (not self.own_pics_only or not varitem.picture_id))
        return retval

    def model_match(self, varitem):
        # useful.msg.write('model_match', 'attrq', self.attrq)
        return (self.id_match(varitem) and
                self.pic_match(varitem) and
                self.cate_match(varitem) and
                self.search_match(varitem) and
                self.wheel_match(varitem) and
                self.desc_match(varitem) and
                self.field_match(varitem))

    def show_search_object(self):
        ostr = 'Selected models' if self.varl else 'All models'
        if self.cateq:
            ostr += f" in {self.catdefs[self.cateq]['name'] if self.cateq in self.catdefs else self.cateq}"
        if self.wheelq:
            ostr += f' with {self.wheelq} wheels'
        if self.attrq:
            ostr += ' matching search'
        return ostr

    def make_values(self, mvars):
        values = dict()
        wheels = list()

        cates = set()
        for var_id, varitem in mvars.items():
            varitem.references = ' '.join(list(set(self.selects.get(var_id, []))))
            # category = varitem._catlist = varitem.category
            # if not category:
            #     category = ['MB']
            # for c in category:
            #     cates.add(c)
            if varitem.iattrs['wheels'] not in wheels:
                wheels.append(varitem.iattrs['wheels'])
            if varitem.text_wheels not in wheels:
                wheels.append(varitem.text_wheels)
            for key in (list(varitem.iattrs.keys()) + id_attributes + note_attributes):
                if key == 'category':  # dang snowflake
                    values[key] = sorted(set(values.get(key, []) + varitem.category))
                elif key not in text_attributes:
                    newvalue = varitem.get_attr(key)
                    values.setdefault(key, [])
                    if newvalue not in values[key]:
                        values[key].append(newvalue)

        self.form_values = values
        self.form_wheels = wheels
        self.form_cates = cates
        return values


# ----- multiple variation page ---------------------------


def do_var_detail(pif, manitem, varitem, credits, varsels):
    def mk_star(has_thing, no_thing):
        return useful.sym.star('green' if has_thing else 'gray' if no_thing else 'white')

    varsel = varsels.get(varitem.var, [])  # pif.dbh.fetch_variation_selects(varitem.mod_id, varitem.var)
    phcred = credits.get(varitem.pic_file_name, '')
    ty_var, is_found, has = mbmods.calc_var_pics(pif, varitem)
    cat_v = set(varitem.category)
    cat_vs = set([x['category'] for x in varsel])
    cat = ' '.join(cat_v)
    if cat_v != cat_vs:
        cat += f"/{' '.join(cat_vs)}"
    flag = (
        ('unset', '') if varitem.manufacture == '' else
        ('none', pif.ren.img.find_path('no', art=True)) if varitem.manufacture == 'no origin' else
        pif.ren.img.show_flag(mbdata.Plant(varitem.manufacture).name))
    useful.msg.write(flag)
    flag = useful.fmt.img_src(flag[1], also={'title': flag[0]}) if flag[1] else flag[0]
    row = {
        'ID': useful.fmt.link(f'?mod={varitem.mod_id}&var={varitem.var}&edt=1', varitem.var.upper()),
        'Description': varitem.text_description,
        'Cat': cat,
        'Ty': mbdata.var_type_names.get(ty_var, ty_var),
        'Cr': phcred,
        'Pic': varitem.picture_id,
        'Date': varitem.date,
        'Ver': f"{useful.sym.x('red')} {varitem.imported_var}" if varitem.is_wrong_id else
               useful.sym.check('black') if varitem.is_verified else
               useful.sym.circle('gray', hollow=True),
        'Im': varitem.imported_from,
        'Or': flag,
        'Lo': varitem.iattrs['logo_type'],
        'style': 'c2' if varitem._code == 2 else ''
    }
    row.update({mbdata.AttrInfo.text_short_titles()[k]: mk_star(has[k], not manitem.get_attr(v))
               for k, v in mbdata.AttrInfo.text_fmts().items()})
    for sz in mbdata.ImgSiz.sizes():
        row[sz.upper()] = mk_star(
            os.path.exists(useful.fil.relpath('.', config.ImgDir.VAR.top, f'{sz}_{varitem.pic_file_name}.jpg')), False)
    return row


def do_var_descriptions(pif, varitem):
    def mk_star(has_thing, no_thing=False):
        return useful.sym.star('green' if has_thing else 'white' if no_thing else 'red')

    row = {x: mk_star(y) for x, y in varitem.iattrs.items()}
    row['additional_text'] = mk_star(varitem.iattrs['additional_text'], True)
    row['note'] = mk_star(varitem.note, True)
    row['var'] = useful.fmt.link(f'?mod={varitem.mod_id}&var={varitem.var}&edt=1', varitem.var.upper())
    row['flags'] = f'{varitem.flags:02x}' if varitem.flags else '-'
    row['variation_type'] = mbdata.var_type_names.get(varitem.variation_type, varitem.variation_type)
    row['manufacture'] = mbdata.Plant.get_value(varitem.manufacture, varitem.manufacture)
    return row


def bgclass(x):
    return 'bgok' if x else 'bgno'


def do_var_for_list(pif, edit, manitem, varitem, attributes, varsels, prev, credits, photogs):
    # cats = [manitem._catdefs[x]['name'] for x in sorted(set(varitem._catlist)) if x in manitem._catdefs]
    edit = edit and pif.is_allowed('a')
    infs = {'desc1': [], 'desc2': [], 'dets1': [], 'dets2': []}
    for d in (list(varitem.iattrs.keys()) + id_attributes + note_attributes + text_attributes):
        if (d.startswith('_') or d == 'text_description' or d == 'category' or
                not varitem.get_attr(d) or d in hidden_attributes):
            continue
        elif d in text_attributes:
            infs['desc1'].append(d)
        elif d in note_attributes:
            if d in attributes:
                infs['desc2'].append(d)
        elif d in base_attributes:
            infs['dets2'].append(d)
        elif d in attributes:
            if d == 'deco' and varitem.iattrs['deco_type']:
                varitem.iattrs['deco'] += ' - ' + mbdata.DecoType.get(
                    varitem.iattrs['deco_type'], varitem.iattrs['deco_type'])
            infs['dets1'].append(d)
    # infs['desc1'] = [x for x in text_attributes if varitem.get_attr(x)]

    def attr_star(manitem, varitem):
        return sum([int(bool(varitem.get_attr(f'text_{x}')) or not manitem.get_attr(f'format_{x}'))
                    for x in desc_attributes])

    id_text = '<center>'
    if edit:  # pragma: no cover
        id_text += useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/?edt=1', varitem.var.upper())
        id_text += '<br>' + pif.form.put_checkbox('v', [(varitem.var, '')])

        count_descs = attr_star(manitem, varitem)
        id_text += useful.sym.star(
            'green' if count_descs == len(text_attributes) else 'red' if not count_descs else 'orange')
        if varitem.is_verified:
            id_text += '<br>' + useful.sym.check('black')
            if varitem.is_wrong_id:
                id_text += '<br>' + useful.sym.x('red')
    else:
        id_text += useful.fmt.link(f'/id/{varitem.mod_id}/{varitem.var}/', varitem.var.upper())
    id_text += '</center>'

    def show_list(descs):
        def show_det(x):
            return '; '.join([y.replace('~', ':') for y in x.split('|')])

        def diff_cls(k):
            return "diff" if prev and varitem.get_attr(k) != prev.get_attr(k, varitem.get_attr(k)) else "same"

        return '<br>'.join([f'<span class="{diff_cls(k)}">{attributes[k]['title']}: {show_det(varitem.get_attr(k))}</span>\n'
                            for k in sorted(descs, key=lambda x: attributes[x]['title'])])

    desc_text = '<div class="varentry">' + varitem.text_description + '</div>\n'
    desc_text += show_list(infs['desc1'])
    if infs['desc2']:
        desc_text += '<hr>' + show_list(infs['desc2'])

    det_text = show_list(infs['dets1'])
    if infs['dets2']:
        det_text += '<hr>' + show_list(infs['dets2'])

    pic_text = f'<center>{useful.fmt.link(varitem._lnk, varitem._picture)}'
    note_text = ''
    if edit:  # pragma: no cover
        cat_v = set(varitem.category)
        cat_vs = set([x['category'] for x in varsels.get(varitem.var, [])])
        cat = ' '.join(cat_v)
        if cat_v != cat_vs:
            cat += '/' + ' '.join(cat_vs)
        note_text += f"{attributes['category']['title']}: {cat}<br>"
        if varitem.date:
            note_text += (
                f"{attributes['date']['title']}: " +
                useful.fmt.link(f'/search/date/{varitem.date}/', varitem.date))
        note_text += f'Import: {varitem.imported}, {varitem.imported_from}-{varitem.imported_var}<br>'
        note_text += 'Show: ' + pif.form.put_text_input(
            "picture_id." + varitem.var, 8, value=varitem.picture_id if varitem.picture_id != varitem.var else '',
            also={'class': 'bggray' if varitem.picture_id != varitem.var else 'bgok'})
        if varitem.picture_id != varitem.var:
            note_text += '<span class="warning">'
        for sz in mbdata.ImgSiz.sizes():
            if os.path.exists(useful.fil.relpath('.', config.ImgDir.VAR.top, f'{sz}_{varitem.pic_file_name}.jpg')):
                note_text += f'{sz.upper()} '
        if varitem.picture_id != varitem.var:
            note_text += '</span>'
            phcred = credits.get(f'{varitem.pic_file_name}', '')
            if phcred:
                pic_text += f'<br><span class="credit">{dict(photogs).get(phcred, phcred)}</span><br>'
        else:
            phcred = credits.get(f'{varitem.pic_file_name}', '')
            pic_text += f'<div class="{bgclass(phcred or varitem.picture_id != varitem.var)}">'
            pic_text += pif.form.put_select("phcred." + varitem.var, photogs, selected=phcred, blank='') + '</div>'
        note_text += "<br>References:<br>" + pif.form.put_text_input(
            "var_sel." + varitem.var, 512, 28, value=varitem.references,
            also={'class': bgclass(varitem.references)}) + '<br>' + '<br>'.join(
            sorted(varitem.references.split(' ')))
        note_text += quickie_modal(pif, manitem.id, varitem.var, 'base')
        note_text += quickie_modal(pif, manitem.id, varitem.var, 'detail')
    else:
        phcred = credits.get(varitem.pic_file_name, '')
        if phcred:
            pic_text += f'<br><span class="credit">{dict(photogs).get(phcred, phcred)}</span><br>'

    if varitem.iattrs['logo_type']:
        for logo in varitem.iattrs['logo_type']:
            pic_text += pif.ren.img.format_icon(f'l_base-{logo}', mbdata.BaseLogo.get(logo, '')) + ' '
    else:
        pic_text += ' '
    if varitem._categories:
        pic_text += '<hr>' + '<br>'.join(sorted(varitem._categories))
    pic_text += '</center>'

    return {
        'ID': id_text,
        'Description': desc_text,
        'Details': det_text,
        'Picture': pic_text,
        'Notes': note_text,
    }


def quickie_modal(pif, mod_id, var_id, field):
    img_id = f'{mod_id}-{var_id}'.lower()
    img = pif.ren.img.find_path(img_id, prefix=field[0], pdir=config.ImgDir.VAR.top)
    modal = show_var_image(pif, None, img, '', '', '')
    if modal:
        return (f'''<br><span onclick="init_modal('v.{field}');" '''
                f'class="modalbutton">{pif.form.put_text_button(field)}</span>\n'
                f"{useful.fmt.modal('v.' + field, modal)}\n")
    return ''


# mbdata.ListType.LARGE mbdata.ListType.EDITOR listix
def do_model_list(pif, manitem, vsform, dvars, photogs):
    llistix = render.Listix(id='vars', section=[], container='vars')

    edit = vsform.display_type == mbdata.ListType.EDITOR.value and pif.is_allowed('a')
    credits = {x['photo_credit.name'].lower(): x['photographer.id']
               for x in pif.dbh.fetch_photo_credits_for_vars(
        path=config.ImgDir.VAR.rel, name=manitem.id, verbose=False)}
    prev = None
    if edit:  # pragma: no cover
        list_columns.append('Notes')
    for code in vsform.codes:
        lsec = render.Section(
            id=f'code_{code} dt_e', name=f'Code {code} Models', range=list(), switch=code != 1, colist=list_columns)
        lran = render.Range(id='ran', entry=[])
        for var_id in sorted(dvars.keys()):
            varitem = dvars[var_id]
            pif.ren.comment(varitem)
            if varitem._code == code:
                lran.entry.append(do_var_for_list(
                    pif, edit, manitem, varitem, vsform.attributes, vsform.varsels, prev, credits, photogs))
                prev = varitem

        lran.styles = {'Description': 'lefty'}
        if len(lran.entry):
            lsec.count = f'{len(lran.entry)} entr{"ies" if len(lran.entry) > 1 else "y"}'
            lsec.range.append(lran)
            llistix.section.append(lsec)

    llistix.footer = (related_casting_links(
        pif, manitem.id, url=f"/id/{manitem.id}/vars/?{mbdata.ListType.EDITOR if edit else mbdata.ListType.LARGE}=1") +
        '<br>' + useful.fmt.button("show as grid", f'/id/{manitem.id}/vars/'))
    return llistix


# mbdata.ListType.DETAIL listix
def do_model_detail(pif, manitem, vsform, dvars, photogs):
    mod_id = manitem.id
    llistix = render.Listix(id='vars', container='vars')

    credits = {x['photo_credit.name'].lower(): x['photographer.id']
               for x in pif.dbh.fetch_photo_credits_for_vars(path=config.ImgDir.VAR.rel, name=mod_id, verbose=False)}
    mack = sorted(pif.dbh.fetch_aliases(mod_id, type_id='mack'), key=lambda x: -x['alias.flags'])
    mack = mack[0]['alias.id'] if mack else 'All Models'

    if 1:  # mixed
        lsec = render.Section(
            id='dt_d', name=str(mack), range=list(),
            colist=detail_columns,
        )
        lran = render.Range(id='ran', styles={'Description': 'lefty'})
        lran.entry = [do_var_detail(pif, manitem, varitem, credits, vsform.varsels)
                      for var_id, varitem in sorted(dvars.items())]
        lsec.count = f'{len(lran.entry)} entr{"ies" if len(lran.entry) > 1 else "y"}'
        lsec.range.append(lran)
        llistix.section.append(lsec)

    else:
        for code in vsform.codes:
            lsec = render.Section(
                id=f'code_{code} dt_d', name=f'Code {code} Models', range=list(), switch=code != 1, colist=detail_columns)
            lran = render.Range(id='ran', entry=[])
            lran.entry = [do_var_detail(pif, manitem, varitem, credits, vsform.varsels)
                          for var_id, varitem in sorted(dvars.items()) if varitem._code == code]
            lran.styles = {'Description': 'lefty'}
            if len(lran.entry):
                lsec.count = f'{len(lran.entry)} entr{"ies" if len(lran.entry) > 1 else "y"}'
                lsec.range.append(lran)
                llistix.section.append(lsec)
    llistix.footer = related_casting_links(pif, mod_id, url=f"/id/{mod_id}/vars/?vdt=1")
    return llistix


# mbdata.ListType.DESCR listix
def do_model_descriptions(pif, manitem, vsform, dvars, photogs):
    mod_id = manitem.id

    mack = sorted(pif.dbh.fetch_aliases(mod_id, type_id='mack'), key=lambda x: -x['alias.flags'])
    mack = mack[0]['alias.id'] if mack else 'All Models'
    attrs = [x['attribute.attribute_name'] for x in pif.dbh.fetch_attributes(manitem.id)]

    def mk_hdr(x):
        if not x:
            return ''
        if '_' in x:
            return (x[0] + x[x.find('_') + 1]).upper()
        return x[0].upper() + x[1]

    columns = ['var', 'flags', 'base', 'body', 'deco', 'interior', 'wheels', 'windows', 'manufacture',
               'additional_text', 'base_name', 'base_number', 'base_scale', 'tool_id', 'production_id',
               'copyright', 'company_name', 'logo_type', 'base_reads', 'note', 'variation_type'] + attrs
    headers = ['var', 'Fl', 'Ba', 'Bo', 'De', 'In', 'Wh', 'Wi', 'Ma', 'AT', 'BN', 'B#', 'BS', 'TI', 'PI', 'CR', 'CN',
               'LT', 'BR', 'No', 'VT'] + [mk_hdr(x) for x in attrs]

    return render.Listix(id='vars', section=[render.Section(
        id='dt_d', name=str(mack), colist=columns, headers=headers, header='<br>' + ', '.join(columns),
        count=f'{len(dvars)} entr{"ies" if len(dvars) > 1 else "y"}',
        footer=related_casting_links(pif, mod_id, url=f"/id/{mod_id}/vars/?vdt=1"),
        range=[render.Range(id='ran', entry=[do_var_descriptions(pif, x) for _, x in sorted(dvars.items())])]
    )], container='vars')


def related_casting_links(pif, mod_id, url):
    var_id_set = set()
    related = set()
    for cr in pif.dbh.fetch_casting_relateds(section_id='single', mod_id=mod_id):
        if cr['casting_related.flags'] & config.Flag.CASTING_RELATED_SHARED:
            var_id_set.add(cr['casting_related.related_id'])
        else:
            related.add(cr['casting_related.related_id'])

    ostr = ''
    if var_id_set:
        ostr += 'Shares variation IDs with: ' + ', '.join(
            [useful.fmt.link(url, x) for x in sorted(var_id_set)])
        if related:
            ostr += '<br>'
    if related:
        ostr += 'Related castings: ' + ', '.join([useful.fmt.link(url, x) for x in sorted(related)])
    return ostr


# mbdata.ListType.CHECKLIST
def do_model_checklist(pif, manitem, vsform, dvars, photogs):
    pass


# mbdata.ListType.THUMBNAIL
def do_model_thumbnail(pif, manitem, vsform, dvars, photogs):
    llineup = render.Matrix(id='vars', section=[], container='vars')

    for code in vsform.codes:
        lsec = render.Section(id=f'code_{code} dt_g', name=f'Code {code} Models', switch=code != 1, columns=4)
        lran = render.Range(
            id='ran', styles={'Description': 'lefty'},
            entry=[render.Entry(data=varitem) for var_id, varitem in sorted(dvars.items()) if varitem._code == code],
        )
        if lran.entry:
            lsec.count = f'{len(lran.entry)} entries' if len(lran.entry) > 1 else '1 entry'
            while len(lran['entry']) < 4:
                lran.entry.append(render.Entry(text='', class_name='blank'))
            lsec.range.append(lran)
            llineup.section.append(lsec)

    return llineup.prep()


# mbdata.ListType.NORMAL
def do_model_grid(pif, manitem, vsform, dvars, photogs):
    llineup = render.Matrix(
        id='vars', footer='<br>' + useful.fmt.button("show as list", f'/id/{manitem.id}/vars/', args={'lrg': 1}),
        container='grid')

    for code in vsform.codes:
        lsec = render.Section(id=f'code_{code} dt_g', name=f'Code {code} Models', switch=code != 1, columns=4)
        lran = render.Range(
            id='ran', styles={'Description': 'lefty'},
            entry=[render.Entry(data=varitem) for var_id, varitem in sorted(dvars.items()) if varitem._code == code],
        )
        if lran.entry:
            lsec.count = f'{len(lran.entry)} entries' if len(lran.entry) > 1 else '1 entry'
            while len(lran.entry) < 4:
                lran.entry.append(render.Entry(text='', class_name='blank'))
            lsec.range.append(lran)
            llineup.section.append(lsec)

    return llineup.prep()


def reduce_vs(vs):
    varsel = []
    for x in sorted(vs.split(), reverse=True):
        if x in varsel or ':' in x and x[:x.find(':')] in varsel:
            continue
        if bracket_m := mbdata.bracket_re.search(x):
            pat = x[bracket_m.start():bracket_m.end()]
            for val in bracket_m.group('s').split(','):
                if '-' in val:
                    start, end = val.split('-', 1)
                    varsel.extend([x.replace(pat, str(y)) for y in range(int(start), int(end) + 1)])
                else:
                    varsel.append(x.replace(pat, val))
        else:
            varsel.append(x)
    return varsel


def save_model(pif, mod):
    for key in pif.form.keys(start='picture_id.'):
        if key[11:] == pif.form.get_str(key):
            useful.msg.write('pic', key[11:], 'clear')
            pif.dbh.update_variation({'picture_id': pif.form.get_str(key)}, {'mod_id': mod.id, 'var': ''})
        else:
            useful.msg.write('pic', key[11:], pif.form.get_str(key))
            pif.dbh.update_variation({'picture_id': pif.form.get_str(key)}, {'mod_id': mod.id, 'var': key[11:]})
    for key in pif.form.keys(start='var_sel.'):
        varsel = reduce_vs(pif.form.get_str(key))
        useful.msg.write('vs', key, pif.form.get_str(key), '/', varsel)
        pif.dbh.update_variation_selects_for_variation(mod.id, key[8:], varsel)
    for var in pif.form.roots(start='phcred.'):
        phcred = pif.form.get_str('phcred.' + var)
        if phcred:
            useful.msg.write('phcred', mod.id, var, f"'{phcred}'<br>")
            pif.ren.message(
                'Credit added: ', pif.dbh.write_photo_credit(phcred, config.ImgDir.VAR.rel, mod.id, var))
    phcred = pif.form.get_str('phcred')
    if phcred:
        useful.msg.write('phcred', mod.id, f"'{phcred}'<br>")
        pif.ren.message('Credit added: ', pif.dbh.write_photo_credit(phcred, config.ImgDir.MAN.rel, mod.id))
    attrs = {x['attribute_name']: x['id'] for x in pif.dbh.depref('attribute', pif.dbh.fetch_attributes(mod.id))}
    for key in pif.form.roots(end='.var'):
        pass  # save_variation(pif, mod, key) - keys are backwards!  argh
        attr_dict = pif.form.get_dict(start=key + '.')
        var_dict = {x: attr_dict.get(x, '') for x in detail_attributes + ['var']}
        det_dict = {attrs[x]: attr_dict[x] for x in attr_dict if x not in var_dict}
        # key of det_dict has to be attr.id, not attr.name
        var_dict['mod_id'] = mod.id

        useful.msg.write(
            'var_dict', var_dict,
            pif.dbh.write('variation', var_dict, {'mod_id': mod.id, 'var': key}, tag="UpdateVarEdit"))
        useful.msg.write('det_dict', det_dict, pif.dbh.update_details(mod.id, key, det_dict))
        # pif.dbh.write('variation', var_dict)
        # for attr in det_dict:
        #     pif.dbh.write('detail', {'mod_id': var_dict['mod_id'], 'var_id': var_dict['var'],
        #                   'attr_id': str(attributes[attr]['id']), 'description': det_dict[attr]})
        mod.recalc_description(pif)


def mangle_variation(pif, varitem, cats):
    vcats = varitem._catlist = sorted(set([x.vs_cat for x in varitem.vs] + varitem.category))
    varitem._code = 2 if any([x in cats and (cats[x]['flags'] & config.Flag.MODEL_CODE_2) for x in vcats]) else 1
    varitem.link = f'/id/{varitem.mod_id}/{varitem.var}/'
    pic_id = varitem.picture_id

    img = pif.ren.img.find_path([varitem.mod_id], nobase=True,
                                vars=pic_id if pic_id else varitem.var, prefix=mbdata.ImgSiz.SMALL.value)
    varitem._has_pic = bool(img)
    varitem._picture = (pif.ren.img.format_src(img, also={'title': varitem.var}) if img else
                        pif.ren.img.format_no_pic(True, mbdata.ImgSiz.SMALL.value))

    varitem._categories = sorted([cats[x]['name'] for x in vcats if x in cats])
    varitem.categories = '<br>'.join(sorted(set([cats[x]['name'] for x in vcats if x in cats])))
    return varitem


def do_var_for_dict(pif, manitem, var, attributes, varsels):
    # pic_id = var['picture_id']

    # infs = {'desc1': [], 'desc2': [], 'dets1': [], 'dets2': []}
    varkeys = list(var.__dict__.keys())
    ent = {d: getattr(var, d) for d in varkeys if getattr(var, d) and d in attributes and
           not (d.startswith('_') or d == 'category' or
           d in hidden_attributes or (d in note_attributes and d not in attributes))}
    ent['id'] = var.var
    ent['categories'] = ', '.join(var._categories)
    return ent


def do_model_json(pif, manitem, vsform, dvars, photogs):
    llineup = {'id': 'vars', 'section': []}

    for code in vsform.codes:
        lsec = {'id': f'code_{code}', 'name': f'Code {code} Models', 'entry': list()}
        for var_id in sorted(dvars.keys()):
            var = dvars[var_id]
            if var._code == code:
                lsec['entry'].append(do_var_for_dict(pif, manitem, var, vsform.attributes, vsform.varsels))

        if len(lsec['entry']):
            lsec['count'] = f'{len(lsec['entry'])} entries' if len(lsec['entry']) > 1 else '1 entry'
            llineup['section'].append(lsec)

    return json.dumps(llineup)


def do_model_csv(pif, manitem, vsform, dvars, photogs):
    out_file = StringIO()
    field_names = (['id'] + text_attributes + detail_attributes + [x['attribute_name'] for x in vsform.attr_recs] +
                   base_attributes + note_attributes + ['categories'])
    writer = csv.DictWriter(out_file, fieldnames=field_names)
    writer.writeheader()

    for code in vsform.codes:
        for var_id in sorted(dvars.keys()):
            var = dvars[var_id]
            if var._code == code:
                rec = do_var_for_dict(pif, manitem, var, vsform.attributes, vsform.varsels)
                writer.writerow(dict(zip(field_names, [rec.get(x, '') for x in field_names])))
    out_str = out_file.getvalue()
    out_file.close()
    return out_str


# def do_model_text(pif, manitem, vsform, fvars, photogs):
#     secs = self.run_thing(pif, self.show_section_text_list)
#     fmt = '[_] %(man)-8s  %(name)-48s  %(year)s\n'
#     return ''.join([''.join([fmt % y for y in x]) for x in secs])


def show_casting(pif, manitem):
    mod_id = manitem.id
    vsform = VarSearchForm(pif, manitem).read(pif.form)
    pif.ren.set_content_type(mbdata.ListType.get_mime_type(vsform.display_type))
    manitem._catdefs = categories = {x['id']: x for x in pif.dbh.fetch_categories()}
    cates = set()
    mvars = dict()
    fvars = dict()
    libdir = useful.fil.relpath(config.LibDir.MAN.rel, mod_id.lower()) if pif.is_allowed('u') else (
        '.' + config.INC_DIR)
    for varitem in retrieve_varitems(pif, mod_id, categories):
        varitem._dir = libdir
        varitem._lnk = (
            f'/upload/?d={varitem._dir}&m={varitem.mod_id}&v={varitem.var}' if pif.is_allowed('u') else
            f'/upload/?m={varitem.mod_id}&v={varitem.var}')
        cates.update(varitem._catlist)
        mvars[varitem.var] = varitem
        if vsform.model_match(varitem):
            fvars[varitem.var] = varitem
    # vsform.catdefs = manitem._catdefs

    form_values = vsform.make_values(mvars)
    form_values['category'] = list(cates)
    # hide private?
    photogs = [(x['id'], x['name']) for x in pif.dbh.fetch_photographers()]
    phcred = pif.dbh.fetch_photo_credit(config.ImgDir.MAN.rel, mod_id)

    formatter = {
        mbdata.ListType.NORMAL.value: do_model_grid,
        mbdata.ListType.LARGE.value: do_model_list,
        mbdata.ListType.DETAIL.value: do_model_detail,
        mbdata.ListType.DESCR.value: do_model_descriptions,
        mbdata.ListType.EDITOR.value: do_model_list,
        # mbdata.ListType.ADMIN.value: do_model_editor,
        mbdata.ListType.CHECKLIST.value: do_model_checklist,
        mbdata.ListType.THUMBNAIL.value: do_model_thumbnail,
        # mbdata.ListType.TEXT.value:
        mbdata.ListType.CSV.value: do_model_csv,
        mbdata.ListType.JSON.value: do_model_json,
    }

    llineup = formatter.get(vsform.display_type, do_model_grid)(pif, manitem, vsform, fvars, photogs)
    if mbdata.ListType.get_mime_type(vsform.display_type) != 'text/html':
        return llineup

    img = pif.ren.img.format_required(mod_id, largest=mbdata.ImgSiz.MEDIUM.value, pdir=config.ImgDir.MAN.top)
    phcred = phcred.get('photographer.id', '') if phcred else ''

    footer = ''
    if pif.is_allowed('a'):  # pragma: no cover
        footer += pif.form.put_button_input('list', mbdata.ListType.LARGE.value)
        if vsform.display_type in (mbdata.ListType.LARGE.value, mbdata.ListType.EDITOR.value,):
            img += f'<div class="{bgclass(phcred)}">Credit: '
            img += pif.form.put_select("phcred", photogs, selected=phcred, blank='') + '</div>'
            footer += pif.form.put_button_input('save')
        footer += useful.fmt.button("add", '/mass/var/', args={'mod_id': mod_id})
        footer += useful.fmt.button("casting", useful.fmt.editor_link('casting', id=mod_id))
        footer += useful.fmt.button("recalc", f'/id/{mod_id}/recalc/')
    if pif.is_allowed('u'):  # pragma: no cover
        footer += useful.fmt.button("upload", '/upload/', args={'d': libdir, 'm': mod_id})
        footer += useful.fmt.button("pictures", '/traverse/', args={'d': libdir})

    # ------- render ------------------------------------

    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.increment_select_js +
                           pif.ren.toggle_display_js + pif.ren.modal_js)
    pif.ren.set_button_comment(pif, {'man': mod_id, 'var_id': vsform.varl})
    context = {
        'image': img,
        'notes': manitem.notes.replace(';', '; '),
        'llineup': llineup,
        'footer': footer,
        'search_object': vsform.show_search_object(),
        'verbose': vsform.verbose,
        'show_as_list': vsform.display_type in (
            mbdata.ListType.LARGE.value, mbdata.ListType.EDITOR.value,
            mbdata.ListType.DETAIL.value, mbdata.ListType.DESCR.value),
        'mod_id': mod_id,
        'var_search_form': vsform.write(pif, form_values),
        'var_search_visible': pif.form.put_button_input_visibility("varsearch", True),
    }
    return pif.ren.format_template('vars.html', **context)


def get_man_id(pif):
    return ''


@basics.cgi_page
def cgi_main(pif):
    if pif.form.get_bool('random'):
        man_id, var_id = pif.dbh.fetch_variation_random()
        raise useful.Redirect(f'/id/{man_id}/{var_id}/')
    man_id = get_man_id(pif) if pif.form.get_bool('mbusa') else pif.form.get_id('mod')
    var_id = pif.form.get_id('var')
    return main(pif, man_id, var_id)


def main(pif, man_id, var_id=None):
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/database/#id', 'By ID')
    pif.ren.hierarchy_append(f'/id/{man_id}/', man_id)
    pif.ren.hierarchy_append(f'/id/{man_id}/vars/', 'Variations')

    man = {}
    if man_id:
        man = pif.dbh.fetch_casting(man_id, extras=True)
        if not man:
            man = pif.dbh.fetch_casting_by_alias(man_id, extras=True)

    if man and var_id:
        return single_variation(pif, man, var_id)
    elif man:
        return variation_list(pif, man)
    raise useful.SimpleError("Can't find requested information.  Please try something else.", status=404)


def variation_list(pif, man):
    manitem = models.ManItem(man)
    pif.ren.title = f'{manitem.casting_type} {manitem.id}: {manitem.name} - Variations'
    if pif.form.has("save"):
        save_model(pif, manitem)
    elif pif.form.has('recalc'):
        manitem.recalc_description(pif)
    # mbdata.ListType.TEXT.value
    # mbdata.ListType.CSV.value
    # mbdata.ListType.JSON.value
    return show_casting(pif, manitem)


def action(pif, manitem, var_id):
    edit = addnew = False
    if pif.form.has("delete"):
        delete_variation(pif, manitem.id, None)
        var_id = ''
    elif pif.form.has("save"):
        var_id = pif.form.get_str('ovar')
        save_variation(pif, manitem, var_id)
        var_id = ''
    elif pif.form.has("add"):
        var_id = var_id or 'unset'
        edit = addnew = True
    elif pif.form.has(mbdata.ListType.EDITOR.value):
        edit = True
    elif pif.form.has("rmpic"):
        remove_picture(pif, manitem.id, var_id)
    elif pif.form.has("promote"):
        imglib.promote_picture(pif, manitem.id, var_id)
    return var_id, edit, addnew


def single_variation(pif, man, var_id):
    manitem = models.ManItem(man)
    manitem._catdefs = dict()
    pif.ren.hierarchy_append(f'/id/{manitem.id}/{var_id}/', var_id)

    var_id = manitem.normalize_var_id(var_id)
    pif.ren.title = f'{manitem.casting_type} {manitem.id}: {manitem.name} - Variation {var_id}'

    var_id, edit, addnew = action(pif, manitem, var_id)

    if var_id:
        return show_single_variation(pif, manitem, var_id, edit=edit, addnew=addnew)
    return show_casting(pif, manitem)


# ----- vsearch -------------------------------------------


@basics.cgi_page
def cgi_run_var_search(pif):

    if not pif.form.has('ask'):
        return var_search(pif)

    mod_id = pif.form.get_str('id')
    model = pif.dbh.fetch_casting(mod_id)
    if not model:
        raise useful.SimpleError("That is not a recognized model ID.", status=404)
    manitem = models.ManItem(model)
    vsform = VarSearchForm(pif, manitem).read(pif.form)
    pif.ren.title = f'Search {manitem.id} Variations'

    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.increment_select_js + pif.ren.modal_js)
    pif.ren.set_button_comment(pif, keys={'man': 'id'})
    context = {
        'verbose': vsform.verbose,
        'vsform': vsform.write(pif, vsform.make_values(vsform.mvars)),
        'id': mod_id,
    }
    return pif.ren.format_template('vsearchask.html', **context)


vfields = {'base': 'text_base', 'body': 'text_body', 'interior': 'text_interior', 'wheels': 'text_wheels',
           'windows': 'text_windows', 'with': 'text_with', 'text': 'text_text',
           'cat': 'category', 'date': 'date', 'area': 'area', 'note': 'note'}
cfields = {'casting': 'rawname'}


def get_codes(pif):
    codes = pif.form.get_list('codes')
    for code in codes:
        if code not in "12":
            return None
    return codes


# vsearch.cgi?body=&windows=&cat=&base=wheelstrip&interior=&wheels=&casting=&codes=3&start=100
def var_search(pif):
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append(pif.request_uri, 'Variation Search')
    pif.ren.title = 'Models matching: ' + ' '.join(pif.form.search('query'))
    varsq = {vfields[x]: pif.form.search(x) for x in vfields}
    castq = {cfields[x]: pif.form.search(x) for x in cfields}
    codes = get_codes(pif)
    if codes is None:
        raise useful.SimpleError("This submission was not created by the form provided.", status=406)
    pif.ren.set_button_comment(pif, keys={'casting': 'casting', 'base': 'base', 'body': 'body',
                                          'interior': 'interior', 'wheels': 'wheels', 'windows': 'windows'})

    pif.ren.comment('varsq', varsq, 'castq', castq, 'codes', codes)
    mods = pif.dbh.fetch_variation_query(varsq, castingq=castq, codes=codes)
    mods.sort(key=lambda x: x['v.mod_id'] + '-' + x['v.var'])
    nmods = len(mods)

    start = pif.form.get_int('start')
    mods = mods[start:start + mbdata.modsperpage]
    sect = pif.dbh.fetch_sections(page_id=pif.page_id)[0]
    qf = pif.form.reformat(vfields) + '&' + pif.form.reformat(cfields)
    if pif.ren.verbose:
        qf += '&verbose=1'
    for code in codes:
        qf += f'&codes={code}'

    def prep_mod(mdict):
        mdict['img'] = pif.ren.img.format_required(
            mdict['v.mod_id'], prefix=mbdata.ImgSiz.SMALL.value, nobase=True,
            vars=mdict.get('v.picture_id') or mdict['v.var'])
        mdict['link'] = f"/id/{mdict['v.mod_id']}/{mdict['v.var']}/"
        mdict['name'] = mdict['base_id.rawname'].replace(';', ' ')
        mdict['shown_id'] = f'{mdict["v.mod_id"]}-{mdict["v.var"]}'
        mdict['description'] = mdict['v.text_description']
        return mdict

    llineup = render.Matrix(
        note=f'{nmods} variations found matching search', columns=4, tail=['', ''], container='grid', section=[
            render.Section(section=sect, columns=4, range=[
                render.Range(entry=[render.Entry(data=prep_mod(x)) for x in mods])])])
    if start > 0:
        llineup.tail[1] += useful.fmt.button(
            "previous", f'/id/vars/?start={max(start - mbdata.modsperpage, 0)}&{qf}') + ' '
    if start + mbdata.modsperpage < nmods:
        llineup.tail[1] += useful.fmt.button(
            "next", f'/id/vars/?start={min(start + mbdata.modsperpage, nmods)}&{qf}')

    return pif.ren.format_template('vsearch.html', matrix=llineup.prep())


# ----- commands ------------------------------------------


def move_variation(pif, old_mod_id, old_var_id, new_mod_id, new_var_id, *args, **kwargs):  # pragma: no cover
    verbose = False
    if pif.argv:
        useful.msg.write('move_variation', old_mod_id, old_var_id, new_mod_id, new_var_id)
        verbose = True
        pif.dbh.set_verbose(True)
    if old_mod_id == new_mod_id and old_var_id == new_var_id:
        useful.msg.write('no change')
        return
    pif.dbh.update_variation({'mod_id': new_mod_id, 'var': new_var_id, 'imported_var': new_var_id},
                             {'mod_id': old_mod_id, 'var': old_var_id}, verbose=verbose)
    pif.dbh.update_variation({'picture_id': ''}, {'mod_id': old_mod_id, 'picture_id': old_var_id}, verbose=verbose)

    # This will take some work.
    old_attrs = pif.dbh.depref('attribute', pif.dbh.fetch_attributes(old_mod_id))
    old_attrs = {x['attribute_name']: x for x in old_attrs}
    new_attrs = pif.dbh.depref('attribute', pif.dbh.fetch_attributes(new_mod_id))
    new_attrs = {x['attribute_name']: x for x in new_attrs}
    useful.msg.write(old_attrs)
    useful.msg.write(new_attrs)
    details = pif.dbh.fetch_details(old_mod_id, old_var_id, nodefaults=True).get(old_var_id, {})
    for detail in details:
        if detail in new_attrs:
            new_att_id = new_attrs[detail]['id']
            old_att_id = old_attrs[detail]['id']
            pif.dbh.update_detail({'attr_id': new_att_id, 'mod_id': new_mod_id, 'var_id': new_var_id},
                                  {'attr_id': old_att_id, 'mod_id': old_mod_id, 'var_id': old_var_id})
        else:
            useful.msg.write(f'cannot transfer {detail}="{details[detail]}"')

    pif.dbh.write('variation_select', {'mod_id': new_mod_id, 'var_id': new_var_id},
                  where=f"var_id='{old_var_id}' and mod_id='{old_mod_id}'",
                  modonly=True, verbose=verbose, tag='MoveVar')
    rename_variation_pictures(pif, old_mod_id, old_var_id, new_mod_id, new_var_id)


def swap_variations(pif, mod_id=None, var1=None, var2=None, *args, **kwargs):
    if not mod_id or not var1 or not var2:
        return
    rename_variation(pif, mod_id, var1, var1 + 'x')
    rename_variation(pif, mod_id, var2, var1)
    rename_variation(pif, mod_id, var1 + 'x', var2)


def copy_variation(pif, mod_id, old_var_id, new_var_id, *args, **kwargs):  # pragma: no cover
    # verbose = False
    if pif.argv:
        useful.msg.write('copy_variation', mod_id, old_var_id, new_var_id)
    if old_var_id == new_var_id:
        return

    var = pif.dbh.fetch_variation(mod_id, old_var_id)
    if var:
        var = pif.dbh.depref('variation', var)
        var['imported_var'] = new_var_id
        pif.dbh.insert_variation(mod_id, new_var_id, var)


def run_search_command(pif, args):
    mods = pif.dbh.fetch_variations(args[0])
    mods.sort(key=lambda x: x['variation.var'])
    for mod in mods:
        useful.msg.write('%(mod_id)-8s|%(var)-5s|%(imported_from)-8s|%(text_description)-s' %
                         pif.dbh.depref('variation', mod))


def verify(pif, flag, mod_id, *var_ids):
    # need to read the old flags and modify
    flag = (config.Flag.MODEL_VARIATION_VERIFIED if flag == 'v' else
            config.Flag.MODEL_VARIATION_VERIFIED | config.Flag.MODEL_ID_INCORRECT if flag == 'i' else 0)
    var = {'variation.mod_id': mod_id, 'flags': flag}
    for var_id in var_ids:
        print('verify', mod_id, var_id)
        var['variation.var'] = var_id
        pif.dbh.update_variation_bare(var)


def add_value(pif, mod_id=None, var_id=None, attribute=None, *args):
    value = ' '.join(args)
    mod = pif.dbh.fetch_casting(mod_id)
    if not mod:
        print(mod_id, 'not found')
        return
    attrs = {x['attribute_name']: x for x in pif.dbh.depref('attribute', pif.dbh.fetch_attributes(mod_id))}
    if attribute not in (base_attributes + detail_attributes + list(attrs.keys())):
        print(attribute, 'not found')
        return
    attr = attrs.get(attribute)
    vars = {x['var']: x for x in pif.dbh.depref('variation', pif.dbh.fetch_variations(mod_id))}
    # var = {}
    if var_id == 'default':
        var_id = ''
        var_id_list = []
    elif var_id == 'all':
        var_id = '*'
        var_id_list = [x for x, y in vars.items() if not y.get(attribute)]
    elif var_id == 'force':
        var_id = '*'
        var_id_list = list(vars.keys())
    elif ',' in var_id:
        var_id_list = var_id.split(',')
        for x in var_id_list:
            if x not in vars:
                raise useful.SimpleError(f'{var_id} not found', status=404)

    print(mod_id, var_id_list, attribute, attr['id'] if attr else None, '=>', value)
    if var_id:
        for var_id in var_id_list:
            new_value = vars[var_id][value[1:]] if value.startswith('&') else value
            if attribute in base_attributes + detail_attributes and var_id:
                pif.dbh.update_variation({attribute: new_value}, {'mod_id': mod_id, 'var': var_id})
            else:
                print(pif.dbh.add_or_update_detail(
                    {'description': new_value, 'mod_id': mod_id, 'var_id': var_id, 'attr_id': attr['id']},
                    {'mod_id': mod_id, 'var_id': var_id, 'attr_id': attr['id']}, verbose=False))
    else:
        print(pif.dbh.add_or_update_detail(
            {'description': value, 'mod_id': mod_id, 'var_id': var_id, 'attr_id': attr['id']},
            {'mod_id': mod_id, 'var_id': var_id, 'attr_id': attr['id']}, verbose=False))
    pif.dbh.make_man_item(mod).recalc_description(pif)


def list_variations(pif, mod_id=None, var_id=None, *args, **kwargs):
    if not mod_id:
        return
    if var_id:
        var = pif.dbh.depref('variation', pif.dbh.fetch_variation(mod_id, var_id))
        if var:
            fmt = pif.dbh.preformat_results(var.items())
            for item in sorted(var[0].items()):
                print(fmt % item)
    else:
        for variation in pif.dbh.depref('variation', pif.dbh.fetch_variations(mod_id)):
            useful.msg.write('%5s: %s' % (variation['var'], variation['text_description']))


def list_variation_pictures(pif, start=None, end=None, *args, **kwargs):
    # very similar to do_var_detail(pif, manitem, attributes, credits)

    def mk_star(has_thing):
        return 'X' if has_thing else '-'

    fmt_str = (
        '%(ID)-12s %(Cat)-8s %(Ty)-5s %(Cr)-4s %(Pic)-5s|%(De)s %(Ba)s %(Bo)s %(In)s %(Wh)s %(Wi)s|%(T)s %(S)s %(M)s '
        '%(L)s|%(Description)s')
    mod_ids = sorted(pif.dbh.fetch_casting_ids())
    if not start:
        start = mod_ids[0]
        end = mod_ids[-1]
    elif not end:
        end = start
    row = {
        'ID': 'ID',
        'Description': 'Description',
        'Cat': 'Cat',
        'Ty': 'Type',
        'Cr': 'Cred',
        'Pic': 'Pic',
        'De': 'D',
        'Ba': 'B',
        'Bo': 'B',
        'In': 'I',
        'Wh': 'W',
        'Wi': 'W',
        'T': 'T',
        'S': 'S',
        'M': 'M',
        'L': 'L',
    }
    useful.msg.write(fmt_str % row)
    for mod_id in mod_ids[mod_ids.index(start):mod_ids.index(end) + 1]:
        useful.msg.write(
            '--------------------------------------+-----------+-------+-------------------------------------------')
        mod = pif.dbh.fetch_casting(mod_id)
        phcred = pif.dbh.fetch_photo_credit(path=config.ImgDir.MAN.rel, name=mod_id, verbose=False)
        row = {
            'ID': mod['id'],
            'Description': mod['name'],
            'Cat': 'not made' if not mod['made'] else '',
            'Ty': mod['model_type'],
            'Cr': phcred['photographer.id'] if phcred else '',
            'Pic': '',
            'De': ' ',
            'Ba': ' ',
            'Bo': ' ',
            'In': ' ',
            'Wh': ' ',
            'Wi': ' ',
        }
        row.update(check_picture_sizes(config.ImgDir.MAN.top, mod_id + '.jpg', mk_star))
        useful.msg.write(fmt_str % row)
        credits = {x['photo_credit.name'].lower(): x['photographer.id']
                   for x in pif.dbh.fetch_photo_credits_for_vars(
            path=config.ImgDir.VAR.rel, name=mod_id, verbose=False)}
        categories = {x.id: x for x in pif.dbh.fetch_categories()}
        for var in pif.dbh.fetch_variations(mod_id):
            varitem = mangle_variation(pif, pif.dbh.make_var_item(var), categories)
            pic_id = varitem.picture_id if varitem.picture_id else varitem.var
            varsel = pif.dbh.fetch_variation_selects(varitem.mod_id, varitem.var)
            phcred = credits.get(varitem.pic_file_name, '')
            ty_var, is_found, has = mbmods.calc_var_pics(pif, varitem)
            cat_v = set(varitem.category.split())
            cat_vs = set([x['category'] for x in varsel])
            cat = ' '.join(cat_v) + ('/' + ' '.join(cat_vs)) if cat_v != cat_vs else ''
            row = {
                'ID': varitem.mod_id + '-' + varitem.var,
                'Description': varitem.text_description,
                'Cat': cat,
                'Ty': mbdata.var_type_names.get(ty_var, ty_var),
                'Cr': phcred,
                'Pic': varitem.picture_id,
            }
            row.update({mbdata.AttrInfo.text_short_titles()[k]: mk_star(has[k]) for k in has})
            row.update(check_picture_sizes(config.ImgDir.VAR.top, varitem.mod_id + '-' + pic_id + '.jpg', mk_star))
            # for sz in mbdata.ImgSiz.sizes():
            #     row[sz.upper()] = mk_star(
            #         os.path.exists(useful.fil.relpath('.', config.ImgDir.VAR.top, sz + '_' + varitem.pic_file_name +
            #                           '.jpg')))
            useful.msg.write(fmt_str % row)


def check_picture_sizes(pdir, root, mk_star):
    exists = [os.path.exists(useful.fil.relpath('.', pdir, f'{sz}_{root}').lower()) for sz in mbdata.ImgSiz.sizes()]
    ret = {'_any': any(exists)}
    ret.update(dict(zip([x.upper() for x in mbdata.ImgSiz.sizes()], [mk_star(x) for x in exists])))
    return ret


def fix_variation_type(pif, start=None, end=None, *args, **kwargs):
    # very similar to do_var_detail(pif, manitem, attributes, credits)

    mod_ids = sorted(pif.dbh.fetch_casting_ids())
    if not start:
        start = mod_ids[0]
        end = mod_ids[-1]
    elif not end:
        end = start
    for mod_id in mod_ids[mod_ids.index(start):mod_ids.index(end) + 1]:
        # mod = pif.dbh.fetch_casting(mod_id)
        for var in pif.dbh.make_var_items(pif.dbh.fetch_variations(mod_id)):
            wheres = pif.dbh.make_where(var.__dict__, cols=['mod_id', 'var'])
            ty_var = mbmods.calc_var_type(pif, var)
            if ty_var != var.variation_type:
                useful.msg.write('vt', var.mod_id, var.var, ty_var)
                # pif.dbh.update_variation({'varation_type': ty_var}, {'mod_id': var.mod_id, 'var': var.var})
                pif.dbh.write('variation', {'variation_type': ty_var}, wheres, modonly=True, tag='FixVarType')
            if bool(ty_var == '2') != bool(var.flags & config.Flag.MODEL_CODE_2):
                useful.msg.write('fl', var.mod_id, var.var, ty_var)
                pif.dbh.update_flag_sets(
                    'variation', mask=config.Flag.MODEL_CODE_2, enable=ty_var == '2', where=wheres, tag='UpdateC2')


def list_photo_credits(pif, photog_id=None):
    start = end = None
    # hide private?
    photogs = [photog_id] if photog_id else sorted([x['id'] for x in pif.dbh.fetch_photographers()])
    # photogs = [photog_id] if photog_id else sorted([x.photographer.id
    #                   for x in pif.dbh.fetch_photographers(config.Flag.ITEM_HIDDEN)])
    totals = {x: 0 for x in photogs}
    totals['mod_id'] = totals['main'] = totals['count'] = totals['model_type'] = ''
    fmt_str = '%(mod_id)-6s %(model_type)2s %(main)-4s %(count)7s | ' + ' '.join(['%%(%s)7s' % x for x in photogs])
    headers = {'mod_id': '', 'main': 'Main', 'count': 'Total', 'model_type': 'MT'}
    headers.update({x: x for x in photogs})
    useful.msg.write(fmt_str % headers)
    mod_ids = sorted(pif.dbh.fetch_casting_ids())
    if not start:
        start = mod_ids[0]
        end = mod_ids[-1]
    elif not end:
        end = start
    for mod_id in mod_ids[mod_ids.index(start):mod_ids.index(end) + 1]:
        mod = pif.dbh.fetch_casting(mod_id)
        main_phcred = pif.dbh.fetch_photo_credit(path=config.ImgDir.MAN.rel, name=mod_id, verbose=False)
        credits = {x['photo_credit.name'].lower(): x['photographer.id']
                   for x in pif.dbh.fetch_photo_credits_for_vars(
            path=config.ImgDir.VAR.rel, name=mod_id, verbose=False)}
        row = {x: 0 for x in photogs}
        row['mod_id'] = mod_id
        row['model_type'] = mod['model_type']
        row['main'] = main_phcred['photographer.id'] if main_phcred else ''
        row['count'] = 0
        for var in pif.dbh.depref('variation', pif.dbh.fetch_variations(mod_id)):
            if var['picture_id']:
                continue
            ty_var, is_found, has = mbmods.calc_var_pics(pif, var)
            if mbdata.var_type_names.get(ty_var, ty_var) == 'C2':
                continue
            phcred = credits.get(f"{var['mod_id']}-{var['var']}".lower(), '')
            row['count'] += 1
            if phcred in photogs:
                row[phcred] += 1
                totals[phcred] += 1
        for ph in photogs:
            if row[ph] == row['count']:
                row[ph] = 'all'
        useful.msg.write(fmt_str % row)
    useful.msg.write(fmt_str % totals)


def count_photo_credits(pif):
    pass
    # pc = pif.dbh.fetch('photographer', left_joins=[('photo_credit', 'casting.make=vehicle_make.id')]
    # def fetch(self, table_name, args=None, left_joins=None, columns=None, extras=False, where=None, group=None,
    #           order=None, one=False, distinct=False, limit=None, tag='Fetch', verbose=False):
    # )


def info(pif, fields=None, mod_id=None, var_id=None, *args, **kwargs):
    if not mod_id:
        return
    fields = fields.split(',') if (fields and fields != '.') else []
    if var_id:
        variation = pif.dbh.depref('variation', pif.dbh.fetch_variation(mod_id, var_id))
        if variation:
            if fields:
                useful.msg.write('|'.join([str(variation[f]) for f in fields]))
            else:
                useful.msg.write('|'.join([str(variation[f]) for f in sorted(variation.keys())]))
    else:
        for variation in pif.dbh.depref('variation', pif.dbh.fetch_variations(mod_id)):
            if fields:
                useful.msg.write('|'.join([str(variation[f]) for f in fields]))
            else:
                useful.msg.write('|'.join([str(variation[f]) for f in sorted(variation.keys())]))


def add_variation(pif, mod_id=None, var_id=None, *args, **kwargs):  # pragma: no cover
    if mod_id and var_id:
        mod = pif.dbh.make_man_item(pif.dbh.fetch_casting(mod_id))
        if mod:
            new_var = {'body': ' '.join(args), 'imported_from': 'cl', 'imported_var': var_id}
            new_var.update(kwargs)
            var = pif.dbh.fetch_variation(mod_id, var_id)
            if var:
                print('That variation already exists!', mod_id, var_id)
            else:
                pif.dbh.insert_variation(mod_id, var_id, new_var)
                mod.recalc_description(pif)


def fix_var(pif):
    for mod_id in pif.dbh.fetch_casting_ids():
        for var in pif.dbh.fetch_variations_bare(mod_id):
            print(var['variation.mod_id'], var['variation.var'])
            rec = {
                'base': var['variation.base'].strip(),
                'body': var['variation.body'].strip(),
                'deco': var['variation.deco'].strip(),
                'interior': var['variation.interior'].strip(),
                'windows': var['variation.windows'].strip(),
            }
            where = {
                'mod_id': var['variation.mod_id'],
                'var': var['variation.var'],
            }
            pif.dbh.update_variation(rec, where)


def check_mod_data(pif):
    variation_id_sets = create_var_id_sets(pif)
    mods = pif.dbh.fetch_casting_list()
    modd = {x['casting.id']: x for x in mods}
    ret = False
    for modset in variation_id_sets:
        for mod in modset[1:]:
            if modd[mod]['casting.variation_digits'] != modd[modset[0]]['casting.variation_digits']:
                print('vardig mismatch:', mod, modd[mod]['casting.variation_digits'], modset[0],
                      modd[modset[0]]['casting.variation_digits'])
                ret = True
    return ret


def create_var_id_sets(pif, mod_id=None):
    crs = pif.dbh.fetch_casting_relateds(section_id='single', mod_id=mod_id)
    crs = [sorted([x['casting_related.model_id'], x['casting_related.related_id']])
           for x in crs if x['casting_related.flags'] & 2]
    cr_d = {}
    seen = []
    for cr in crs:
        if cr[0] not in seen or cr[1] not in seen:
            cr_d.setdefault(cr[0], set())
            cr_d[cr[0]].add(cr[0])
            cr_d[cr[0]].add(cr[1])
            seen.extend(cr)
    return sorted([sorted(x) for x in cr_d.values()])


def get_vars(pif, mod_ids):
    varlist = []
    for mod_id in mod_ids:
        varlist.extend(pif.dbh.fetch_variations(mod_id))
    return varlist


def check_var_cats(pif, *mod_id_list):
    db_cats = set([x.id for x in pif.dbh.fetch_categories()])
    variation_id_sets = create_var_id_sets(pif)
    mods = pif.dbh.fetch_casting_list()
    mods.sort(key=lambda x: x['casting.id'])
    for mod in mods:
        mod_id = mod['casting.id']
        if mod_id_list and mod_id not in mod_id_list:
            continue
        mod_ids = [mod_id]
        for modset in variation_id_sets:
            if modset[0] == mod_id:
                mod_ids = modset
                break
            if mod_id in modset:
                mod_ids = []
                break
        if not mod_ids:
            continue
        varlist = get_vars(pif, mod_ids)
        id_nums = set()
        for var in varlist:
            vid = var['variation.var']
            varsels = pif.dbh.fetch_variation_selects(mod_id, vid)
            vs_cats = set([x['category'] for x in varsels])
            cats = set(var['variation.category'].split())
            if cats - db_cats:
                print('unknown cat', mod_id, vid, var['variation.category'], '-', cats - db_cats)
            if cats - vs_cats:
                print('orphan cat', mod_id, vid, var['variation.category'], '-', cats - vs_cats)
        missing = []
        if id_nums:
            for vid in range(1, max(id_nums)):
                if vid not in id_nums:
                    missing.append(str(vid))
        if missing:
            print(mod_id, ':', ', '.join(missing))


def check_var_data(pif, *mod_id_list):
    db_cats = set([x['id'] for x in pif.dbh.fetch_category_counts()])
    mods = pif.dbh.make_man_items(pif.dbh.fetch_casting_list())
    mods.sort(key=lambda x: x.id)
    for mod in mods:
        mod_id = mod.id
        if mod_id_list and mod_id not in mod_id_list:
            continue
        mod_ids = [mod_id]
        varlist = get_vars(pif, mod_ids)
        var_id_list = [var['variation.var'].lower() for var in varlist if not var['variation.picture_id']]
        id_nums = set()
        for var in varlist:
            vid = var['variation.var']
            if var['variation.picture_id'] and var['variation.picture_id'].lower() not in var_id_list:
                print('*** picture_id', mod_id, vid, var['variation.picture_id'])
            nid = mod.normalize_var_id(vid)
            cats = set(var['variation.category'].split())
            if nid != vid:
                print('*** id mismatch', mod_id, vid, nid)
            if cats - db_cats:
                print('cat', mod_id, vid, var['variation.category'])
            if not vid[0].isdigit():
                continue
            while not vid[-1].isdigit():
                vid = vid[:-1]
            id_nums.add(int(vid))
        missing = []
        if id_nums:
            for vid in range(1, max(id_nums)):
                if vid not in id_nums:
                    missing.append(str(vid))
        if missing:
            print(mod_id, ':', ', '.join(missing))


def check_det_data(pif):
    vars = pif.dbh.fetch_variations_bare()
    dets = pif.dbh.fetch_details_bare()
    var_ids = [x['variation.mod_id'] + '-' + x['variation.var'] for x in vars]
    for det in dets:
        dvid = det['detail.mod_id'] + '-' + det['detail.var_id']
        if det['detail.var_id'] and dvid not in var_ids:
            print(det)
            for vid in var_ids:
                if vid.lower() == dvid.lower():
                    print(vid)


def show_cats(pif, *mod_ids):
    fmt = '%-12s %-8s %-12s %-12s'
    print(fmt % ('Mod ID', 'Var', 'From Var', 'From VS'))
    for mod_id in mod_ids:
        vars = pif.dbh.fetch_variations(mod_id)
        for var in vars:
            print(fmt % (var['variation.mod_id'], var['variation.var'],
                         ' '.join(sorted(var['variation.category'].split(' '))),
                         ' '.join(sorted(set([x['variation_select.category'] for x in var['vs']])))))


def check_tilley_credits(pif):
    mans = imglib.get_tilley_file(pif)
    dn = config.LibDir.MAN.rel
    for man in sorted(mans):
        # print(man, ':')
        targs = [(x, os.stat(x).st_size, ) for x in glob.glob(config.ImgDir.VAR.rel + '/l_' + man + '-*.*')]
        credits = {config.ImgDir.VAR.rel + '/l_' + x['photo_credit.name'] + '.jpg': x['photographer.id']
                   for x in pif.dbh.fetch_photo_credits_for_vars(config.ImgDir.VAR.top, man)}
        for pref in mans[man]:
            fl = glob.glob(dn + man + '/' + pref + '*.jpg')
            if not fl:
                print('!', man, pref)
                continue
            for fn in fl:
                ssize = os.stat(fn).st_size
                for tf in targs:
                    if tf[1] == ssize and filecmp.cmp(tf[0], fn) and credits.get(tf[0] != 'DT'):
                        print('x', man, tf[0], credits.get(tf[0], ''))


def copy_attribute(pif, mod_id, from_attribute, to_attribute):
    table_data = pif.dbh.get_table_data('variation')
    attrs = {x['attribute_name']: x['id'] for x in pif.dbh.depref('attribute', pif.dbh.fetch_attributes(mod_id))}
    attr_id = 0 if to_attribute in table_data.columns else attrs[to_attribute]
    for varitem in pif.dbh.fetch_variations_deconstructed(mod_id):
        varitem = mangle_variation(pif, pif.dbh.make_var_item(*varitem), {})
        if to_attribute in table_data.columns:
            pif.dbh.update_variation_bare({'variation.mod_id': varitem.mod_id, 'variation.var': varitem.var,
                                           'variation.' + to_attribute: varitem.get_attr(from_attribute)})
        else:
            pif.dbh.update_detail({'description': varitem.get_attr(from_attribute)},
                                  {'mod_id': varitem.mod_id, 'var_id': varitem.var, 'attr_id': attr_id})


def copy_base(pif, mod_id, old_var_id, *new_var_ids):
    print('copy base:', mod_id, 'from', old_var_id, 'to', new_var_ids)
    mod = pif.dbh.make_man_item(pif.dbh.fetch_casting(mod_id, extras=True))
    if mod:
        for new_var_id in new_var_ids:  # yes, i'm lazy, why do you ask?
            var_dict = pif.dbh.depref('variation', pif.dbh.fetch_variation_bare(mod_id, new_var_id))
            if var_dict:
                var_dict = copy_base_info(pif, mod_id, var_dict[0], old_var_id)
                del var_dict['imported']
                print(pif.dbh.write('variation', var_dict, tag='CopyBase'))
        mod.recalc_description(pif)


def copy_base_info(pif, mod_id, var_dict, old_var_id):
    other_var = pif.dbh.depref('variation', pif.dbh.fetch_variation_bare(mod_id, old_var_id))
    if other_var:
        other_var = other_var[0]
        useful.msg.write('copying base info', mod_id, var_dict['var'], old_var_id)
        for attr in base_attributes + ['logo_type']:
            if not var_dict.get(attr):
                var_dict[attr] = other_var[attr] or ''
    return var_dict


def check_attributes(pif, *attr_names):
    if not attr_names:
        attr_names = sorted(set([x['attribute.attribute_name'] for x in pif.dbh.fetch_attributes_by_name()]))
    for attr_name in attr_names:
        mod_ids = [x['attribute.mod_id'] for x in pif.dbh.fetch_attributes_by_name(attr_name)]
        print(f"{len(mod_ids)} {attr_name} ({', '.join(sorted(mod_ids))})")


def sx(pif, lt=''):
    print(f'{pif.ren.img.format_icon("l_code2")}')
    return
    if lt == 'm':
        vl = [f'betatester vars.cgi "mod={x}"'
              for x in pif.dbh.fetch_casting_ids()]
    elif lt == 'l':
        vl = [f'betatester vars.cgi "mod={x["variation.mod_id"]}&var={x["variation.var"]}&lrg=1"'
              for x in pif.dbh.fetch_variations_bare()]
    elif lt == 'v':
        vl = [f'betatester vars.cgi "mod={x["variation.mod_id"]}&var={x["variation.var"]}"'
              for x in pif.dbh.fetch_variations_bare()]
    else:
        return
    import random
    for x in range(40):
        print(random.choice(vl))


def check_appearances(pif, *mod_ids):
    for mod_id in mod_ids or pif.dbh.fetch_casting_ids():
        for var in pif.dbh.fetch_variations_bare(mod_id):
            for x in show_appearances(pif, mod_id, var['variation.var'], errors=True):
                if x.startswith('<i>'):
                    print(mod_id, var['variation.var'], x, flush=True)


def import_mbusa(pif, *file_names):
    paren_re = re.compile(r'\((?P<v>[^)]*)\)')
    castings = {x['casting.id']: x for x in pif.dbh.fetch_casting_raw_list()}
    if file_names:
        for fn in file_names:
            if not os.path.exists(f'lib/docs/mbusa/text/{fn}.txt'):
                continue
            existing_entries = pif.dbh.depref('mbusa', pif.dbh.fetch_mbusa_entries(date=fn[:7]))
            lines = [x.strip() for x in open(f'lib/docs/mbusa/text/{fn}.txt', 'rt').readlines() if x[0] != '#']
            if lines[0]:  # old skool
                lines = [[x.strip() for x in y.split('|')] for y in lines]
                bad = False
                for ln in lines:
                    if len(ln) == 5:
                        ln.append(fn[:7])
                        ln.append(fn[:9])
                    elif len(ln) == 6:
                        ln.append(fn[:9])
                    else:
                        print(ln[0:2], f"length mismatch ({len(ln)})")
                        bad = True
                if bad:
                    continue
                newents = lines
            else:  # new skool
                newents = []
                ent = None

                def proc_ent(ent):
                    if ent:
                        try:
                            m = paren_re.search(ent[0][ent[0].rfind('('):]).group('v')
                            v_m = paren_re.search(ent[1])
                            v = v_m.group('v') if v_m else ''
                            newents.append([m, v] + ent[0:2] + ['\n'.join(ent[2:])] + [fn[:7], fn[:9]])
                        except Exception as e:
                            print('***', str(e))
                            print(ent, fn)
                            raise

                for ln in lines:
                    if ln:
                        if ent is None:
                            print('?', ln)
                            continue
                        ent.append(ln)
                    else:
                        proc_ent(ent)
                        ent = []
                proc_ent(ent)

            for ln in newents:
                if ln[0] not in castings:
                    mod = pif.dbh.fetch_casting_raw(ln[0])
                    if mod and ln[0] != mod['casting.id']:
                        ln[0] = mod['casting.id']
                if ln[1]:
                    var = pif.dbh.fetch_variation_bare(ln[0], ln[1])
                    if not var:
                        # move normalize_var_id to ManItem
                        ln[1] = mbdata.normalize_var_id(castings.get(ln[0], {}), ln[1])
                existing = [x for x in existing_entries
                            if x['date'] == ln[5] and (
                                (x['mod_id'] == ln[0] and x['var_id'] == ln[1]) or
                                (x['model'] == ln[2] and x['variation'] == ln[3] and x['description'] == ln[4]))]
                if len(existing) > 1:
                    print('multiple-existing', ln, existing)
                elif existing:
                    existing = existing[0]
                    if (existing['model'] == ln[2] and existing['variation'] == ln[3] and
                            existing['description'] == ln[4] and existing['file'] == ln[6]):
                        print('unchanged', ln[0], ln[1])
                    else:
                        existing['model'] = ln[2]
                        existing['variation'] = ln[3]
                        existing['description'] = ln[4]
                        existing['file'] = ln[6]
                        print('update', ln[0], ln[1], pif.dbh.update_mbusa_entry(existing))
                else:
                    print('create', ln[0], ln[1], pif.dbh.write_mbusa_entry(ln))
    else:  # fix-it mode

        found = []
        for ent in pif.dbh.fetch_mbusa_entries():
            uniq = (ent['mbusa.mod_id'], ent['mbusa.var_id'], ent['mbusa.date'])
            if uniq in found:
                print('duplicate', ent)
                continue
            found.append(uniq)
            if ent['mbusa.mod_id'] not in castings:
                mod = pif.dbh.fetch_casting_raw(ent['mbusa.mod_id'])
                print(ent['mbusa.id'], 'wrong mod', ent['mbusa.mod_id'], mod['casting.id'] if mod else 'not-found')
                if mod and ent['mbusa.mod_id'] != mod['casting.id']:
                    ent['mbusa.mod_id'] = mod['casting.id']
                    print('fixing', pif.dbh.update_mbusa_entry(ent))
            elif ent['mbusa.var_id']:
                var = pif.dbh.fetch_variation_bare(ent['mbusa.mod_id'], ent['mbusa.var_id'])
                if var:
                    if var[0]['variation.date'] != ent['mbusa.date']:
                        print(ent['mbusa.id'], 'date-mismatch', var[0]['variation.date'], ent['mbusa.date'])
                else:
                    # move normalize_var_id to ManItem
                    var_id = mbdata.normalize_var_id(castings[ent['mbusa.mod_id']], ent['mbusa.var_id'])
                    print(ent['mbusa.id'], 'wrong var', ent['mbusa.var_id'], var_id)
                    if ent['mbusa.mod_id'] != var_id:
                        ent['mbusa.var_id'] = var_id
                        print('fixing', pif.dbh.update_mbusa_entry(ent))


cmds = [
    ('d', delete_variation, "delete: mod_id var_id"),
    ('a', add_variation, "add: mod_id var_id body"),
    ('r', rename_variation, "rename: mod_id old_var_id new_var_id"),
    ('c', copy_variation, "copy: mod_id old_var_id new_var_id"),
    ('s', swap_variations, "swap: mod_id var_id_1 var_id_2"),
    ('m', move_variation, "move: old_mod_id old_var_id new_mod_id [new_var_id]"),
    ('f', run_search_command, "search: obj ..."),
    ('i', info, "info: fields mod_id var_id"),
    ('v', add_value, "value: mod_id var_id-or-default-or-all-or-force attribute value"),
    ('mp', rename_variation_pictures, "move picture: old_mod_id, old_var_id, new_mod_id, new_var_id"),
    ('ca', copy_attribute, "copy attribute: mod_id from_attribute to_attribute"),
    ('cb', copy_base, "copy base: mod_id var_id var_id"),
    ('l', list_variations, "list: mod_id"),
    ('p', list_variation_pictures, "pictures: mod_id"),
    ('pc', list_photo_credits, "photo credits"),
    ('cpc', count_photo_credits, "count photo credits"),
    ('ver', verify, "verify: [v|i|u] mod_id var_id ..."),
    ('x', fix_var, "fix var"),
    ('ckap', check_appearances, "check appearances"),
    ('ckmd', check_mod_data, "check model data"),
    ('ckvd', check_var_data, "check variation data"),
    ('ckdd', check_det_data, "check detail data"),
    ('ckc', check_var_cats, "check variation categories"),
    ('cat', show_cats, "cats: mod_id ..."),
    ('fvt', fix_variation_type, "mod_id [mod_id]"),
    ('tilley', check_tilley_credits, "do the tilley thing"),
    ('ckat', check_attributes, "check attributes: [attr_name]..."),
    ('mbusa', import_mbusa, "import mbusa: file_name ..."),
    ('sx', sx, "do stupid things"),
]


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list(cmds=cmds, dbedit='')
