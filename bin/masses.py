#!/usr/local/bin/python

import os
import re
import urllib

import basics
import config
import images
import mannum
import mbdata
import render
import useful


# ------- notes ----------------------------------------------------


'''
Before I begin, I want to note some things I only do once a year.

1. Add page and base lineup.  Use the lineup mass below.
2. Copy sections.  This could become a mass easily.

insert into section
(id,page_id,display_order,category,flags,name,columns,start,pic_dir,disp_format,link_format,img_format,note)
select id,'year.2025',display_order,category,flags,name,columns,start,pic_dir,disp_format,link_format,img_format,note
from section where page_id='year.2024' and id like'X.%';

3. Add series.  Either go to the appropriate series page and add a section there,
   or go to mass matrix.
4. Add packs.  Go to the packs list for your pack type, then "add".
5. Populate X sections.
   X.01 from previous year; X.17, X.52, X.62, X.65, X.68 leave blank or skip
   X.11: use the red star on the matrix page
   X.14: ./lineup.py is matrix.mcoll mc25 2025 X.14
   X.15: ./lineup.py is matrix.movparts mvp2025 2025 X.15
   X.17: ./lineup.py gp 2025

'''


# ------- mass -----------------------------------------------------


@basics.cgi_page
def cgi_mass(pif):
    pif.restrict('am')
    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.toggle_display_js)

    useful.msg.write(pif.form.get_form())
    mass_type = pif.form.get_raw('tymass')
    return dict(mass_mains_list).get(mass_type, mass_mains_hidden.get(mass_type, mass_main))(pif)


def mass_main(pif):
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    elif pif.form.has('save'):
        return mass_save(pif)
    elif pif.form.has('select'):
        return mass_select(pif)
    return mass_ask(pif)


def mass_ask(pif):
    rows = ['select', 'table', 'where', 'order']
    entries = [{'title': row, 'value': pif.form.put_text_input(row, 256, 80)} for row in rows]

    lsection = render.Section(
        colist=['title', 'value'], range=[render.Range(entry=entries)], noheaders=True,
        header=pif.form.put_form_start(method='post', token=pif.dbh.create_token()),
        footer=f'{pif.form.put_hidden_input(verbose=1)}{pif.form.put_button_input()}</form>{mass_sections(pif)}')
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


def mass_select(pif):
    # Get table descriptions and use widths.  Allow "*".
    columns = pif.form.get_raw('select').split(',')
    table_data = pif.dbh.get_table_data(pif.form.get_raw('table'))
    rows = pif.dbh.fetch(pif.form.get_raw('table'), columns=columns + table_data.ids, where=pif.form.get_raw('where'),
                         order=pif.form.get_raw('order'), tag='mass_select')
    header = pif.form.put_form_start(method='post', token=pif.dbh.create_token())
    header += pif.form.put_hidden_input(table=pif.form.get_raw('table'), select=pif.form.get_raw('select'), verbose=1)
    footer = f'{pif.form.put_button_input("save")}</form>'
    entries = []

    for row in rows:
        entries.append({
            col: (row[col] if col in table_data.ids else
                  pif.form.put_text_input(col + "." + '.'.join([str(row[x]) for x in table_data.ids]),
                  256, 40, row[col])) for col in columns})

    lsection = render.Section(colist=columns, range=[render.Range(entry=entries)],
                              header=header, footer=footer)
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


def mass_save(pif):
    columns = pif.form.get_raw('select').split(',')
    table_data = pif.dbh.get_table_data(pif.form.get_raw('table'))

    for key in pif.form.keys(has='.'):
        col, ids = key.split('.', 1)
        if col in columns:
            wheres = pif.dbh.make_where(dict(zip(table_data.ids, ids.split('.'))))
            # where = " and ".join(["%s='%s'" % x for x in wheres])
            # update table set col=value where condition;
            # query = "update %s set %s='%s' where %s" %
            #   (pif.form.get_raw('table'), col, pif.dbh.escape_string(pif.form.get_raw(key)), where)
            # print(query, '<br>')
            # pif.dbh.raw_execute(query, tag='mass_save')
            # note: untested
            # note: write might already escape values
            pif.dbh.write(pif.form.get_raw('table'), values={col: pif.dbh.escape_string(pif.form.get_raw(key))},
                          where=wheres, modonly=True, tag='mass_save')
    return pif.ren.format_template('blank.html', content='')


def make_action(pif):
    return f"/mass/{pif.form.get_raw('tymass')}/"


# ------- variation dates ------------------------------------------


def dates_main(pif):
    for mvid in pif.form.roots(start='v.'):
        val = pif.form.get_bool(f'c.{mvid}')
        idm = pif.form.get_bool(f'i.{mvid}')
        imp = pif.form.get_str(f's.{mvid}')
        useful.msg.write(mvid, val, idm, imp)
        vars = pif.dbh.fetch_variation_bare(*mvid.split('-'))
        if vars:
            var = vars[0]
            var['variation.flags'] &= ~(config.Flag.MODEL_VARIATION_VERIFIED | config.Flag.MODEL_ID_INCORRECT)
            var['variation.flags'] |= (config.Flag.MODEL_VARIATION_VERIFIED if val else 0)
            var['variation.flags'] |= (config.Flag.MODEL_ID_INCORRECT if idm else 0)
            var['variation.imported_from'] = imp
            pif.dbh.update_variation_bare(var)
    return pif.ren.format_template('blank.html', content='')


# ------- mack numbers ---------------------------------------------


def aliases_main(pif):
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    elif pif.form.has('save'):
        return aliases_final(pif)
    elif pif.form.has('add'):
        return aliases_add(pif)
    elif pif.form.has('copy'):
        return aliases_copy(pif)
    return aliases_ask(pif)


def aliases_ask(pif):
    '''Top level of phase 1.'''
    mod_id = pif.form.get_raw('mod_id')
    if not mod_id:
        raise useful.SimpleError("ID not found.", status=404)

    aliases = pif.dbh.depref('alias', pif.dbh.fetch_aliases(mod_id))
    cols = ['pk', 'id', 'type', 'ref_id', 'first_year', 'primary', 'section_id', 'del']
    entries = [
        {
            'pk': f"{x['pk']}{pif.form.put_hidden_input(pk=x['pk'])}",
            'id': pif.form.put_text_input(f"id.{x['pk']}", 12, value=x['id']),
            'type': pif.form.put_text_input(f"type.{x['pk']}", 16, value=x['type']),
            'ref_id': pif.form.put_text_input(f"ref_id.{x['pk']}", 12, value=x['ref_id']),
            'first_year': pif.form.put_text_input(f"first_year.{x['pk']}", 4, value=x['first_year']),
            'primary': pif.form.put_checkbox(
                f'primary.{x["pk"]}', [('1', '')], checked=['1' if x['flags'] & 2 else '0']),
            'section_id': pif.form.put_text_input(f"section_id.{x['pk']}", 20, value=x['section_id']),
            'del': pif.form.put_checkbox(f'del.{x["pk"]}', [('1', '')]),
        } for x in aliases
    ]
    adds = [
        {
            'id': pif.form.put_text_input("id.0", 12),
            'first_year': pif.form.put_text_input("first_year.0", 4),
            'ref_id': pif.form.put_text_input("ref_id.0", 12, value=mod_id),
            'section_id': pif.form.put_text_input("section_id.0", 20),
            'type': pif.form.put_text_input("type.0", 16),
            'primary': pif.form.put_checkbox("primary.0", [('1', '')]),
        }
    ]
    copys = [
        {
            'mod id': pif.form.put_text_input("copy_id.0", 12),
        }
    ]

# {'title': "Section ID:", 'value': pif.form.put_text_input("section_id", 256, 80, value='single')},
# {'title': "Associated Link:", 'value': pif.form.put_select('associated_link', [(0, '')] + [(x['link_line.id'],
#  x['link_line.name']) for x in asslinks])},
# {'title': '', 'value': pif.form.put_button_input()},

    header = pif.form.put_form_start(name='mass', action=make_action(pif), token=pif.dbh.create_token())
    header += f'Mod ID: {mod_id}{pif.form.put_hidden_input(mod_id=mod_id)}'
    footer = "</form><p>"

    lsections = [
        render.Section(colist=cols, range=[render.Range(entry=entries)], header=header,
                       footer=pif.form.put_button_input('save') + footer),
        render.Section(colist=cols, range=[render.Range(entry=adds)], header=header,
                       footer=pif.form.put_button_input('add') + footer),
        render.Section(colist=['mod id'], range=[render.Range(entry=copys)], header=header,
                       footer=pif.form.put_button_input('copy') + footer),
    ]
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


def aliases_add(pif):
    useful.msg.write('add', pif.form, '<br>')
    mod_id = pif.form.get_raw('mod_id')
    ent = {
        'id': pif.form.get_raw('id.0'),
        'first_year': pif.form.get_raw('first_year.0'),
        'ref_id': pif.form.get_raw('ref_id.0') or mod_id,
        'section_id': pif.form.get_raw('section_id.0'),
        'type': pif.form.get_raw('type.0'),
        'flags': 2 if pif.form.get_raw('primary.0') else 0,
    }
    useful.msg.write(ent, '<br>')
    useful.msg.write(pif.dbh.add_alias(ent))
    return pif.ren.format_template('blank.html', content='')


def aliases_copy(pif):
    useful.msg.write('copy', pif.form, '<br>')
    mod_id = pif.form.get_raw('mod_id')
    aliases = pif.dbh.depref('alias', pif.dbh.fetch_aliases(pif.form.get_raw('copy_id.0')))
    adds = [
        {
            'id': x['id'],
            'first_year': x['first_year'],
            'ref_id': mod_id,
            'section_id': x['section_id'],
            'type': x['type'],
            'flags': x['flags'],
        } for x in aliases
    ]
    for ent in adds:
        useful.msg.write(ent, '<br>')
        useful.msg.write(pif.dbh.add_alias(ent))
    return pif.ren.format_template('blank.html', content='')


def aliases_final(pif):
    for pk in pif.form.get_list('pk'):
        ent = pif.form.get_dict(end=f'.{pk}')
        if ent.get('del'):
            useful.msg.write('delete', pk)
            useful.msg.write(pif.dbh.delete_alias(pk), '<br>')
        else:
            ent = {
                'id': ent['id'],
                'first_year': ent.get('first_year', ''),
                'ref_id': ent['ref_id'],
                'section_id': ent.get('section_id', ''),
                'type': ent['type'],
                'flags': 2 if ent.get('primary') else 0,
            }
            useful.msg.write('update', pk, ent)
            useful.msg.write(pif.dbh.update_alias(int(pk), ent), '<br>')
    return pif.ren.format_template('blank.html', content='')


# ------- add lineup -----------------------------------------------


def lineup_desc_main(pif):
    ostr = ''
    useful.msg.header_done()
    # for key in pif.form.keys(start='description.'):
    for root in pif.form.roots(start='description.'):
        # root = key[key.find('.') + 1:]
        lm = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model({'id': root})[0])
        halfstar = lm['flags'] & config.Flag.LINEUP_MODEL_MULTI_VARS
        if (lm['name'] != pif.form.get_raw(f'description.{root}') or
                lm['style_id'] != pif.form.get_raw(f'style_id.{root}') or
                bool(halfstar) != pif.form.get_bool(f'halfstar.{root}')):
            ostr += f"name {root} {pif.form.get_raw('description.' + root)} {lm['name']}\n"
            ostr += f"style {pif.form.get_raw('style_id.' + root)} {lm['style_id']}\n"
            ostr += f"halfstar {pif.form.get_bool('halfstar.' + root)} {bool(halfstar)}\n"
            lm['name'] = pif.form.get_raw(f'description.{root}')
            lm['style_id'] = pif.form.get_raw(f'style_id.{root}')
            # i am a terrible person
            lm['flags'] = ((lm['flags'] & ~config.Flag.LINEUP_MODEL_MULTI_VARS) |
                           (config.Flag.LINEUP_MODEL_MULTI_VARS * pif.form.get_int(f'halfstar.{root}')))
            ostr += f"{pif.dbh.update_lineup_model({'id': root}, lm, verbose=True)}\n<br>\n"
    pif.ren.format_template('blank.html', content=ostr)


# TODO add base_id/casting_id for new castings
def add_lineup_main(pif):
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    elif pif.form.has('save'):
        return pif.ren.format_template("blank.html", content=add_lineup_final(pif))
    elif pif.form.has('num'):
        return add_lineup_list(pif)
    return add_lineup_ask(pif)


def add_lineup_ask(pif):
    return build_simple_kv_listix(pif, [
        ('Number of models:', pif.form.put_text_input("num", 8, 8)),
        ('Year:', pif.form.put_text_input("year", 4, 4)),
        ('Region:', pif.form.put_text_input("region", 4, 4)),
        ('Model List File:', pif.form.put_text_input("models", 80, 80)),
        ('', 'bar file: num|man_id|style|name'),
        ('', pif.form.put_button_input()),
    ])


def add_lineup_final(pif):
    # "I think we could all do better." -- Jim Jeffries
    pid = {
        'id': pif.form.get_raw('page_id'),
        'flags': 0,
        'format_type': '',
        'title': '',
        'pic_dir': pif.form.get_raw('picdir'),
        'tail': '',
        'description': '',
        'note': ''}
    ostr = f'{pid}\n'
    pif.dbh.insert_or_update_page(pid, verbose=True)
    sid = {
        'id': pif.form.get_raw('region'),
        'page_id': pif.form.get_raw('page_id'),
        'display_order': 0,
        'category': 'man',
        'flags': 0,
        'name': pif.form.get_raw('sec_title'),
        'columns': pif.form.get_int('cols', 4),
        'start': 0,
        'pic_dir': '',
        'disp_format': '%d.',
        'link_format': pif.form.get_raw('link_fmt'),
        'img_format': '',
        'note': ''}
    ostr += f"{sid}\n"
    pif.dbh.insert_or_update_section(sid, verbose=True)

    for key in pif.form.keys(start='mod_id.'):
        num = key[7:]
        mid = {
            'mod_id': pif.form.get_raw(key),
            'number': num,
            'style_id': pif.form.get_raw(f'style_id.{num}'),
            'sub_id': '',
            'region': pif.form.get_raw('region'),
            'year': pif.form.get_raw('year'),
            'page_id': pif.form.get_raw('page_id'),
            'name': pif.form.get_raw(f'name.{num}')}
        ostr += f"{mid}\n"
        pif.dbh.insert_lineup_model(mid, newonly=False)
    return ostr


def add_lineup_list(pif):
    # Currently untested.  Used too rarely to worry about right now.
    # modlist = requests.get(pif.form.get_raw('models')).text.split('\n')
    modlist = [x.strip().split('|') for x in open(pif.form.get_raw('models')).readlines()]
    # castings = {x['base_id.rawname'].replace(';', ' '): x['base_id.id'] for x in pif.dbh.fetch_casting_list()}
    # num_models = pif.form.get_int('num')
    year = pif.form.get_raw('year')
    region = pif.form.get_raw('region')

    entries = [
        {'title': 'Page ID:', 'value': pif.form.put_text_input("page_id", 20, 20, value=f'year.{year}')},
        {'title': 'Year:', 'value': pif.form.put_text_input("year", 20, 20, value=year)},
        {'title': 'Region:', 'value': pif.form.put_text_input("region", 4, 4, value=region)},
        {'title': 'Picture Directory:', 'value': pif.form.put_text_input("picdir", 80, 80)},
        {'title': 'Section Title:', 'value': pif.form.put_text_input(
            "sec_title", 80, 80, value=f'Matchbox {year} {mbdata.Region[region]} Lineup')},
        {'title': 'Link Format:', 'value': pif.form.put_text_input(
            "link_fmt", 20, 20, value=f'{year[2:]}{region.lower()}%03d')},
        {'title': 'Columns:', 'value': pif.form.put_text_input("cols", 1, 1)},
        {'title': '', 'value': pif.form.put_button_input('save')},
    ]
    lsections = [render.Section(
        colist=['title', 'value'], range=[render.Range(entry=entries)], note='Page and Section', noheaders=True,
        header=pif.form.put_form_start(action=make_action(pif), token=pif.dbh.create_token()))]
    entries = []
    for cnt, mod, style_id, name in modlist:
        cnt = int(cnt)
        mod = mod.strip()
        entries.append({
            'number': str(cnt),
            'mod_id': pif.form.put_text_input(f"mod_id.{cnt}", 12, 12, value=mod),
            'style_id': pif.form.put_text_input(f"style_id.{cnt}", 3, 3, value=style_id),
            'name': pif.form.put_text_input(f"name.{cnt}", 64, 64, value=name),
        })
    footer = "</form>"
    lsections.append(render.Section(
        colist=['number', 'mod_id', 'style_id', 'name'], range=[render.Range(entry=entries)],
        note='Models', footer=footer))
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


# ------- add lineup_model -----------------------------------------


def add_lm_main(pif):
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    elif pif.form.has('save'):
        return pif.ren.format_template("blank.html", content=add_lm_save(pif))
    elif pif.form.has('mod_id') and pif.form.has('year') and pif.form.has('region'):
        return add_lm_enter(pif)
    return add_lm_ask(pif)


def add_lm_ask(pif):
    return build_simple_kv_listix(pif, [
        ('Year:', pif.form.put_text_input("year", 4, 4, value=pif.form.get_raw('year'))),
        ('Region:', pif.form.put_text_input("region", 4, 4, value=pif.form.get_raw('region'))),
        ('Number:', pif.form.put_text_input("number", 4, 4, value=pif.form.get_raw('number'))),
        ('Mod ID:', pif.form.put_text_input("mod_id", 24, 12, value=pif.form.get_raw('mod_id'))),
        ('Var ID:', pif.form.put_text_input("var_id", 24, 12, value=pif.form.get_raw('var_id'))),
        ('', pif.form.put_button_input()),
    ])


def add_lm_enter(pif):
    year = pif.form.get_raw('year')
    region = pif.form.get_raw('region')
    pg = pif.dbh.fetch_page(f'year.{year}')
    if not pg:
        raise useful.SimpleError("no page", status=404)
    secs = pif.dbh.fetch_sections(page_id=pg['id'])
    if not secs:
        raise useful.SimpleError("no secs", status=404)
    tab = pif.dbh.get_table_data('lineup_model')
    var_id = pif.form.get_raw('var_id')
    number = pif.form.get_int('number')
    if not number and region:
        number = useful.lowest_unused_number(
            [x['lineup_model.number'] for x in pif.dbh.fetch_lineup_models_bare(year=year, region=region)])

    model_fields = [(tab.title[x], y) for x, y in pif.create_model_form('lineup_model')]

    return build_simple_kv_listix(pif, model_fields + [
        ('&nbsp;', ''),
        ('Variation:', pif.form.put_text_input("var_id", 8, 8, value=var_id)),
        ('Category:', pif.form.put_text_input("category", 8, 8)),
        ('', pif.form.put_button_input('save')),
    ])


def add_lm_save(pif):
    lm = pif.form.get_dict(['mod_id', 'sub_id', 'number', 'display_order', 'style_id', 'picture_id',
                            'year', 'name', 'subname', 'page_id'])
    vs = pif.form.get_dict(['mod_id', 'var_id', 'category'])
    vs['ref_id'] = lm['page_id']
    vs['ran_id'] = lm['number']
    lm['flags'] = pif.form.get_bits('flags')
    regions = pif.form.get_list('region')

    ostr = ''
    for region in regions:
        lm['region'] = region
        lm['base_id'] = f"{lm['year']}{region}{lm['number']:03d}"
        ostr += f'{pif.dbh.insert_lineup_model(lm, newonly=False)}\n'
        if vs['var_id']:
            vs['sec_id'] = lm['region'].replace('.', '')
            ostr += f"{vs} {pif.dbh.update_variation_select(vs)}\n"
    return ostr


# ------- add lm_series -----------------------------------------


def add_lm_series_main(pif):
    region = 'X.11'
    page_id = pif.form.get_raw('page_id')
    section_id = pif.form.get_raw('section_id')
    useful.msg.write(pif.form)
    if pif.form.get_raw('save'):
        return pif.ren.format_template("blank.html", content=add_lm_series_final(pif))
    elif pif.form.get_raw('year'):
        return add_lm_series_form(pif, page_id, section_id, region)
    return add_lm_series_ask(pif, page_id, section_id)


def add_lm_series_ask(pif, page_id, section_id):
    rows = [
        ('Year:', "year", ''),
        ('Page ID:', "page_id", page_id),
        ('Section ID:', "section_id", section_id),
    ]
    return build_simple_kv_listix(
        pif, [(x[0], pif.form.put_text_input(x[1], 16, 16, value=x[2])) for x in rows])


def add_lm_series_form(pif, page_id, section_id, region):
    year = pif.form.get_raw('year')
    page = pif.dbh.fetch_page(id=page_id)
    section = pif.dbh.fetch_section(page_id=page_id, sec_id=section_id)
    useful.msg.write('page', str(page))
    useful.msg.write('section', str(section))
    lm_list = pif.dbh.fetch_lineup_models_bare(year=year, region=region)
    num = len(lm_list) + 1

    header = f'<hr>\n{str(pif.form)}<hr>\n<form action="/mass/lm_series/" method="post">\n'
    header += f'{pif.create_token()}{pif.form.put_hidden_input(verbose=1)}\n'

    linmod = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model(
        where={'mod_id': f'"{page_id}"', 'sub_id': f'"{section_id}"'}))
    linmod = linmod[0] if linmod else {
        'id': 0,  # delete later
        'base_id': f'{year}X11{num:02}',
        'mod_id': page_id,
        'number': num,
        'display_order': num,
        'flags': '0',
        'style_id': 'lg',
        'sub_id': section_id,
        'region': region,
        'year': year,
        'name': f"{page.get('title', '')} - {section.get('name')}",
        'page_id': f'year.{year}',
    }
    linmod['flags'] = linmod['flags'] or 0

    llistix = render.Listix(note=header)
    llistix.section.append(entry_form(pif, 'lineup_model', linmod))

    footer = pif.form.put_button_input("save")
    footer += '</form>\n'
    footer += useful.fmt.button('see', f"/year/{year}/U/", args={'listtype': '', 'lty': 'series', 'submit': 1}) + ' '
    footer += useful.fmt.button('edit', "/editor/section/", args={'id': region, 'page_id': f'year.{year}'}) + '<br>'
    for lm in sorted(lm_list, key=lambda x: x['lineup_model.number']):
        footer += f"{lm['lineup_model.number']}. {lm['lineup_model.name']} ({lm['lineup_model.display_order']})<br>\n"
    footer += f'Image: {page_id.replace(".", "_")}-{section_id}'
    llistix.section[-1].footer = footer

    return pif.ren.format_template('simplix.html', listix=llistix)


def add_lm_series_final(pif):
    ostr = ''
    values = pif.dbh.make_values('lineup_model', pif.form, 'lineup_model.')
    values['flags'] = values['flags'] or 0
    if pif.form.get_int('lineup_model.id'):
        ostr += f"update line_model {values}<br>"
        ostr += f"{pif.dbh.update_lineup_model({'id': pif.form.get_int('lineup_model.id')}, values)}\n"
    else:
        ostr += f'new line_model {values} <br>\n'
        linmod = pif.dbh.fetch_lineup_model(where={"mod_id": f"'{values['mod_id']}'", "sub_id": f"'{values['sub_id']}'"})
        if not linmod:  # goddamn bounciness
            del values['id']
            ostr += 'already<br>\n'
            pif.dbh.insert_lineup_model(values)
    return ostr


# ------- add matrix_model -----------------------------------------


def add_mm_main(pif):
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    elif pif.form.has('save'):
        return pif.ren.format_template("blank.html", content=add_mm_save(pif))
    elif pif.form.has('mod_id') and pif.form.has('page_id') and pif.form.has('section'):
        return add_mm_enter(pif)
    return add_mm_ask(pif)


def add_mm_ask(pif):
    return build_simple_kv_listix(pif, [
        ('Page:', pif.form.put_text_input("page_id", 20, 20, value=pif.form.get_raw('page_id'))),
        ('Section:', pif.form.put_text_input("section", 20, 20, value=pif.form.get_raw('section'))),
        ('Number:', pif.form.put_text_input("number", 4, 4, value=pif.form.get_raw('number'))),
        ('Mod ID:', pif.form.put_text_input("mod_id", 20, 20, value=pif.form.get_raw('mod_id'))),
        ('Var ID:', pif.form.put_text_input("var_id", 8, 8, value=pif.form.get_raw('var_id'))),
        ('', pif.form.put_button_input()),
    ])


def add_mm_enter(pif):
    page_id = pif.form.get_raw('page_id')
    if not pif.dbh.fetch_page(page_id):
        raise useful.SimpleError("no page", status=404)
    sec_id = pif.form.get_raw('section')
    if not pif.dbh.fetch_section(sec_id=sec_id, page_id=page_id):
        raise useful.SimpleError("no sec", status=404)
    mod_id = pif.form.get_raw('mod_id')
    mod = pif.dbh.make_man_item(pif.dbh.fetch_casting(mod_id))
    var_id = pif.form.get_raw('var_id')
    number = pif.form.get_int('number') or useful.lowest_unused_number(
        [int(x['range_id']) for x in pif.dbh.fetch_matrix_models(page_id=page_id, section=sec_id)])
    tab = pif.dbh.get_table_data('matrix_model')

    return build_simple_kv_listix(pif, [
        ('Page ID:', pif.form.put_text_input("page_id", 20, 20, value=page_id)),
        ('SectionID:', pif.form.put_text_input("section_id", 20, 20, value=sec_id)),
        ('Display Order:', pif.form.put_text_input("display_order", 4, 4, value=number)),
        ('Range ID:', pif.form.put_text_input("range_id", 4, 4, value=number)),
        ('Mod ID:', pif.form.put_text_input("mod_id", 24, 24, value=mod.id)),
        ('Flags:', pif.form.put_checkbox('flags', tab.bits['flags'], useful.bit_list(0, digits=4))),
        ('Sub ID:', pif.form.put_text_input("sub_id", 20, 20, value='')),
        ('Style:', pif.form.put_text_input("style_id", 4)),
        ('Shown ID:', pif.form.put_text_input("shown_id", 12)),
        ('Name:', pif.form.put_text_input("name", 64, 64, value=mod.name)),
        ('Subname:', pif.form.put_text_input("subname", 64, 64)),
        ('Description:', pif.form.put_text_input("description", 128, 128)),
        ('&nbsp;', ''),
        ('Variation:', pif.form.put_text_input("var_id", 8, 8, value=var_id)),
        ('Category:', pif.form.put_text_input("category", 8, 8)),
        ('', pif.form.put_button_input('save')),
    ])


def add_mm_save(pif):
    mm = pif.form.get_dict([
        'page_id', 'section_id', 'display_order', 'range_id', 'mod_id', 'sub_id',
        'style_id', 'shown_id', 'name', 'subname', 'description', 'flags'])
    vs = pif.form.get_dict(['mod_id', 'var_id', 'category'])
    vs['ref_id'] = mm['page_id']
    vs['sec_id'] = mm['section_id']
    vs['ran_id'] = mm['range_id']
    mm['flags'] = pif.form.get_bits('flags')

    ostr = f"{mm} {pif.dbh.insert_or_update_matrix_model(mm, verbose=True)}\n"
    if vs['var_id']:
        ostr += f"{vs} {pif.dbh.update_variation_select(vs)}\n"
    return ostr


# ------- add casting ---------------------------------------------


def add_casting_main(pif):
    pif.get_vehicle_types()
    if pif.form.has('save'):
        return add_casting_final(pif)

    mod_id = pif.form.get_raw("id")
    vt = sec = ''
    tymod = 'SF'
    if mod_id.startswith('MB') and mod_id[2:].isdigit():
        num = int(mod_id[2:])
        sec = 'man'
        if num >= 500:
            sec += str(num // 500 + 1)
    elif mod_id.startswith('SB'):
        tymod = 'SB'
        sec = 'sb'
        vt = 'a'
    elif mod_id.startswith('RWR'):
        tymod = 'KS'
        sec = 'rwr'
    entries = [
        {'title': "ID:", 'value': pif.form.put_text_input("id", 8, 8, value=mod_id)},
        {'title': 'Year:', 'value': pif.form.put_text_input("year", 4, 4, value=pif.form.get_raw('year'))},
        {'title': 'Model Type:', 'value': pif.form.put_select(
            'model_type', pif.dbh.fetch_base_id_model_types(), selected=tymod)},
        {'title': 'Name:', 'value': pif.form.put_text_input("rawname", 80, 80, value='')},
        {'title': 'Description:', 'value': pif.form.put_text_input("description", 80, 80, value='')},
        {'title': 'Flags:', 'value':
            pif.form.put_checkbox('notmade', [('not', 'Not Made')]) +
            pif.form.put_checkbox('revised', [('is', 'Revised')])},
        {'title': 'Country:', 'value': pif.form.put_select_country('country')},
        {'title': 'Make:', 'value': pif.form.put_select(
            'make', [('unl', 'MBX')] + [(x['vehicle_make.id'], x['vehicle_make.name'])
                                        for x in pif.dbh.fetch_vehicle_makes()], blank='')},
        {'title': 'Section:', 'value': pif.form.put_select(
            'section_id', [(x['id'], x['name'])
                           for x in pif.dbh.fetch_sections_for_page_like('man%')],
            selected=pif.form.get_raw('section_id', sec))},
        {'title': 'Attributes:', 'value': pif.form.put_text_input('attributes', 80, 80)},
        {'title': 'Mack:', 'value': pif.form.put_text_input('mack', 8, 8)},
        {'title': 'Related:', 'value': pif.form.put_text_input('related', 80, 80)},
        {'title': 'Vehicle Type:', 'value':
            pif.form.put_checkbox(
                'vt', [[x, mbdata.VehicleType[x].value] for x in list(mbdata.VehicleType.chars()[:14])], checked=vt) +
            '<br>' +
            pif.form.put_checkbox(
                'vt', [[x, mbdata.VehicleType[x].value] for x in list(mbdata.VehicleType.chars()[14:])], checked=vt)},
        {'title': '', 'value': pif.form.put_button_input('save')},
    ]

    header = f'<form name="mass" action="{make_action(pif)}">{pif.create_token()}'
    if mod_id:
        for ln in pif.dbh.fetch_mbusa_entries(mod_id):
            header += f"<br>{ln['mbusa.model']}"
    footer = "</form><p>"

    lsections = [render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], noheaders=True,
                                header=header, footer=footer)]
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


def add_casting_final(pif):
    casting_id = pif.form.get_raw('id')
    if pif.duplicate_form:
        useful.msg.write('duplicate form submission detected')
    else:
        if pif.dbh.fetch_base_id(casting_id):
            raise useful.SimpleError("That ID is already in use.")
        # base_id: id, first_year, model_type, rawname, description, flags
        # casting: id, country, make, section_id
        ostr = str(pif.dbh.add_new_base_id({
            'id': casting_id,
            'first_year': pif.form.get_raw('year'),
            'model_type': pif.form.get_raw('model_type'),
            'rawname': pif.form.get_raw('rawname'),
            'description': pif.form.get_raw('description'),
            'flags': ((config.Flag.MODEL_NOT_MADE if pif.form.get_raw('notmade') == 'not' else 0) |
                      (config.Flag.MODEL_CASTING_REVISED if pif.form.get_raw('revised') == 'is' else 0)),
        })) + '<br>\n'
        ostr += str(pif.dbh.add_new_casting({
            'id': casting_id,
            'country': pif.form.get_raw('country'),
            'make': pif.form.get_raw('make'),
            'section_id': pif.form.get_raw('section_id'),
            'notes': '',
            'format_text': '&manufacture|&base_name|&base_number|&company_name|&copyright|&tool_id|&production_id|'
                           '&base_scale|&additional_text|=base_reads',
            'variation_digits': 2,
        })) + '<br>\n'
        mannum.add_attributes(pif, casting_id, *pif.form.get_raw('attributes').split(' '))
        if pif.form.get_raw('make'):
            ostr += str(pif.dbh.add_casting_make(
                mod_id=casting_id, make_id=pif.form.get_raw('make'), verbose=True)) + '<br>\n'
        if pif.form.get_raw('mack'):
            ostr += str(pif.dbh.add_alias(
                {'id': pif.form.get_raw('mack'), 'first_year': pif.form.get_raw('year'),
                 'ref_id': casting_id, 'type': 'mack', 'flags': 2})) + '<br>\n'
        if pif.form.get_raw('related'):
            for rel_id in pif.form.get_raw('related').split(' '):
                ostr += str(pif.dbh.add_casting_related({
                    'model_id': casting_id,
                    'related_id': rel_id,
                    'section_id': 'single',
                    'picture_id': '',
                    'description': '',
                    'flags': 0,
                })) + '<br>\n'
                ostr += str(pif.dbh.add_casting_related({
                    'model_id': rel_id,
                    'related_id': casting_id,
                    'section_id': 'single',
                    'picture_id': '',
                    'description': '',
                    'flags': 0,
                })) + '<br>\n'
        os.mkdir(os.path.join('lib', 'man', casting_id.lower()), mode=0o775)

        val = ''.join(pif.form.get_list('vt'))
        pif.dbh.write_casting(values={'vehicle_type': val}, id=casting_id)
    raise useful.Redirect(f'/id/{casting_id}')


# ------- add pub -------------------------------------------------


def add_pub_main(pif):
    if pif.form.has('save'):
        return add_pub_final(pif)
    return build_simple_kv_listix(pif, [
        ("ID:", pif.form.put_text_input("id", 12, 12, value='')),
        ('Year:', pif.form.put_text_input("year", 4, 4, value=pif.form.get_raw('year'))),
        ('Model Type:', pif.form.put_select('model_type', sorted(mbdata.ModelType.select()), selected='BK')),
        ('Name:', pif.form.put_text_input("rawname", 80, 80, value='')),
        ('Description:', pif.form.put_text_input("description", 80, 80, value='')),
        ('Made:', pif.form.put_checkbox('notmade', [('not', 'not')])),
        ('Country:', pif.form.put_select_country('country')),
        ('ISBN:', pif.form.put_text_input("isbn", 20, 20, value='')),
        ('', pif.form.put_button_input('save')),
    ])


def add_pub_final(pif):
    if pif.dbh.fetch_base_id(pif.form.get_raw('id')):
        raise useful.SimpleError("That ID is already in use.")
    # base_id: id, first_year, model_type, rawname, description, flags
    # publication: id, country, section_id
    ostr = ''
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    else:
        ostr += str(pif.dbh.add_new_base_id({
            'id': pif.form.get_raw('id'),
            'first_year': pif.form.get_raw('year'),
            'model_type': pif.form.get_raw('model_type'),
            'rawname': pif.form.get_raw('rawname'),
            'description': pif.form.get_raw('description'),
            'flags': config.Flag.MODEL_NOT_MADE if pif.form.get_raw('notmade') == 'not' else 0,
        })) + '<br>\n'
        ostr += str(pif.dbh.add_new_publication({
            'id': pif.form.get_raw('id'),
            'country': pif.form.get_raw('country'),
            'section_id': pif.form.get_raw('model_type').lower(),
            'isbn': pif.form.get_raw('isbn'),
        })) + '<br>\n'
    return pif.ren.format_template('blank.html', content=ostr)


# ------- add var -------------------------------------------------


def add_var_main(pif):
    if pif.form.get_raw('mbusa'):
        return add_var_mbusa(pif)
    elif pif.form.get_raw('store'):
        add_var_final(pif)  # doesn't return
    elif pif.form.get_raw('var'):
        return add_var_info(pif)
    return add_var_ask(pif)


def add_var_ask(pif):
    header = pif.form.put_form_start(action=make_action(pif), token=pif.dbh.create_token())

    rows = [
        ('Man ID:', "mod_id", pif.form.get_raw('mod_id')),
        ('Var ID:', "var", ''),
        ('Date:', "date", ''),
        ('Copy From:', "copy", ''),
        ('Imported From:', "imported_from", 'mbusa'),
    ]
    entries = [{'title': x[0], 'value': pif.form.put_text_input(x[1], 10, 8, value=x[2])} for x in rows]

    footer = pif.form.put_button_input('submit')
    footer += pif.form.put_button_input('mbusa')
    footer += useful.fmt.button('catalog', '/lib/docs/mbusa/', lalso={'target': '_blank'})
    footer += useful.fmt.button('casting', '/mass/casting/')
    footer += "</form>"

    lsection = render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], note='', noheaders=True,
                              header=header, footer=footer)
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


var_id_columns = ['mod_id', 'var']
var_attr_columns = ['body', 'base', 'windows', 'interior', 'deco', 'wheels']
var_data_columns = ['category', 'note', 'additional_text', 'manufacture', 'area', 'date',
                    'imported_from', 'imported_var', 'references']
var_record_columns = var_id_columns + var_attr_columns + var_data_columns + ['deco_type']


def add_var_info(pif):
    mod_id = pif.form.get_raw('mod_id')
    all_vars = pif.dbh.depref('variation', pif.dbh.fetch_variations(mod_id))
    date = pif.form.get_raw('date')
    mod = pif.dbh.fetch_casting(mod_id)
    if not mod:
        mod = pif.dbh.fetch_casting_by_id_or_alias(mod_id)
        if not mod:
            raise useful.Redirect(f'/mass/casting?id={mod_id}&year={date[:4]}')
        elif len(mod) > 1:
            raise useful.SimpleError("Multiple models found.", status=406)
        mod = mod[0]
    mod = pif.dbh.make_man_item(mod)
    var_id = pif.form.get_raw('var')
    mod_id = mod.id
    mbusa = pif.dbh.fetch_mbusa_entries(mod_id, var_id)
    img = pif.ren.img.format_required(mod_id, pdir=config.ImgDir.MAN.top, largest=mbdata.ImgSiz.MEDIUM,
                                      also={'style': 'float: right;'})
    var_id = mod.normalize_var_id(var_id)
    attrs = pif.dbh.fetch_attributes(mod_id)
    attr_names = [x['attribute.attribute_name'] for x in attrs]
    var = pif.dbh.fetch_variation(mod_id, var_id) or {}
    var = pif.dbh.depref('variation', var)
    aliases = pif.dbh.fetch_aliases(mod_id)
    old_var_id = pif.form.get_raw('copy')
    cats = sorted([(x['id'], x['name']) for x in pif.dbh.fetch_category_counts()],
                  key=lambda x: x[1])
    plants = mbdata.Plant.long_select()   # this has changed

    if var:
        selects = pif.dbh.fetch_variation_selects(mod_id, var_id, bare=True)
        var['references'] = ' '.join([
            x['ref_id'] +
            (('/' + x['sec_id']) if x['sec_id'] else '') +
            (('.' + x['ran_id']) if x['ran_id'] else '') +
            ((':' + x['category.id']) if x['category.id'] else '') for x in selects]
        )
    elif old_var_id and old_var_id != var_id:
        nvar = pif.dbh.fetch_variation(mod_id, old_var_id)
        if nvar:
            useful.msg.write('copy_variation', mod_id, old_var_id, var_id)
            nvar = pif.dbh.depref('variation', nvar)
            nvar['var'] = var['imported_var'] = var_id
            nvar['imported_from'] = pif.form.get_raw('imported_from')
            nvar['date'] = pif.form.get_raw('date')
            for k, v in nvar.items():
                var[k] = var.get(k, '') or v
    elif mbusa:
        add_var_import_from_mbusa(mbusa[0]['mbusa.description'], var, attr_names)  # populate from mbusa[0]

    header = f"<h3>{mod.name}</h3>{img}"
    header += ' '.join(x['alias.id'] for x in aliases) + '<br>'
    header += '<form action="/mass/var/" onsubmit="save.disabled=true; return true;">' + pif.create_token()
    if var:
        header += 'revising' + pif.form.put_hidden_input(store='update')
    else:
        header += 'creating' + pif.form.put_hidden_input(store='insert')
    is_not_contig = var_id.isdigit() and int(var_id) > 1 and int(var_id) - 1 not in [
        int(x['var']) for x in all_vars if x['var'].isdigit()]
    header += f"{' - possibly not contiguous\n' if is_not_contig else ''}"
    header += '\n'.join([f'<hr>{x["mbusa.model"]}<br>{x["mbusa.description"]} ({x["mbusa.file"]})\n' for x in mbusa])

    entries = []
    defs = {'mod_id': mod_id,
            'var': var_id,
            'flags': 0,
            'manufacture': 'Thailand',
            'imported_from': pif.form.get_raw('imported_from'),
            'imported_var': var_id,
            'date': pif.form.get_raw('date')}
    for col in var_id_columns:
        val = var.get(col) if var and var.get(col) else defs.get(col, '')
        entries.append({'title': col, 'value': val, 'input': val + pif.form.put_hidden_input({col: val})})
    entries.append({})
    for col in var_attr_columns + attr_names + [None] + var_data_columns:
        if col:
            val = var.get(col) if var and var.get(col) else defs.get(col, '')
            entries.append(
                {'title': col, 'value': val, 'input':
                 pif.form.put_text_input(col, 64, 32, value=val) +
                 pif.form.put_select('deco_type', mbdata.DecoType.select(), var.get('deco_type')) if col == 'deco' else
                 pif.form.put_select(col, sorted(cats), val, blank='') if col == 'category' else
                 pif.form.put_select(col, plants, val, blank='') if col == 'manufacture' else
                 pif.form.put_text_input(col, 64, 32, value=val)})
        else:
            entries.append({})
    footer = (pif.form.put_button_input('save') +
              useful.fmt.button('casting', f'/id/{mod_id}/') +
              useful.fmt.button('vars', f'/id/{mod_id}/vars/', args={'edt': 1}) +
              useful.fmt.button('search', '/search/var/', args={'ask': 1, 'id': mod_id}) + "</form>")

    footer += (
        '\n' + pif.form.put_form_start(action="/mass/var/") +
        pif.form.put_hidden_input(mod_id=mod_id, var=var_id, date=date, imported_from='mbusa') +
        '<table class="tb">\n<tr class="er ln0">\n  <td class="eb eb_1">Other Var:</td>\n' +
        '  <td class="eb eb_1">' + pif.form.put_text_input('copy', 12, 8) + '</td>\n<td>' +
        pif.form.put_button_input(bname="submit", name='submit',
                                  also={'value': "SUBMIT", 'class': "textbutton", 'alt': "COPY FROM"}) +
        'COPY FROM</button>\n</td></tr></table>\n</form>\n')

    for var in all_vars:
        lnk = f'/id/{var["mod_id"]}/{var["var"]}/?edit=1'
        footer += f"{var['var']} : {useful.fmt.link(lnk, var['text_description'])}<br>"

    lsection = render.Section(colist=['title', 'value', 'input'], range=[render.Range(entry=entries)], noheaders=True,
                              header=header, footer=footer)
    llistix = render.Listix(section=[lsection])
    return pif.ren.format_template('simplix.html', listix=llistix, nofooter=True)


def add_var_import_from_mbusa(descs, var, attr_names):
    var['note'] = descs[descs.rfind('(') + 1:-1]
    descs = descs[:descs.rfind('(')]
    descs = [x.strip() for x in descs.split(',')]
    for key in var_attr_columns + attr_names + var_data_columns:
        if not var.get(key):
            for desc in descs:
                if desc.endswith(key):
                    var[key] = desc[:-len(key)].strip().lower()
                elif key == 'deco' and desc.endswith('tempa'):
                    var['deco'] = desc[:-5].lower().strip()
                    var['deco_type'] = 't'
                else:
                    continue
                descs.remove(desc)
                match key:
                    case 'base':
                        for x in mbdata.Plant.all():
                            if desc[:-5].lower().endswith(x.lower()):
                                var['manufacture'] = x
                                var['base'] = var['base'][:-len(x)].strip()
                    case 'windows':
                        if var[key] == 'clear':
                            var[key] = 'colorless'
                    case 'deco':
                        var[key] = var[key].replace('detailed ', 'detail ')
                        var[key] = var[key].replace(' & ', ' and ')
                    case 'wheels':
                        var[key] = var[key].replace('- ', ' ')
                        var[key] = var[key].replace('hubs', 'hub')
    for desc in descs:
        useful.msg.write('UNCONSUMED:', desc)


def add_var_mbusa(pif):
    tab = pif.dbh.get_table_data('mbusa')
    header = footer = ''
    date = pif.form.get_raw('date')
    mod_id = pif.form.get_raw('mod')

    def mk_ent(x):
        x = pif.dbh.depref('mbusa', x)
        x['id'] = useful.fmt.link(useful.fmt.editor_link('mbusa', id=x['id']), str(x['id']))
        if x['var_id']:
            mod = pif.dbh.fetch_casting(x['mod_id'])
            var = pif.dbh.fetch_variation(x['mod_id'], x['var_id'])
            x['import'] = (
                useful.fmt.button('import', '/mass/var/', args={
                    'mod_id': x['mod_id'], 'var': x['var_id'], 'date': date, 'imported_from': x['file']}) +
                useful.sym.yesno(mod) + (useful.sym.yesno(var)))
            x['var_id'] = useful.fmt.link(f'/id/{x["mod_id"]}/{x["var_id"]}/?edt=1', x["var_id"])
        x['mod_id'] = useful.fmt.link(f'/id/{x["mod_id"]}/', x["mod_id"])
        return x

    entries = [mk_ent(x) for x in pif.dbh.depref('mbusa', pif.dbh.fetch_mbusa_entries(date=date, mod_id=mod_id))]
    lsection = render.Section(colist=tab.columns + ['import'], range=[render.Range(entry=entries)], noheaders=True,
                              header=header, footer=footer)
    llistix = render.Listix(section=[lsection])
    return pif.ren.format_template('simplix.html', listix=llistix, nofooter=True)


def add_var_final(pif):
    mod_id = pif.form.get_raw('mod_id')
    var_id = pif.form.get_raw('var')
    mod = pif.dbh.make_man_item(pif.dbh.fetch_casting(mod_id, extras=True))
    attrs = pif.dbh.fetch_attributes(mod_id)
    attr_names = [x['attribute.attribute_name'] for x in attrs]
    var = (pif.dbh.depref('variation', pif.dbh.fetch_variation(mod_id, var_id))
           if pif.form.get_raw('store') == 'update' else None) or {}
    upd = bool(var)
    for col in var_record_columns + attr_names:
        if col == 'references':
            var_sel = pif.form.get_raw(col)
        elif pif.form.get_raw(col):
            var[col] = pif.form.get_raw(col)
    useful.msg.write(var)
    if pif.duplicate_form:
        useful.msg.warn('duplicate form submission detected')
    elif upd:
        pif.dbh.update_variation(var, {'mod_id': mod_id, 'var': var_id}, verbose=True)
    else:
        pif.dbh.insert_variation(mod_id, var_id, var, verbose=True)
    if var_sel:
        useful.msg.write('varsel', var_sel, '<br>')
        pif.dbh.update_variation_selects_for_variation(mod_id, var_id, var_sel.split())
    mod.recalc_description(pif)
    raise useful.Redirect(f'/id/{mod_id}/{var_id}/?edt=1')


# ------- casting_related ------------------------------------------


def show_all_casting_related(pif):
    # FIX THIS dangit
    # 'columns': ['id', 'model_id', 'related_id', 'section_id', 'picture_id', 'description'],
    ostr = f'show_all_casting_related {pif.form}<br>\n'

    mod_id = ''
    section_id = pif.form.get_raw('section_id', 'single')
    crl = pif.dbh.depref('casting_related', pif.dbh.fetch_casting_related_models())
    crd_m = {}
    crd_r = {}
    for cr in crl:
        if mod_id in (None, cr['model_id'], cr['related_id']):
            if mod_id or cr['m.model_type'] in ('SF', 'RW') or cr['r.model_type'] in ('SF', 'RW'):
                m_id = cr['model_id']
                r_id = cr['related_id']
                if m_id < r_id:
                    crd_m[(m_id, r_id)] = cr
                    crd_r.setdefault((m_id, r_id), {})
                else:
                    crd_m.setdefault((r_id, m_id), {})
                    crd_r[(r_id, m_id)] = cr

    ostr += f'<form action="{make_action(pif)}" onsubmit="save.disabled=true; return true;">{pif.create_token()}\n'
    ostr += f'{pif.form.put_hidden_input(section_id=section_id)}\n'
    ostr += '<table border=1>\n'
    cnt = 0
    for cr in crd_m:
        rdd = crd_r.get(cr, {}).get('description', '')
        rds = crd_r.get(cr, {}).get('section_id', '')
        mdd = crd_m[cr].get('description', '')
        mds = crd_m[cr].get('section_id', '')
        crel = (
            f'<a href="{useful.fmt.editor_link("casting_related", id=crd_r[cr].get("id", ""))}>'
            f'{crd_r[cr].get("id", "")}</a>') if cr in crd_r else ''
        cnt += 1

        ostr += (
            '<tr>\n'
            f'<td><a href="{useful.fmt.editor_link("casting_related", id=crd_m[cr].get("id", ''))}">'
            f"{crd_m[cr].get('id', '')}</a></td>\n"
            f'<td><a href="/id/{cr[0]}">{cr[0]}</a>{pif.form.put_hidden_input({f"m.{cnt}": cr[0]})}</td>\n'
            f"<td>{crd_m[cr].get('m.rawname', '')}</td>\n"
            f'{pif.form.put_hidden_input({"im.{cnt}": crd_m[cr].get("id", "")})}'
            f'<td>{crel}</td>\n'
            f'<td><a href="/id/{cr[1]}">{cr[1]}</a>{pif.form.put_hidden_input({f"r.{cnt}": cr[1]})}</td>\n'
            f'<td>{crd_m.get(cr, {}).get("r.rawname", "(missing)")}</td>\n'
            f'{pif.form.put_hidden_input({"ir.{cnt}": crd_r[cr].get("id", "")}) if cr in crd_r else ""}\n'
            '</tr><tr>\n'
            f'<td colspan=3>{crd_m[cr].get("m.description", '')}</td>\n'
            f'<td colspan=3>{crd_m[cr].get("r.description", '')}</td>\n'
            '</tr><tr>\n'
            f'<td colspan=3>{pif.form.put_text_input(f"dr.{cnt}", 20, value=rdd)}</td>\n'
            f'<td colspan=3>{pif.form.put_text_input(f"dm.{cnt}", 20, value=mdd)}</td>\n'
            '</tr><tr>\n'
            f'<td colspan=3>{pif.form.put_text_input(f"sr.{cnt}", 20, value=rds)}</td>\n'
            f'<td colspan=3>{pif.form.put_text_input(f"sm.{cnt}", 20, value=mds)}</td>\n'
            '</tr>\n')
    ostr += f"</table>\n{pif.form.put_button_input('save')}</form><hr>"
    return ostr


def edit_casting_related_ask(pif):
    useful.msg.write('edit_casting_related_ask')
    header = f'<form action="{make_action(pif)}">{pif.create_token()}'
    entries = [
        {'title': 'Model:', 'value': pif.form.put_text_input("mod_id", 16, 16)},
        {'title': '', 'value': pif.form.put_button_input()},
        {'title': '', 'value': useful.fmt.button("show all", "/mass/related/", args={"show_all": 1})},
    ]
    footer = "</form>"
    lsection = render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], note='', noheaders=True,
                              header=header, footer=footer)
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


def edit_casting_related(pif):
    if pif.form.has('show_all'):
        pif.ren.format_template("blank.html", content=show_all_casting_related(pif))
    if not pif.form.has('mod_id'):
        return edit_casting_related_ask(pif)

    mod_id = pif.form.get_raw('mod_id')
    section_id = pif.form.get_raw('section_id', 'single')
    # 'columns': ['id', 'model_id', 'related_id', 'section_id', 'picture_id', 'description'],
    ostr = f'edit_casting_related {pif.form}<br>\n'
    ostr += 'This currently only handles single.<br>\n'

    revlist = pif.form.get_list('rev')
    revdict = {}
    if pif.form.has('save'):
        for root in pif.form.roots(start='i'):
            rec = {'id': pif.form.get_raw('i' + root),
                   'model_id': pif.form.get_raw('m' + root),
                   'related_id': pif.form.get_raw('r' + root),
                   'description': pif.form.get_raw('d' + root),
                   'flags': pif.form.get_raw('f' + root, '0'),
                   'section_id': section_id,
                   'picture_id': ''}
            revdict[pif.form.get_raw('m' + root)] = root[1:] in revlist
            pif.dbh.update_casting_related(rec)
        ostr += f"{revdict}<br>\n"
        for upd_id in revdict:
            pif.dbh.update_flag_sets(
                'base_id', mask=config.Flag.MODEL_CASTING_REVISED, enable=revdict[upd_id],
                where=f'id="{upd_id}"')
            ostr += f'{upd_id} {"on" if revdict[upd_id] else "off"}<br>\n'

    # id          | int(11)
    # model_id    | varchar(12)
    # related_id  | varchar(12)
    # section_id  | varchar(16)
    # picture_id  | varchar(12) - always blank for single
    # description | varchar(256)

    crl_m = pif.dbh.fetch_casting_relateds(mod_id=mod_id, section_id=section_id)
    crl_r = pif.dbh.fetch_casting_relateds(rel_id=mod_id, section_id=section_id)

    crd_m = {x['casting_related.related_id']: x for x in crl_m}
    crd_r = {x['casting_related.model_id']: x for x in crl_r}
    keys = set(list(crd_m.keys()) + list(crd_r.keys()))
    if pif.form.has('r'):
        keys.add(pif.form.get_raw('r'))
    ostr += '<hr>\n'

    def show_rel(num, cr):
        ostr = f'<td>{cr.get('casting_related.id', '')}\n'
        ostr += pif.form.put_hidden_input({f'i.{num}': cr.get('casting_related.id', 0)}) + '</td>\n'
        for tag, key, wid in [
                ('m', 'casting_related.model_id', 12),
                ('r', 'casting_related.related_id', 12),
                ('d', 'casting_related.description', 256),
                ('f', 'casting_related.flags', 4)]:
            ostr += '<td>' + pif.form.put_text_input(
                f'{tag}.{num}', wid, min(wid, 48), value=str(cr.get(key, '0' if tag == 'f' else ''))) + '</td>\n'
        return ostr

    ostr += f'<form name="edit" method="post" action="{make_action(pif)}">{pif.create_token()}\n'
    ostr += '<table border=1>\n'

    ostr += '<table border=1>\n'
    num = 1
    revised = []
    for rel_id in keys:
        ostr += '<tr>\n'
        ostr += f'<td>{num} {section_id}</td>\n'
        lnk = (useful.fmt.link(f"/id/{crd_r[rel_id]['base_id.id']}/", crd_r[rel_id]['base_id.rawname']) if rel_id in crd_r
               else '')
        if lnk and crd_r[rel_id]['base_id.flags'] & config.Flag.MODEL_CASTING_REVISED:
            revised.append(str(num))
        ostr += f'<td colspan=4>{lnk}</td><td>{num + 1}</td>'
        lnk = (useful.fmt.link(f"/id/{crd_m[rel_id]['base_id.id']}/", crd_m[rel_id]['base_id.rawname']) if rel_id in crd_m
               else '')
        if lnk and crd_m[rel_id]['base_id.flags'] & config.Flag.MODEL_CASTING_REVISED:
            revised.append(str(num + 1))
        ostr += f'<td colspan=4>{lnk}</td>'
        ostr += f"</tr>\n<tr><td>{pif.form.put_checkbox('rev', [(str(num), 'R')], checked=revised)}</td>"
        img = pif.ren.img.format_required(
            mod_id, pdir=config.ImgDir.MAN.top, largest=mbdata.ImgSiz.SMALL) if rel_id in crd_r else ''
        ostr += f'<td colspan=4>{img}</td>'
        ostr += f"<td>{pif.form.put_checkbox('rev', [(str(num + 1), 'R')], checked=revised)}</td>"
        img = pif.ren.img.format_required(
            rel_id, pdir=config.ImgDir.MAN.top, largest=mbdata.ImgSiz.SMALL) if rel_id in crd_m else ''
        ostr += f'<td colspan=4>{img}</td>'
        ostr += '</tr>'
        ostr += '<tr>'
        if rel_id in crd_m:
            ostr += show_rel(num, crd_m[rel_id])
        else:
            ostr += show_rel(num, {'casting_related.model_id': mod_id, 'casting_related.related_id': rel_id})
        num += 1
        if rel_id in crd_r:
            ostr += show_rel(num, crd_r[rel_id])
        else:
            ostr += show_rel(num, {'casting_related.model_id': rel_id, 'casting_related.related_id': mod_id})
        ostr += '</tr>'
        num += 1
    ostr += '</table>'

    ostr += pif.form.put_button_input('save')
    ostr += pif.form.put_hidden_input(mod_id=pif.form.get_raw('mod_id'))
    ostr += pif.form.put_hidden_input(section_id=section_id)
    ostr += '</form><hr>'
    if pif.form.has('mod_id'):
        ostr += '<form name="add" action="/mass/related" onsubmit="add.disabled=true; return true;">' + pif.create_token()
        ostr += pif.form.put_hidden_input(mod_id=pif.form.get_raw('mod_id'))
        ostr += pif.form.put_text_input('r', 12)
        ostr += pif.form.put_button_input('add')
        ostr += pif.form.put_hidden_input(section_id=section_id)
        ostr += '</form>'
    return pif.ren.format_template("blank.html", content=ostr)


# ------- packs ----------------------------------------------------


# should be able to either edit an existing or create a new pack here
def add_pack(pif):
    if pif.form.has('save'):
        add_pack_save(pif)
    elif pif.form.has('delete'):
        add_pack_delete(pif)
    elif pif.form.get_raw('pack'):
        return add_pack_form(pif)
    return add_pack_ask(pif)


def add_pack_ask(pif):
    pid = pif.form.get_raw('id')
    if not pid:
        pid = pif.form.get_raw('section_id')
    if '.' in pid:
        pid = pid[pid.find('.') + 1:]
    header = f'<form action="{make_action(pif)}">{pif.create_token()}'
    entries = [
        {'title': 'Section ID:', 'value': pif.form.put_text_input("section_id", 12, 12, value=pid)},
        {'title': 'Pack ID:', 'value': pif.form.put_text_input("pack", 12, 12)},
        {'title': 'Var ID:', 'value': pif.form.put_text_input("var", 12, 12)},
        {'title': 'Number of Models:',
         'value': pif.form.put_text_input("num", 4, 4, value=pif.form.get_raw('num'))},
        {'title': '', 'value': pif.form.put_button_input()},
    ]
    footer = pif.form.put_hidden_input(verbose='1')
    footer += "</form>"
    lsection = render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], noheaders=True,
                              header=header, footer=footer)
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


pack_sec = {
    'playset': 'X.52',
    'rwps': 'X.61',
    'rwgs': 'X.62',
    'sfgs': 'X.62',
    '2packs': 'X.62',
    'hnh': 'X.62',
    'bk': 'X.61',
    '5packs': 'X.65',
    'lic5packs': 'X.66',
    'launcher': 'X.67',
    '10packs': 'X.68',
}
pack_layout = {
    'playset': '1xh',
    'rwps': '08s',
    'rwgs': '05s',
    'sfgs': '4xh',
    'bk': '2xh',
    'hnh': '2xh',
    '2packs': '2xh',
    '3packs': '03v',
    '5packs': '05v',
    'lic5packs': '05s',
    'launcher': '05s',
    '10packs': '10h',
}


def add_pack_form(pif):
    pack_id = pif.form.get_raw('pack')
    long_pack_id = pif.form.get_raw('pack') + ('-' + pif.form.get_raw('var') if pif.form.get_raw('var') else '')

    section_id = pif.form.get_raw('section_id')
    section = pif.dbh.fetch_section(sec_id=section_id, category='MP')
    page_id = section['page_id'] if section else 'packs.5packs'
    lineup_sec = pack_sec.get(section_id, 'X.65')
    year = pack_id[:4]
    if not year.isdigit():
        year = '0000'
    base_id = pif.dbh.fetch_base_id(id=pack_id)
    useful.msg.write('base_id', pack_id, base_id)
    pack = pif.dbh.depref('pack', pif.dbh.fetch_pack(id=pack_id, var=pif.form.get_raw('var')))
    useful.msg.write('pack', pack_id, pif.form.get_raw('var'), pack)
    pack_img = pif.ren.img.find_file(long_pack_id, pdir=config.ImgDir.PROD_PACK.top, largest='g')

    header = '<hr>\n'
    header += str(pif.form) + '<hr>\n'
    header += '<form action="/mass/pack/">\n' + pif.create_token()
    header += pif.form.put_hidden_input(verbose=1)

    if base_id:
        header += id_attributes(pif, 'base_id', base_id)
    else:
        base_id = {
            'id': pack_id,
            'first_year': year,
            'model_type': 'MP',
            'rawname': '',
            'description': '',
            'flags': 0,
        }
    if pack:
        pack = pack[0]
        header += id_attributes(pif, 'pack', pack)
    else:
        pack = {
            'id': pack_id,
            'var': pif.form.get_raw('var'),
            'page_id': page_id,
            'section_id': section_id,
            'end_year': year,
            'region': 'W',
            'layout': pack_layout.get(section_id, '05v'),
            'product_code': '',
            'material': 'C',
            'country': 'TH',
            'note': '',
        }

    header += useful.fmt.button("edit", f"/imawidget/?d={config.ImgDir.PROD_PACK.rel}&f={pack_id}.jpg")
    header += useful.fmt.button("upload", "/upload/", args={'d': config.LibDir.PROD_PACK.rel, 'n': pack_id})
    header += f"{pack['page_id']}/{pack['id']}<br>"
    header += f"{'/'.join(pack_img)} <br>"
    header += useful.fmt.link(
        '/imawidget/', pif.ren.img.format_required(long_pack_id, pdir=config.ImgDir.PROD_PACK.top, largest='g'),
        args={'d': pack_img[0], 'f': pack_img[1]})
    header += useful.fmt.link(
        '/imawidget/', pif.ren.img.format_required('s_' + pack_id, pdir=config.ImgDir.MAN.top),
        args={'d': config.ImgDir.MAN.top, 'f': f's_{pack_id}'})
    header += f'{pif.ren.img.format_required(long_pack_id, pdir=config.ImgDir.PROD_PACK.top)}<br>'

    pack_num = int(pack['note'][2:-1]) if pack['note'].startswith('(#') else 0
    linmod = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model(where={"mod_id": f"'{pack_id}'"}))
    linmod = linmod[0] if linmod else {
        'id': 0,  # delete later
        'base_id': f'{year}{lineup_sec.replace('.', '')}{pack_num:02}',
        'mod_id': pack_id,
        'sub_id': '',
        'number': pack_num,
        'display_order': pack_num,
        'flags': 0,
        'style_id': 'lg',
        'region': lineup_sec,
        'year': year,
        'name': base_id['rawname'],
        'page_id': 'year.' + year,
    }
    linmod['flags'] = linmod['flags'] or 0
    x_linmods = [x.base_id[7:] for x in pif.dbh.fetch_lineup_models(year, lineup_sec)
                 if x.region == lineup_sec]
    x_linmods.sort()
    llistix = render.Listix(note=header)
    llistix.section.append(entry_form(pif, 'base_id', base_id))
    llistix.section.append(entry_form(pif, 'pack', pack))
    llistix.section.append(entry_form(
        pif, 'lineup_model', linmod,
        note=pif.form.put_checkbox('nope', [('1', 'nope')], ['1'] if not linmod.get('id') else [])))
    llistix.section[-1].header = f'in use: {', '.join(x_linmods)}<br>\n' + llistix.section[-1].header

    # editor
    # useful.msg.write('add_pack_model', pack, long_pack_id)
    llistix.section.append(add_pack_model(pif, pack, long_pack_id))

    footer = pif.form.put_button_input("save") + pif.form.put_button_input("delete") + '</form>'

    # related
    relateds = pif.dbh.fetch_packs_related(pack_id)
    footer += 'related '
    footer += useful.fmt.button('edit', '/mass/related/', args={'section_id': 'packs', 'mod_id': pack_id})
    footer += '<br>\n'
    for rel in relateds:
        footer += rel['pack.id'] + '<br>\n'

    llistix.section[-1].footer = footer

    return pif.ren.format_template('simplix.html', listix=llistix)


def add_pack_model(pif, pack, long_pack_id):
    # there may be a better way to do this.
    cols = ['mod', 'disp', 'style_id']  # 'edit']
    pmodels = {x + 1: {'pack_model.display_order': x + 1} for x in range(pif.form.get_int('num'))}
    if pack.get('id'):
        pml = pif.dbh.fetch_pack_models(pack_id=pack['id'], pack_var=pack['var'], page_id=pack['page_id'])
        model_list = pif.dbh.make_pack_model_items(pml)

        for mod in model_list:
            sec_ids = [None, '', long_pack_id, long_pack_id + '.' + str(mod.display_order)]
            if mod.vs.sec_id in sec_ids:
                mod.vars = []
                pmodels[mod.display_order] = mod

    entries = [
        {
            'mod':
                pif.form.put_hidden_input({f'pm.id.{key}': mod.id, f'pm.pack_id.{key}': long_pack_id}) +
                pif.form.put_text_input(f"pm.mod_id.{key}", 8, 8, value=mod.mod_id),
            'disp': pif.form.put_text_input(f"pm.display_order.{key}", 2, 2, value=mod.display_order),
            'style_id': pif.form.put_text_input(f"pm.style_id.{key}", 3, 3, value=mod.style_id),
            # 'edit': useful.fmt.button(
            #     'edit', useful.fmt.editor_link('pack_model',
            #                                     **pif.dbh.make_row_id('pack_model', mod, 'pack_model.'))),
        } for key, mod in sorted(pmodels.items())]
    return render.Section(colist=cols, range=[render.Range(entry=entries)], noheaders=False, header='pack_model<br>')


def add_pack_delete(pif):
    if not pif.duplicate_form:
        # print('delete base_id', pif.form.get_raw('base_id.id'), '<br>')
        pif.dbh.delete_base_id({'id': pif.form.get_raw('base_id.id')})
        # print('delete pack', pif.form.get_raw('pack.id'), '<br>')
        pif.dbh.delete_pack(pif.form.get_raw('pack.id'))
        pif.dbh.delete_pack_models(pif.form.get_raw('pack.page_id'), pif.form.get_raw('pack.id'))
        # print('delete lineup_model', pif.form.get_raw('lineup_model.id'), '<br>')
        pif.dbh.delete_lineup_model({'id': pif.form.get_int('lineup_model.id')})


def get_correct_model_id(pif, mod_id):
    casting = pif.dbh.fetch_casting_raw(mod_id)
    if casting:
        return casting.get('casting.id', mod_id)
    alias = pif.dbh.fetch_alias(mod_id)
    if alias:
        return alias.get('base_id.id', mod_id)
    return mod_id


def add_pack_save(pif):
    pack_id = pif.form.get_raw('pack.id') + ('-' + pif.form.get_raw('pack.var') if pif.form.get_raw('pack.var') else '')
    useful.msg.write(pack_id)

    mods = [x[6:] for x in pif.form.keys(start='pm.id.')]
    pms = [
        {
            'id': pif.form.get_int('pm.id.' + mod),
            'pack_id': pack_id,
            'mod_id': get_correct_model_id(pif, pif.form.get_raw('pm.mod_id.' + mod)),
            'var_id': pif.form.get_raw('pm.var_id.' + mod),
            'display_order': pif.form.get_int('pm.display_order.' + mod),
            'style_id': pif.form.get_str('pm.style_id.' + mod),
        }
        for mod in mods]
    pack = pif.dbh.make_values('pack', pif.form, 'pack.')
    base_id = pif.dbh.make_values('base_id', pif.form, 'base_id.')
    base_id['flags'] = base_id['flags'] or 0
    o_pack_id = pif.form.get_raw('o_pack_id')
    o_base_id_id = pif.form.get_raw('o_base_id_id')
    useful.msg.write('pms', pms)
    useful.msg.write('pack', pack)
    useful.msg.write('base_id', base_id)
    useful.msg.write('o_pack_id', pif.form.has('o_pack_id'), o_pack_id)
    useful.msg.write('o_base_id_id', pif.form.has('o_base_id_id'), o_base_id_id)

    if pif.duplicate_form:
        return

    if pif.form.has('o_base_id_id'):  # update existing records
        pif.dbh.update_base_id(pif.form.get_raw('o_base_id_id'), base_id)
    else:
        pif.dbh.add_new_base_id(base_id, verbose=True)

    if pif.form.has('o_pack_id'):  # update existing records
        pif.dbh.update_pack_models(pms)
        # pif.dbh.update_variation_select_pack(pms, pack['page_id'], o_pack_id)

        p_table_data = pif.dbh.get_table_data('pack')
        if o_pack_id != pack['id']:  # change id of pack
            # pif.dbh.update_variation_select_subid(pack['id'], pack['page_id'], o_pack_id)
            if os.path.exists(f"{pif.ren.img.pic_dir}/{o_pack_id}.jpg"):
                os.rename(f"{pif.ren.img.pic_dir}/{o_pack_id}.jpg", f"{pif.ren.img.pic_dir}/{pack['id']}.jpg")
        pif.dbh.update_pack(o_pack_id, {x: pif.form.get_raw(f'pack.{x}') for x in p_table_data.columns})

        p_table_data = pif.dbh.get_table_data('base_id')

    else:  # add new records
        useful.msg.write('add pm', pif.dbh.add_new_pack_models(pms, verbose=True))
        # useful.msg.write('add vs', pif.dbh.update_variation_select_pack(
        #     pms, pack['page_id'], pack['id'], verbose=True))
        useful.msg.write('add pack', pif.dbh.add_new_pack(pack, verbose=True))

    # now do lineup_model separately
    if not pif.form.get_int('nope'):
        values = pif.dbh.make_values('lineup_model', pif.form, 'lineup_model.')
        values['flags'] = values['flags'] or 0
        if pif.form.get_int('lineup_model.id'):
            # print('update line_model', values, '<br>')
            pif.dbh.update_lineup_model({'id': pif.form.get_int('lineup_model.id')}, values)
        else:
            # print('new line_model', values, '<br>')
            linmod = pif.dbh.fetch_lineup_model(where={"mod_id": f"'{values['mod_id']}'"})
            if not linmod:  # goddamn bounciness
                # print('already<br>')
                del values['id']
                pif.dbh.insert_lineup_model(values)

    # print(useful.fmt.link("/packs/?page=%s&id=%s" %
    # (pif.form.get_raw('pack.section_id'), pif.form.get_raw('pack.id')), "pack"))


def id_attributes(pif, tab, dat):
    table_data = pif.dbh.get_table_data(tab)
    useful.msg.write(dat)
    ids = []
    for x in table_data.ids:
        long_x = f"{tab}.{x}"
        old_id = dat['id'] or ''
        old_id = old_id or (dat[long_x] if long_x in dat else '')
        ids.append(f'{pif.form.put_hidden_input({f"o_{tab}_{x}": old_id})}\n')
    return '\n'.join(ids) + '\n'


def entry_form(pif, tab, dat, div_id=None, note=''):
    if not div_id:
        div_id = tab
    header = tab + ' ' + useful.fmt.button('edit', useful.fmt.editor_link(
        tab, **pif.dbh.make_row_id(tab, dat, tab + '.')))
    header += pif.form.put_button_input_visibility(div_id) + ' ' + note + '<br>'
    table_data = pif.dbh.get_table_data(tab)
    entries = []
    for col in table_data.columns:
        coltype = table_data.fields.get(col).get('type')
        colwidth = int(mbdata.num_paren_re.search(coltype).group('n'))
        entries.append({'title': col, 'type': coltype, 'value': str(dat.get(col, '')),
                        'new_value': pif.form.put_text_input(
            tab + '.' + col, colwidth, min(colwidth, 80), value=dat.get(col, ''))})
    return render.Section(colist=['title', 'type', 'value', 'new_value'], range=[render.Range(entry=entries)],
                          noheaders=True, header=header)


# ------- links ----------------------------------------------------

COBRA = 1  # offline
MBXFDOC = 2
COMPARE = 3  # no scraper
WIKIA = 4
TOYVAN = 5
PSDC = 6
AREH = 7
DAN = 8
MBXF = 9
CF = 10
KULIT = 11
DCPLUS = 12
MCCH = 13  # offline
MBDB = 14
MBXU = 15
LW = 16
YT = 17

def_re_str = r'''<a\s+href=['"](?P<u>[^'"]*)['"].*?>(?P<t>.*?)</a>'''


def url_fetch(url, data=None):
    pass


class LinkScraper(object):
    def_re = re.compile(def_re_str, re.I | re.M | re.S)

    def __init__(self, pif):
        self.pif = pif

    def url_fetch(self, url):
        return url_fetch(url, None)

    def links_parse(self, url):
        data = self.url_fetch(url)
        return [(x, useful.printablize(y)) for x, y in self.def_re.findall(data)]

    def is_valid_link(self, url, lnk):
        return not lnk.startswith('mailto:') and not lnk.startswith('javascript:')

    def clean_link(self, lnk):
        return lnk

    def clean_name(self, lnk, txt):
        return txt.replace('<', '[').replace('>', ']')

    def calc_page_id(self, lnk, txt):
        return ''

    def clean_page_id(self, page_id):
        if not page_id.startswith('single'):
            return ''
        page_id = page_id[7:]
        if mod := self.pif.dbh.make_man_item(self.pif.dbh.fetch_casting(page_id)):
            return 'single.' + mod.id
        if mod := self.pif.dbh.fetch_casting_by_alias(page_id):
            return 'single.' + mod['casting.id']
        return ''

    def scrape_link(self, url, lnk, txt):
        return {
            'page_id': self.calc_page_id(lnk, txt),
            'url': useful.fmt.urljoin(url, self.clean_link(lnk)),
            'name': self.clean_name(lnk, txt),
        }


class LinkScraperMBXFDOC(LinkScraper):
    lid = MBXFDOC


class LinkScraperWIKIA(LinkScraper):
    lid = WIKIA


class LinkScraperTOYVAN(LinkScraper):
    lid = TOYVAN


class LinkScraperPSDC(LinkScraper):
    lid = PSDC

    def is_valid_link(self, url, lnk):
        return super().is_valid_link(url, lnk) and ('index.htm' not in lnk)

    def links_parse(self, url):
        lnks = []
        for lnk in super().links_parse(url):
            for olnk in lnks:
                if olnk[0] == lnk[0]:
                    olnk[1] = olnk[1].strip() + ' ' + lnk[1].strip()
                    break
            else:
                lnks.append([lnk[0], lnk[1].strip()])
        return lnks

    def calc_page_id(self, lnk, txt):
        return 'single.' + txt[:txt.find(' ')]

    def clean_name(self, lnk, txt):
        return mbdata.angle_re.sub('', txt).strip()


class LinkScraperAREH(LinkScraper):
    lid = AREH
    site_re_str = r'''<option value="(?P<u>[^'"]*)">(?P<t>.*?)</option>'''

    def links_parse(self, url):
        data = self.url_fetch(url)
        return re.compile(self.site_re_str, re.I | re.M | re.S).findall(data)

    def clean_link(self, lnk):
        return lnk[5:] if lnk.startswith('Data_') else lnk


class LinkScraperDAN(LinkScraper):
    lid = DAN

    def is_valid_link(self, url, lnk):
        return lnk.startswith('../mb') or (super().is_valid_link(url, lnk) and
                                           not lnk.startswith('man') and not lnk.startswith('../') and
                                           not lnk.startswith('http://'))

    def calc_page_id(self, lnk, txt):
        txt = self.clean_name(lnk, txt)
        return self.clean_page_id('single.' + txt[:txt.find(' ')]) if txt else ''

    def clean_name(self, lnk, txt):
        return mbdata.angle_re.sub('', txt).strip()


class LinkScraperMBXF(LinkScraper):
    lid = MBXF


class LinkScraperCF(LinkScraper):
    lid = CF

    def clean_name(self, lnk, txt):
        return mbdata.angle_re.sub('', txt)


class LinkScraperKULIT(LinkScraper):
    lid = KULIT


class LinkScraperDCPLUS(LinkScraper):
    lid = DCPLUS


class LinkScraperMBDB(LinkScraper):
    lid = MBDB

    def links_parse(self, url):
        if 'list.php' in url:
            return super().links_parse(url)
        topdata = self.url_fetch(url)
        top_re_str = r'''<a\s+href=['"](?P<u>list.php?[^'"]*)['"].*?>(?P<t>.*?)</a>'''
        toplinks = re.compile(top_re_str, re.I | re.M | re.S).findall(topdata)
        links = []
        for lnk in toplinks:
            links.extend(super().links_parse(useful.fmt.urljoin(url, lnk[0])))
        return links

    def is_valid_link(self, url, lnk):
        return super().is_valid_link(url, lnk) and not ('list.php' in lnk or 'index.php' in lnk)

    def calc_page_id(self, lnk, txt):
        return 'single.MB' + self.clean_name(lnk, txt) if 'showcar.php' in lnk else ''

    def clean_name(self, lnk, txt):
        return lnk[lnk.rfind('=') + 1:]


class LinkScraperMBXU(LinkScraper):
    lid = MBXU

    def url_fetch(self, url):
        urlp = urllib.parse.urlparse(url)
        url = urllib.parse.urlunparse(urlp[:3] + ('', '', ''))
        data = urllib.parse.parse_qs(urlp.query)
        return url_fetch(url, data)


class LinkScraperLW(LinkScraper):
    lid = LW


class LinkScraperYT(LinkScraper):
    lid = YT
    def_re = re.compile(r'''<a href="(?P<url>/watch\?[^"]*)"\s.*?\stitle="(?P<name>[^"]*)"''')

    def links_parse(self, url):
        links = super().links_parse(url)
        return [x for x in links if '/watch?' in x[0]]

    def calc_page_id(self, lnk, txt):
        return 'links.others'


link_scraper = {
    MBXFDOC: LinkScraperMBXFDOC,
    WIKIA: LinkScraperWIKIA,
    TOYVAN: LinkScraperTOYVAN,
    PSDC: LinkScraperPSDC,
    AREH: LinkScraperAREH,
    DAN: LinkScraperDAN,
    MBXF: LinkScraperMBXF,
    CF: LinkScraperCF,
    KULIT: LinkScraperKULIT,
    DCPLUS: LinkScraperDCPLUS,
    MBDB: LinkScraperMBDB,
    MBXU: LinkScraperMBXU,
    LW: LinkScraperLW,
    YT: LinkScraperYT,
}


def add_links(pif):
    if pif.form.has('save'):
        return add_links_final(pif)
    elif pif.form.has('url'):
        return add_links_scrape(pif)
    return add_links_ask(pif)


def add_links_ask(pif):
    '''Top level of phase 1.'''
    asslinks = pif.dbh.fetch_link_lines(flags=config.Flag.LINK_LINE_ASSOCIABLE)

    entries = [
        {'title': "URL to scrape:", 'value': pif.form.put_text_input("url", 256, 80, value='')},
        {'title': "Section ID:", 'value': pif.form.put_text_input("section_id", 256, 80, value='single')},
        {'title': "Associated Link:", 'value': pif.form.put_select(
            'associated_link', [(0, '')] + [(x['link_line.id'], x['link_line.name']) for x in asslinks])},
        {'title': '', 'value': pif.form.put_button_input()},
    ]

    header = '<form name="mass" action="/mass/links/">' + pif.create_token()
    footer = "</form><p>"

    for lnk in asslinks:
        if lnk['link_line.id'] in link_scraper:
            llink = useful.fmt.link(lnk['link_line.url'], lnk['link_line.name'])
            footer += f"{lnk['link_line.id']} {llink}<br>\n"
    lsections = [render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], note='', noheaders=True,
                                header=header, footer=footer)]
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


# +-----------------+--------------+------+-----+---------+----------------+
# | Field           | Type         | Null | Key | Default | Extra          |
# +-----------------+--------------+------+-----+---------+----------------+
# | id              | int(11)      | NO   | PRI | NULL    | auto_increment |
# | page_id         | varchar(20)  | NO   |     |         |                |
# | section_id      | varchar(20)  | YES  |     |         |                |
# | display_order   | int(3)       | YES  |     | 0       |                |
# | flags           | int(11)      | YES  |     | 0       |                |
# | associated_link | int(11)      | YES  |     | 0       |                |
# | last_status     | varchar(5)   | YES  |     | NULL    |                |
# | link_type       | varchar(1)   | YES  |     |         |                |
# | country         | varchar(2)   | YES  |     |         |                |
# | url             | varchar(256) | YES  |     |         |                |
# | name            | varchar(128) | YES  |     |         |                |
# | description     | varchar(512) | YES  |     |         |                |
# | note            | varchar(256) | YES  |     |         |                |
# +-----------------+--------------+------+-----+---------+----------------+
# 8412 | single.MB897 | single | 7 | 0 | 7 | 200 | l || http://www.areh.de/HTML/Bas1142.html | Blaze Blaster(2013) |||
# 8413 | single.MB899 | single | 7 | 0 | 7 | 200 | l || http://www.areh.de/HTML/Bas1144.html | Questor(2013)       |||


def add_links_scrape(pif):
    '''Top level of phase 2.'''
    url = pif.form.get_raw('url')
    site = pif.form.get_int('associated_link')
    scraper = link_scraper.get(site)
    if not scraper:
        raise useful.SimpleError(f"no scraper for {site}", status=404)
    scraper = scraper(pif)

    header = '<form method="post" action="/mass/links/">' + pif.create_token()

    columns = ['ch', 'url', 'page_id', 'name', 'description', 'country']
    found = 0
    cnt = 1
    entries = []

    for lnk, txt in scraper.links_parse(url):
        if not scraper.is_valid_link(url, lnk):
            continue
        dat = scraper.scrape_link(url, lnk, txt.strip())
        if pif.dbh.fetch_link_line_url(dat['url']):
            found += 1
            continue
        entries.append({
            'ch': pif.form.put_checkbox(f'ch.{cnt}', [('1', '')], checked=['1']),
            'url': useful.fmt.link(dat['url']) + pif.form.put_hidden_input({f'url.{cnt}': dat['url']}),
            'page_id': pif.form.put_text_input(f'page_id.{cnt}', 256, 20, dat['page_id']),
            'name': pif.form.put_text_input(f'name.{cnt}', 256, 40, dat['name']),
            'description': pif.form.put_text_input(f'description.{cnt}', 256, 20, ''),
            'country': pif.form.put_text_input(f'country.{cnt}', 2, 2, ''),
        })
        cnt += 1
    footer = f"{pif.form.put_button_input('save')} {found} found and dropped</form>"

    lsections = [render.Section(colist=columns, range=[render.Range(entry=entries)],
                                header=header, footer=footer)]
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


def add_links_final(pif):
    '''Top level of phase 3.'''
    # print(pif.form, '<hr>')
    site = pif.form.get_int('associated_link')
    # cheating: leaving the dot off here removes it from the get_dict call.
    ostr = ''
    for key in pif.form.roots(start='page_id'):
        link_vals = pif.form.get_dict(end=key)
        if link_vals.get('ch'):
            del link_vals['ch']
            link_vals.update({
                'display_order': site,
                'flags': 0, 'country': link_vals.get('country', ''),
                'description': link_vals.get('description', ''),
                'associated_link': site, 'page_id': link_vals.get('page_id', ''),
                'note': '', 'last_status': None, 'link_type': 'l'})
            ostr += str(link_vals)
            ostr += ' ' + str(pif.dbh.insert_link_line(link_vals, verbose=True))
            ostr += '<br>\n'
    return pif.ren.format_template('blank.html', content=ostr)

# ------- book -----------------------------------------------------

# +-----------+-------------+------+-----+---------+----------------+
# | Field     | Type        | Null | Key | Default | Extra          |
# +-----------+-------------+------+-----+---------+----------------+
# | id        | int(11)     | NO   | PRI | NULL    | auto_increment |
# | author    | varchar(64) | YES  |     |         |                |
# | title     | varchar(64) | YES  |     |         |                |
# | publisher | varchar(32) | YES  |     |         |                |
# | year      | varchar(4)  | YES  |     |         |                |
# | isbn      | varchar(16) | YES  |     |         |                |
# | flags     | int(11)     | YES  |     | 0       |                |
# | pic_id    | varchar(16) | YES  |     |         |                |
# +-----------+-------------+------+-----+---------+----------------+


def add_book(pif):
    if pif.form.has('save'):
        return add_book_final(pif)
    elif pif.form.has('clone'):
        return add_book_ask(pif, pif.form.get_int('id'))
    return add_book_ask(pif)


def add_book_ask(pif, book_id=None):
    book = {}
    if book_id:
        book = pif.dbh.fetch_book(where=f"id={book_id}")
        book = book[0] if book else {}

    header = '<form name="mass" action="/mass/book/">' + pif.create_token()
    entries = [
        {'title': "ID:",
         'value': pif.form.put_text_input("id", 64, 64, value='') + pif.form.put_button_input('clone')},
    ]
    lsections = [render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], noheaders=True,
                                header=header, footer='<br>')]
    entries = [
        {'title': "Author:",
         'value': pif.form.put_text_input("author", 64, 64, value=book.get('book.author', ''))},
        {'title': "Title:", 'value': pif.form.put_text_input("title", 64, 64, value=book.get('book.title', ''))},
        {'title': "Publisher:",
         'value': pif.form.put_text_input("publisher", 32, 32, value=book.get('book.publisher', ''))},
        {'title': "Year:", 'value': pif.form.put_text_input("year", 4, 4, value=book.get('book.year', ''))},
        {'title': "ISBN:", 'value': pif.form.put_text_input("isbn", 16, 16, value=book.get('book.isbn', ''))},
        {'title': "Hidden:", 'value': pif.form.put_checkbox('hidden', [('1', 'yes')])},
        {'title': "Picture ID:",
         'value': pif.form.put_text_input("pic_id", 16, 16, value=book.get('book.pic_id', ''))},
        {'title': "Picture URL:", 'value': pif.form.put_text_input("pic_url", 256, 80, value='')},
        {'title': '', 'value': (
            pif.form.put_button_input('save') + pif.form.put_button_reset('mass') +
            useful.fmt.button('book', '/biblio/', args={'edit': 1}) +
            useful.fmt.button('edit', '/editor/book/'))}
    ]
    footer = "</form><p>"
    lsections.append(render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)],
                                    noheaders=True, footer=footer))
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


def add_book_final(pif):
    ostr = str(pif.form) + '<br>'
    if not pif.form.has('title'):
        raise useful.SimpleError("No title supplied.", status=404)
    if pif.form.get_raw('isbn'):
        if pif.dbh.fetch_book(where=f"isbn='{pif.form.get_raw('isbn')}'"):
            raise useful.SimpleError("That isbn is already in use.")
    if pif.form.get_raw('pic_id') and pif.form.get_raw('pic_url'):
        if pif.dbh.fetch_book(where=f"pic_id='{pif.form.get_raw('pic_id')}'"):
            raise useful.SimpleError("That pic_id is already in use.")
        images.grab_url_file(pif.form.get_raw('pic_url'), '.' + config.ImgDir.BOOK.top, pif.form.get_raw('pic_id'))
    vals = {
        'author': pif.form.get_raw('author'),
        'title': pif.form.get_raw('title'),
        'publisher': pif.form.get_raw('publisher'),
        'year': pif.form.get_raw('year'),
        'isbn': pif.form.get_raw('isbn'),
        'flags': config.Flag.ITEM_HIDDEN if pif.form.get_int('flags') else 0,
        'pic_id': pif.form.get_raw('pic_id'),
    }
    ostr += str(vals)
    ostr += str(pif.dbh.write('book', vals, newonly=True, tag='mass_book', verbose=True)) + '<br>'
    if vals['pic_id']:
        ostr += pif.ren.img.format_required(vals['pic_id'], pdir='.' + config.ImgDir.BOOK.top)
    return pif.ren.format_template('blank.html', content=ostr)


# ------- ads ------------------------------------------------------


def add_ads(pif):
    if pif.form.has('save'):
        return add_ads_final(pif)
    return add_ads_ask(pif)
    # 'base_id': ['id', 'first_year', 'model_type'='AD', 'rawname', 'description', 'flags'=0],
    # 'publication': ['id', 'country', 'section_id'='ca'],


def add_ads_ask(pif):
    ad_id = pif.form.get_raw('id')
    if pif.dbh.fetch_publication(ad_id):
        raise useful.SimpleError('Duplicate ID.')
    o_ad_id = pif.form.get_raw('id')
    yr = pif.form.get_raw('year')
    cy = pif.form.get_raw('country')
    desc = pif.form.get_raw("description")
    ad = {}
    if ad_id.startswith('ad'):
        ad = pif.dbh.fetch_publication(ad_id)
        ad = ad if ad else {}
    elif yr and cy:
        ad_id = 'ad' + cy.lower() + str(yr)
        ads = pif.dbh.fetch_publications(country=cy, year=yr, order='base_id.id', model_type='AD')
        ad_id += chr(ord(ads[-1]['base_id.id'][8]) + 1) if ads else 'a'

    header = '<form name="mass" action="/mass/ads/">' + pif.create_token()
    if desc == ad_id and '_' in desc:
        desc = desc[desc.find('_') + 1:].replace('_', ' ').title()
    if not yr and not cy and ad_id.startswith('ad'):
        if ad_id[4:8].isdigit():
            yr = ad_id[4:8]
        cy = ad_id[2:4].upper()
    name = f"Advertisement ;- {mbdata.Country.get(cy, 'International')}{f' - {yr}' if yr else ''}"
    entries = [
        {'title': "ID:", 'value': pif.form.put_text_input("id", 64, 64, value=ad_id)},
        {'title': "Raw Name:", 'value': pif.form.put_text_input("rawname", 64, 64, value=name)},
        {'title': "Description:", 'value': pif.form.put_text_input("description", 64, 64, desc)},
        {'title': "Year:", 'value': pif.form.put_text_input("first_year", 4, 4, value=yr)},
        {'title': "Country:", 'value': pif.form.put_text_input("country", 16, 16, value=cy)},
        {'title': '', 'value': pif.form.put_button_input('save') + pif.form.put_button_reset('mass')},
    ]
    footer = pif.form.put_hidden_input(o_id=o_ad_id)
    footer += "</form><p>" + pif.ren.img.format_required(o_ad_id, pdir=config.ImgDir.ADS.top, largest='e')
    lsections = []
    lsections.append(render.Section(colist=['title', 'value'],
                                    range=[render.Range(entry=entries)], noheaders=True, header=header, footer=footer))
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=lsections), nofooter=True)


def add_ads_final(pif):
    ostr = str(pif.form) + '<br>'
    if not pif.form.has('id'):
        raise useful.SimpleError("No id supplied.")
    ad_id = pif.form.get_raw('id')
    if pif.dbh.fetch_publication(ad_id):
        raise useful.SimpleError('Duplicate ID.')
    ostr += str(pif.dbh.add_new_base_id({
        'id': ad_id,
        'first_year': pif.form.get_raw('first_year'),
        'model_type': 'AD',
        'rawname': pif.form.get_raw('rawname'),
        'description': pif.form.get_raw('description'),
        'flags': 0,
    })) + '<br>'
    # 'publication': ['id', 'country', 'section_id'='ca'],
    ostr += str(pif.dbh.add_new_publication({
        'id': ad_id,
        'country': pif.form.get_raw('country'),
        'section_id': '',
    })) + '<br>'
    o_id = pif.form.get_raw('o_id')
    if o_id and o_id != ad_id and os.path.exists(f'{config.ImgDir.ADS.rel}/{o_id}.jpg'):
        useful.fil.mover(f'{config.ImgDir.ADS.rel}/{o_id}.jpg', f'{config.ImgDir.ADS.rel}/{ad_id}.jpg', mv=True)
    return pif.ren.format_template('blank.html', content=ostr)

# ------- matrix ---------------------------------------------------

# should be able to either edit an existing or create a new matrix here


def add_matrix(pif):
    if pif.form.has('save'):
        add_matrix_save(pif)
    elif pif.form.get_raw('section_id'):
        return add_matrix_form(pif)
    return add_matrix_ask(pif)


def add_matrix_ask(pif):
    llineup = render.Listix()
    pid = pif.form.get_raw('id')
    if '.' in pid:
        pid = pid[pid.find('.') + 1:]
    header = '<form action="/mass/matrix/">' + pif.create_token()
    entries = [
        {'title': 'Year:', 'value': pif.form.put_text_input("year", 4, 4)},
        {'title': 'Page ID:', 'value': pif.form.put_text_input("page_id", 24, 24)},
        {'title': 'Page Name (if new):', 'value': pif.form.put_text_input("page_name", 48, 48)},
        {'title': 'Section ID:', 'value': pif.form.put_text_input("section_id", 24, 24, value=pid)},
        {'title': 'Number of Models:', 'value': pif.form.put_text_input("num", 4, 4)},
        {'title': 'Model List File:', 'value': pif.form.put_text_input("models", 80, 80)},
        {'title': 'Ref ID:', 'value': pif.form.put_text_input("ref_id", 80, 80)},
        {'title': '', 'value': 'bar file: num|man_id|name -- only one of: number, file, ref_id'},
        {'title': '', 'value': pif.form.put_button_input()},
    ]
    footer = pif.form.put_hidden_input(verbose='1')
    footer += "</form>"
    llineup.section.append(
        render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)], noheaders=True,
                       header=header, footer=footer))
    header = f'<form action="/id/vars/" name="vars" method="post">{pif.create_token()}'
    entries = [
        {'title': '', 'value': 'Model Search'},
        {'title': 'MAN:', 'value': pif.form.put_text_input("mod", 12, 12)},
        {'title': 'Body:', 'value': pif.form.put_text_input("text_body", 24, 24)},
        {'title': 'Note:', 'value': pif.form.put_text_input("text_note", 24, 24)},
        {'title': '', 'value': pif.form.put_button_input()},
    ]
    footer = pif.form.put_hidden_input(edt='1')
    footer += "</form>"
    llineup.section.append(render.Section(
        colist=['title', 'value'], range=[render.Range(entry=entries)], noheaders=True, header=header, footer=footer))
    return pif.ren.format_template('simplix.html', listix=llineup, nofooter=True)


'''
page_info_create = {
    'id': page_id,
    'flags': 0,
    'format_type': 'matrix',
    'title': page_name,
    'pic_dir': 'pic/prod/series',
}

section_create = {
    'id': section_id,
    'page_id': page_id,
    'display_order': 2,  # highest plus one
    'flags': 0,
    'name': year,
    'columns': 3,
    'start': 0,
}

matrix_model_create = {
    'section_id': section_id,
    'display_order': num,
    'page_id': page_id,
    'range_id': num,
    'mod_id': man_id,
    'flags': 0,
    'name': name,
}
'''


def add_matrix_form(pif):
    # add picture info.  add vs ref info.
    year = pif.form.get_raw('year')
    page_id = pif.form.get_raw('page_id')
    section_id = pif.form.get_raw('section_id')
    ref_id = pif.form.get_raw('ref_id')
    page = pif.dbh.fetch_page(id=page_id)
    section = pif.dbh.fetch_section(page_id=page_id, sec_id=section_id)
    category = ''
    useful.msg.write('page', str(page))
    useful.msg.write('section', str(section))

    header = '<hr>\n'
    header += str(pif.form) + '<hr>\n'
    header += '<form action="/mass/matrix/" method="post">\n' + pif.create_token()
    header += pif.form.put_hidden_input(verbose=1)

    if page:
        header += id_attributes(pif, 'page_info', page)
    else:
        page = {
            'id': page_id,
            'flags': 1,
            'format_type': 'matrix',
            'pic_dir': 'pic/prod/series',
        }

    if section:
        header += id_attributes(pif, 'section', section)
    else:
        section = {
            'id': section_id,
            'page_id': page_id,
            'columns': 4,
        }

    linmod = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model(
        where={"mod_id": f"'{page_id}'", "picture_id": f"'{section_id}'"}))
    linmod = linmod[0] if linmod else {
        'id': 0,  # delete later
        'base_id': f'{year}X1100',
        'mod_id': page_id,
        'sub_id': section_id,
        'number': 0,
        'flags': 0,
        'style_id': 'lg',
        'region': 'X.11',
        'year': year,
        'name': page.get('name', ''),
        'page_id': 'year.' + year,
    }
    linmod['flags'] = linmod['flags'] or 0

    llistix = render.Listix(note=header)
    llistix.section.append(entry_form(pif, 'page_info', page))
    llistix.section.append(entry_form(pif, 'section', section if isinstance(section, dict) else section.todict()))
    llistix.section.append(entry_form(
        pif, 'lineup_model', linmod,
        note=pif.form.put_checkbox('nope', [('1', 'nope')], ['1'] if not linmod['id'] else [])))

    mm, category = add_matrix_model(pif, section, ref_id)
    llistix.section.append(mm)
    llistix.section[0].range[-1].entry.append({
        'title': 'category', 'type': 'varchar(8)', 'value': category,
        'new_value': pif.form.put_text_input('category', 8, 8, value=category) + ' for variation_select'})

    footer = ''
    footer += pif.form.put_button_input("save")
    footer += '</form>'
    llistix.section[-1].footer = footer

    return pif.ren.format_template('simplix.html', listix=llistix)


def add_matrix_model(pif, section, ref_id=None):
    category = ''
    cols = ['display_order', 'mod_id', 'var_id', 'name', 'range_id', 'flags', 'edit']
    # rewrite this; could now come from a file, preloaded
    # also, with a ref_id, could be read via varsels

    def mod_name(mod):
        return mod.get('matrix_model.name', mod.get('base_id.rawname', ''))

    if ref_id:
        models = pif.dbh.fetch_variation_by_select(ref_id=ref_id, sec_id=section['id'])
        category = models[0]['vs.category'] if models else section['id'] if section else ''
        mmodels = {x['vs.ran_id']: {
            'matrix_model.section_id': section['id'],
            'matrix_model.display_order': x['vs.ran_id'],
            'matrix_model.page_id': section['page_id'],
            'matrix_model.range_id': x['vs.ran_id'],
            'matrix_model.mod_id': x['b.id'],
            'matrix_model.flags': 0,
            'matrix_model.name': x['b.rawname'],
        } for x in models}
    else:
        mmodels = {x + 1: {'matrix_model.display_order': x + 1, 'vars': []} for x in range(pif.form.get_int('num'))}
        mmodelsdb = pif.dbh.fetch_matrix_models_variations(section['page_id'], section=section['id'])
        for mmdb in mmodelsdb:
            if mmdb['vs.sec_id'] and mmdb['vs.sec_id'] != section['id']:
                continue
            if mmdb['vs.category']:
                category = mmdb['vs.category']
            dispo = mmdb['matrix_model.display_order']
            if dispo not in mmodels:
                mmodels[dispo] = {'matrix_model.display_order': dispo, 'vars': []}
            if mmodels[dispo].get('matrix_model.id'):
                useful.msg.write(
                    'duplicate matrix_model entry found:', mmodels[dispo]['matrix_model.id'], mmdb['matrix_model.id'])
            mmodels[dispo].update(mmdb)
            if mmdb['v.var']:
                mmodels[dispo]['vars'].append(mmdb['v.var'])

    entries = [
        {
            'mod_id': (pif.form.put_hidden_input(
                {f'mm.id.{key}': mod.get('matrix_model.id', ''),
                 f'mm.matrix_id.{key}': mod.get('matrix_model.matrix_id', '')}) +
                useful.fmt.link(f"/id/{mod.get('matrix_model.mod_id', '')}/", mod.get('matrix_model.mod_id', '')) + ' ' +
                pif.form.put_text_input(f"mm.mod_id.{key}", 8, 8, value=mod.get('matrix_model.mod_id', ''))),
            'var_id': pif.form.put_text_input(
                f"mm.var_id.{key}", 20, 20, value='/'.join(sorted(set(mod.get('vars', []))))),
            'display_order': 'disp ' + pif.form.put_text_input(
                f"mm.display_order.{key}", 3, 3, value=mod.get('matrix_model.display_order', '')),
            'edit': useful.fmt.button(
                'edit', useful.fmt.editor_link(
                    'matrix_model',
                    **pif.dbh.make_row_id('matrix_model', mod, 'matrix_model' + '.'))) + str(mod.get('matrix_model.id', '')),
            'name': pif.form.put_text_input(f"mm.name.{key}", 80, 20, value=mod_name(mod)),
            'range_id': pif.form.put_text_input(
                f"mm.range_id.{key}", 4,
                value=mod.get('matrix_model.range_id', mod.get('matrix_model.display_order', '0'))),
            'flags': pif.form.put_text_input(f"mm.flags.{key}", 4, value=str(mod.get('matrix_model.flags', 0))),
        }
        for key, mod in sorted(mmodels.items())]

    return render.Section(colist=cols, range=[render.Range(entry=entries)], header='matrix_model<br>',
                          note=pif.form.put_checkbox('mmclear', [('1', 'clear')], ['1'])), category


def add_matrix_save(pif):
    category = pif.form.get_raw('category', '')
    page_info = pif.form.get_dict(start='page_info.')
    section = pif.form.get_dict(start='section.')
    lineup_model = pif.form.get_dict(start='lineup_model.')
    # useful.msg.write('page_info', page_info)
    pif.dbh.insert_or_update_page(page_info)
    # useful.msg.write('section', section)
    pif.dbh.insert_or_update_section(section)
    if not pif.form.get_int('nope'):
        useful.msg.write('lineup_model', lineup_model)
        if 'id' in lineup_model and not lineup_model['id']:
            del lineup_model['id']
        pif.dbh.insert_lineup_model(lineup_model, newonly=False)
    thisis = {'page_id': page_info['id'], 'section_id': section['id']}
    modvars = []
    # this really likes making duplicates.  stahp.
    if pif.form.get('mmclear') == '1':
        useful.msg.write('clearing', page_info['id'], section['id'])
        useful.msg.write(str(pif.dbh.delete_matrix_models(page_id=page_info['id'], sec_id=section['id'])) + '<br>')
    for root in pif.form.roots(start='mm.name'):
        mm = pif.form.get_dict(start='mm.', end=root)
        if not mm.get('mod_id'):
            continue
        if 'id' in mm and (not mm['id'] or not int(mm['id'])):
            del mm['id']
        if 'var_id' in mm:
            modvars.extend([(mm['mod_id'], x) for x in mm['var_id'].split('/')])
            del mm['var_id']
        if not mm.get('name'):
            mod = pif.dbh.fetch_base_id(mm['mod_id'])
            mm['name'] = mod['rawname'].replace(';', ' ')
        mm.update(thisis)
        useful.msg.write('matrix_model', mm)
        pif.dbh.insert_or_update_matrix_model(mm, verbose=True)
    useful.msg.write('MODVARS', modvars)
    useful.msg.write('ref_id', page_info['id'], 'sec_id', section['id'], 'category', category)
    # pif.dbh.update_variation_selects_for_ref(modvars, ref_id=page_info['id'], sec_id=section['id'], category=category)
    useful.msg.write(modvars, page_info['id'], section['id'], category)
    return

    # if pif.form.has('o_id'):  # update existing records
    #     pif.dbh.update_matrix_models(mms)
    #     pif.dbh.update_variation_select_matrix(pms, pif.form.get_raw('matrix.page_id'), pif.form.get_raw('o_id'))

    #     p_table_data = pif.dbh.get_table_data('matrix')
    #     if pif.form.get_raw('o_id') != pif.form.get_raw('matrix.id'):  # change id of matrix
    #         pif.dbh.update_variation_select_subid(
    #             pif.form.get_raw('matrix.id'), pif.form.get_raw('matrix.page_id'), pif.form.get_raw('o_id'))
    #         # ok, this is pretty cool.  I should do this.
    #         if os.path.exists(pif.ren.img.pic_dir + '/' + pif.form.get_raw('o_id') + '.jpg'):
    #             os.rename(pif.ren.img.pic_dir + '/' + pif.form.get_raw('o_id') + '.jpg',
    #                       pif.ren.img.pic_dir + '/' + pif.form.get_raw('matrix.id') + '.jpg')
    #     pif.dbh.update_matrix(pif.form.get_raw('o_id'),
    #                           {x: pif.form.get_raw('matrix.' + x) for x in p_table_data.columns})

    #     p_table_data = pif.dbh.get_table_data('base_id')
    #     pif.dbh.update_base_id(pif.form.get_raw('o_id'),
    #                            {x: pif.form.get_raw('base_id.' + x) for x in p_table_data.columns})

    # else:  # add new records
    #     pif.dbh.add_new_matrix_models(pms)
    #     pif.dbh.update_variation_select_matrix(pms, pif.form.get_raw('matrix.page_id'), pif.form.get_raw('o_id'))
    #     pif.dbh.add_new_matrix(pif.dbh.make_values('matrix', pif.form, 'matrix.'))
    #     pif.dbh.add_new_base_id(pif.dbh.make_values('base_id', pif.form, 'base_id.'))

    # # now do lineup_model separately
    # if not pif.form.get_int('nope'):
    #     values = pif.dbh.make_values('lineup_model', pif.form, 'lineup_model.')
    #     if pif.form.get_int('lineup_model.id'):
    #         # print('update line_model', values, '<br>')
    #         pif.dbh.update_lineup_model({'id': pif.form.get_int('lineup_model.id')}, values)
    #     else:
    #         # print('new line_model', values, '<br>')
    #         linmod = pif.dbh.fetch_lineup_model(where="mod_id='%s'" % values['mod_id'])
    #         if not linmod:  # goddamn bounciness
    #             # print('already<br>')
    #             del values['id']
    #             pif.dbh.insert_lineup_model(values)

    # print(useful.fmt.link("/series/%s/"id=%s" % (pif.form.get_raw('matrix.section_id'),
    # pif.form.get_raw('matrix.id')), "matrix"))


# ------- attr_pics ------------------------------------------------


def add_attr_pics(pif):
    if pif.form.has('save'):
        add_attr_pics_save(pif)
    elif pif.form.get_raw('attr_type'):
        return add_attr_pics_form(pif)
    return add_attr_pics_ask(pif)


def add_attr_pics_ask(pif):
    header = '<form action="/mass/attrpics/">' + pif.create_token()
    entries = [
        {'title': 'Type:', 'value': pif.form.put_select('attr_type', mbdata.ImgAdd.select(), blank='')},
        {'title': '', 'value': (
            f"{pif.form.put_button_input()} "
            f"{useful.fmt.button('customs', '/custom/')} "
            f"{useful.fmt.button('errors', '/errors/')} "
            f"{useful.fmt.button('prepros', '/prepro/')}")}
    ]
    footer = pif.form.put_hidden_input(verbose='1') + "</form>"
    lsection = render.Section(colist=['title', 'value'],
                              range=[render.Range(entry=entries)], noheaders=True, header=header, footer=footer)
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]), nofooter=True)


def add_attr_pics_form(pif):
    pref = pif.form.get_raw('attr_type')
    photogs = [(x['id'], x['name']) for x in pif.dbh.fetch_photographers(config.Flag.ITEM_HIDDEN)]
    credits = {x['photo_credit.name']: x['photo_credit.photographer_id']
               for x in pif.dbh.fetch_photo_credits(path=config.ImgDir.ADD.rel)}
    fl, rl = get_attr_pics(pif, pref)

    def attr_pic_rec(rec, recid):
        img = pref + '_' + rec['mod_id'].lower()
        if rec['picture_id']:
            img += '-' + rec['picture_id']
        pic = useful.fmt.link(
            '/upload/', useful.sym.img(img, alt='', pdir=config.ImgDir.ADD.top, required=True),
            args={'m': rec['mod_id'], 'suff': rec['picture_id'], 'd': f'{config.ImgDir.ADD.rel}'})
        desc = (
            f"{useful.fmt.link(f"/id/{rec['mod_id']}/", rec['mod_id'])} "
            f"{useful.fmt.button('edit', useful.fmt.editor_link('attribute_picture', id=recid))}<br>"
            f"{pif.form.put_text_input(f'pic_id.{recid}', maxlength=4, showlength=4, value=rec['picture_id'])} "
            f"{pif.form.put_checkbox(f'do.{recid}', [('1', 'save')], checked=rec['do'])}<br>"
            f"{pif.form.put_checkbox(f'rm.{recid}', [('1', 'del')])}<br>"
            f"{pif.form.put_hidden_input({f'mod_id.{recid}': rec['mod_id'], f'img.{recid}': img})}"
            f"{pif.form.put_text_input(f'desc.{recid}', maxlength=128, showlength=40, value=rec['description'])}<br>"
            f"Credit: {pif.form.put_select(f'crd.{recid}', photogs, selected=credits.get(img), blank='')}")
        return {
            'pic': pic,
            'desc': desc,
        }

    header = '<hr>\n'
    header += '<form action="/mass/attrpics/" method="post">\n' + pif.create_token()
    header += pif.form.put_hidden_input(verbose=1, attr_type=pref)

    llistix = render.Listix(note=header)
    entries = [attr_pic_rec(rec, rec['id']) for rec in rl]
    lsec = render.Section(colist=['pic', 'desc'], range=[render.Range(entry=entries)], noheaders=True)
    llistix.section.append(lsec)

    entries = [attr_pic_rec(rec, f'n{num}') for num, rec in fl]
    lsec = render.Section(colist=['pic', 'desc'], range=[render.Range(entry=entries)], noheaders=True)
    llistix.section.append(lsec)

    footer = ''
    footer += pif.form.put_button_input("save")
    footer += '</form>'
    llistix.section[-1].footer = footer

    return pif.ren.format_template('simplix.html', listix=llistix)


def get_attr_pics(pif, pref):
    filelist = os.listdir(config.ImgDir.ADD.rel)
    filelist = sorted(list(set([x for x in filelist if x.startswith(pref + '_') and x.endswith('.jpg')])))
    rl = []

    pics = pif.dbh.fetch_attribute_pictures_by_type(pref)
    for pic in pics:
        if not pic.get('base_id.id'):
            useful.msg.write(pic, '<br>')
            continue
        pic_name = (f"{pic['attribute_picture.attr_type']}_{pic['base_id.id'].lower()}" +
                    (f"-{pic['attribute_picture.picture_id']}" if pic['attribute_picture.picture_id'] else '') +
                    ".jpg")
        rec = {'mod_id': pic['base_id.id'], 'attr_id': pic['attribute_picture.attr_id'], 'attr_type': pref,
               'picture_id': pic['attribute_picture.picture_id'], 'description': pic['attribute_picture.description'],
               'id': pic['attribute_picture.id'], 'do': ['1']}
        rl.append(rec)
        if pic_name in filelist:
            filelist.remove(pic_name)
        else:
            pass  # print('no pic for', pic_name)
    rl.sort(key=lambda x: (x['mod_id'].lower(), x['picture_id']))
    num = 1
    fl = []
    for fn in filelist:
        if fn.startswith(pref + '_') and fn.endswith('.jpg'):
            fn = fn[2:-4]
            mod_id, pic_id = fn.split('-', 1) if '-' in fn else [fn, '']
            base_id = pif.dbh.fetch_base_id(mod_id)
            if base_id:
                mod_id = base_id['base_id.id']
            # look mod_id up to get casing
            rec = {'mod_id': mod_id, 'attr_id': 0, 'attr_type': pref, 'picture_id': pic_id, 'description': '', 'do': []}
            fl.append((num, rec))
            num += 1
    return fl, rl


def add_attr_pics_save(pif):
    add_dir = config.ImgDir.ADD.rel
    pref = pif.form.get_raw('attr_type')
    for apid in pif.form.roots(start='mod_id.'):
        inp = pif.form.get_dict(end='.' + apid)
        oimg = pif.form.get_raw('img.' + apid)
        nimg = pref + '_' + inp['mod_id'].lower()
        if inp['pic_id']:
            nimg += '-' + inp['pic_id']
        useful.msg.write(apid, inp, nimg)
        rec = {
            'mod_id': pif.form.get_raw('mod_id.' + apid), 'picture_id': pif.form.get_raw('pic_id.' + apid),
            'description': pif.form.get_raw('desc.' + apid), 'attr_id': 0, 'attr_type': pref,
        }

        if pif.form.get_bool('rm.' + apid):
            useful.msg.write('del', pif.dbh.delete_attribute_picture(apid))
        if pif.form.get_bool('do.' + apid):
            if apid.startswith('n'):
                useful.msg.write('add', pif.dbh.add_attribute_picture(rec))
            else:
                useful.msg.write('upd', pif.dbh.update_attribute_picture(rec, apid))

        if oimg != nimg and not os.path.exists(add_dir + '/' + nimg + '.jpg'):
            useful.fil.mover(add_dir + '/' + oimg + '.jpg', add_dir + '/' + nimg + '.jpg', mv=True)
            if pif.form.get_raw('crd.' + apid, config.ImgDir.ADD.rel, oimg):
                useful.msg.write('crd', pif.dbh.delete_photo_credit(config.ImgDir.ADD.rel, oimg))

        if pif.form.get_raw('crd.' + apid):
            useful.msg.write(
                'crd', pif.dbh.write_photo_credit(pif.form.get_raw('crd.' + apid), config.ImgDir.ADD.rel, oimg))

        useful.msg.write('<br>')


# ------- photogs --------------------------------------------------


def photogs_main(pif):
    if pif.form.has('save'):
        add_photogs_save(pif)
    return add_photogs_form(pif)


def add_photogs_form(pif):
    # pref = pif.form.get_raw('attr_type')
    photographers = sorted(pif.dbh.fetch_photographers(), key=lambda x: x['name'])

    def photog_rec(rec):
        recid = rec['id']
        return {
            'X': pif.form.put_checkbox(f'X.{recid}', [('1', '')],
                                       checked='1' if not rec['flags'] & config.Flag.ITEM_HIDDEN else ''),
            'id': pif.form.put_text_input(f'id.{recid}', maxlength=4, showlength=4, value=rec['id']),
            'name': pif.form.put_text_input(f'name.{recid}', maxlength=32, showlength=32, value=rec['name']),
            'url': pif.form.put_text_input(f'url.{recid}', maxlength=128, showlength=64, value=rec['url']),
        }

    header = '<hr>\n<form action="/mass/photogs/" method="post">\n' + pif.create_token()
    header += pif.form.put_hidden_input(verbose=1)

    footer = pif.form.put_button_input("save")
    footer += useful.fmt.button('add', '/editor/photographer/', args={'id': '', 'add': 1})
    footer += '</form>'

    entries = [photog_rec(rec) for rec in photographers]
    lsec = render.Section(colist=['X', 'id', 'name', 'url'], range=[render.Range(entry=entries)],
                          noheaders=True, footer=footer)
    llistix = render.Listix(section=[lsec], note=header)

    return pif.ren.format_template('simplix.html', listix=llistix)


def add_photogs_save(pif):
    for phid in pif.form.roots(start='id.'):
        inp = pif.form.get_dict(end='.' + phid)
        flags = config.Flag.ITEM_HIDDEN if inp.get('X') else 0
        useful.msg.write(phid, inp, flags)
        # rec = {
        #     'id': inp['id'],
        #     'name': inp['name'],
        #     'url': inp['url'],
        #     'flags': flags,
        # }

        useful.msg.write('<br>')


# ------- period ---------------------------------------------------

# add/edit issue
# add/edit articles

def period_main(pif):
    if pif.form.has('save'):
        period_save(pif)

    period_id = pif.form.get_id('period')
    issue_id = pif.form.get_id('issue')
    if issue_id:
        return period_edit_issue(pif, issue_id)
    if period_id:
        return period_list(pif, period_id)
    return period_ask(pif)


def period_ask(pif, period_id=None):
    wheres = [f'flags&{config.Flag.BOOK_MAGAZINE}={config.Flag.BOOK_MAGAZINE}']
    if period_id:
        wheres.append(f'pub_id={period_id}')
    header = f'<form action="{make_action(pif)}>'
    footer = "</form>"
    llistix = render.Listix(section=[render.Section(colist=['q', 'a'], range=[render.Range(
        entry=[{'q': 'Periodical', 'a': pif.form.put_select('period', [
            (x['id'], x['title']) for x in pif.dbh.depref('book', pif.dbh.fetch_book(where=wheres))])},
            {'q': '', 'a': pif.form.put_button_input('submit')}])],
        noheaders=True, footer=footer)], note=header)

    return pif.ren.format_template('simplix.html', listix=llistix)

    # book ['id', 'author', 'title', 'publisher', 'year', 'isbn', 'flags', 'pic_id']
    # periodical ['id', 'pub_id', 'volume', 'issue', 'date', 'pages']
    # article ['id', 'per_id', 'title', 'author', 'page']


def period_list(pif, period_id):
    table = pif.dbh.get_table_data('periodical')
    wheres = [f'pub_id={period_id}']
    header = '<form>'
    footer = "</form>"

    def ent(x):
        x = pif.dbh.depref('periodical', x)
        x['id'] = useful.fmt.link(url=f'/mass/period/issue={x["id"]}', txt=str(x['id']))
        return x

    entries = [ent(x) for x in pif.dbh.fetch('periodical', where=wheres, tag='MassPeriod', verbose=True)]
    llistix = render.Listix(section=[render.Section(colist=table.columns, range=[render.Range(
        entry=entries)],
        footer=footer)], note=header)

    return pif.ren.format_template('simplix.html', listix=llistix)


def period_edit_issue(pif, period_id):
    table = pif.dbh.get_table_data('article')
    wheres = [f'per_id={period_id}']
    header = '<form>'
    footer = "</form>"

    def ent(x):
        x = pif.dbh.depref('article', x)
        return x

    entries = [ent(x) for x in pif.dbh.fetch('article', where=wheres, tag='MassPeriod', verbose=True)]
    llistix = render.Listix(section=[render.Section(colist=table.columns, range=[render.Range(
        entry=entries)],
        footer=footer)], note=header)

    return pif.ren.format_template('simplix.html', listix=llistix)


def period_save(pif):
    pass


# ------- mbusa ----------------------------------------------------


def mbusa_main(pif):
    table = pif.dbh.get_table_data('mbusa')
    mod_id = pif.form.get_id('mod') or None
    var_id = pif.form.get_id('var') or None
    date = pif.form.get_id('date') or None
    footer = header = ''

    def ent(x):
        x = pif.dbh.depref('mbusa', x)
        if x['var_id']:
            x['var_id'] = useful.fmt.link(f'/id/{x["mod_id"]}/{x["var_id"]}/?edt=1', x["var_id"])
        x['mod_id'] = useful.fmt.link(f'/id/{x["mod_id"]}/', x["mod_id"])
        x['id'] = useful.fmt.link(useful.fmt.editor_link('mbusa', id=x['id']), str(x['id']))
        return x

    entries = [ent(x) for x in pif.dbh.fetch_mbusa_entries(mod_id, var_id, date)]
    footer = f'{len(entries)} rows'
    llistix = render.Listix(
        section=[render.Section(colist=table.columns, range=[render.Range(entry=entries)], footer=footer)], note=header)

    return pif.ren.format_template('simplix.html', listix=llistix)


# ------- vehicle type ---------------------------------------------


def vt_edit(pif):
    pif.get_vehicle_types()
    if pif.form.get('vtset'):
        for key in pif.form.keys(start='vt_'):
            val = ''.join(pif.form.get_list(key))
            pif.dbh.write_casting(values={'vehicle_type': val}, id=key[3:])
        for key in pif.form.keys(start='vm_'):
            pif.dbh.write_casting(values={'make': pif.form.get_str(key)}, id=key[3:])
            pif.dbh.update_casting_make(key[3:], pif.form.get_str(key), verbose=True)
        for key in pif.form.keys(start='co_'):
            pif.dbh.write_casting(values={'country': pif.form.get_str(key)}, id=key[3:])

    manitem = pif.dbh.make_man_item(pif.dbh.fetch_casting(pif.form.get_id('mod_id')))
    manitem.flag = (manitem.country or "") + ' '
    if manitem.country in pif.flago:
        manitem.flag += pif.ren.img.format_flag(manitem.country, pif.flago[manitem.country])
    elif manitem.unlicensed == '-':
        manitem.flag = pif.ren.img.format_art('mbx.gif')
    manitem.makename = ' - '.join([
        useful.fmt.link(
            f"/make/{x.get('vehicle_make.id', 'unk') or 'unl'}/",
            x.get('vehicle_make.name', 'unset') or 'unlicensed') for x in pif.dbh.fetch_casting_makes(manitem.id)])
    sel = '<br>'.join([
        pif.form.put_checkbox(f'vt_{manitem.id}',
                              [[x, mbdata.VehicleType[x].value] for x in mbdata.VehicleType.chars()[:14]],
                              checked=manitem.vehicle_type),
        pif.form.put_checkbox(f'vt_{manitem.id}',
                              [[x, mbdata.VehicleType[x].value] for x in mbdata.VehicleType.chars()[14:]],
                              checked=manitem.vehicle_type),
        'make: ' + pif.form.put_text_input(f'vm_{manitem.id}', 3, 3, value=manitem.make),
        'country: ' + pif.form.put_text_input(f'co_{manitem.id}', 2, 2, value=manitem.country),
        pif.form.put_hidden_input(vtset=1, mod_id=manitem.id)])
    pif.ren.title = 'Vehicle Type Editor'
    return build_simple_kv_listix(pif, [
        ('name', f"{manitem.rawname}<br>{manitem.makename}<br>{manitem.flag}"),
        ('pic', useful.fmt.link(
            f'/id/{manitem.id}/', pif.ren.img.format_required([
                f"{manitem.picture_id or manitem.id}"] + [f"{s[8:]}" for s in manitem.descs if s.startswith('same as ')],
                pdir=config.ImgDir.MAN.rel, largest='s', made=manitem.made))),
        ('vehicle type', sel),
        ('', pif.form.put_button_input('do it')),
    ])


# ------- support --------------------------------------------------


def build_simple_kv_listix(pif, entries):
    cols = ['title', 'value']
    return pif.ren.format_template(
        'simplix.html',
        listix=render.Listix(section=[
            render.Section(
                colist=cols,
                range=[render.Range(entry=[{x: y for x, y in zip(cols, z)} for z in entries], styles={'title': '2'})],
                note='', noheaders=True,
                header=pif.form.put_form_start(action=f"/mass/{pif.form.get_raw('tymass')}/", token=pif.dbh.create_token()),
                footer='</form>')]), nofooter=True)


# ------- ----------------------------------------------------------


mass_mains_list = [
    ('lineup', add_lineup_main),
    ('casting', add_casting_main),
    ('pub', add_pub_main),
    ('var', add_var_main),
    ('related', edit_casting_related),
    ('pack', add_pack),
    ('links', add_links),
    ('book', add_book),
    ('ads', add_ads),
    ('matrix', add_matrix),
    ('attrpics', add_attr_pics),
    ('lineup_model', add_lm_main),
    ('matrix_model', add_mm_main),
    ('vehicle_type', vt_edit),
    ('period', period_main),
    ('mbusa', mbusa_main),
]

mass_mains_hidden = {
    'lineup_desc': lineup_desc_main,
    'dates': dates_main,
    'photogs': photogs_main,
    'alias': aliases_main,
    'lm_series': add_lm_series_main,
}


def mass_sections(pif):
    return '\n'.join([useful.fmt.button(x, f'/mass/{x}') for x, y in mass_mains_list])
