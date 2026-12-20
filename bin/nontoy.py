#!/usr/local/bin/python

import os
import string

import basics
import config
import render
import useful

# pagename = 'biblio'

# -- biblio

map_url = '''https://www.google.com/maps/place/'''

biblios = {
    'biblio': {
        'mags': 0,
        'tab': 'book',
        'headers': ['*Author', '*Title', '*Publisher', '*Year', 'ISBN'],
        'show': ['author', 'title', 'publisher', 'year', 'isbn'],
        'sort': 'author',
        'lastsort': 'title',  # last sorting key
        'links': {
            'title': 'pic:pic_id',
            'edit': 'edit:id',
        },
    },
    'bayarea': {
        'tab': 'bayarea',
        'headers': ['*Name', 'Address', '*City', 'State', 'Phone'],
        'show': ['name', 'address', 'city', 'state', 'phone'],
        'sort': 'name',
        'lastsort': 'name',
        'links': {
            'name': 'url:url',
            'address': 'map:address,city,state',
            'edit': 'edit:id',
        },
    },
    'mag': {
        'mags': config.Flag.BOOK_MAGAZINE,
        'tab': 'book',
        'headers': ['*Editor', '*Title', '*Publisher', '*First Year'],
        'show': ['editor', 'title', 'publisher', 'year'],
        'sort': 'title',
        'lastsort': 'title',
        'links': {
            'title': 'issues:id',
            'edit': 'edit:id',
        },
    },
    'issues': {
        'tab': 'periodical',
        'headers': ['*Volume', 'Issue', '*Date', 'Pages'],
        'show': ['volume', 'issue', 'date', 'pages'],
        'sort': 'date',
        'lastsort': 'date',
        'links': {
        },
    },
}


# links (both site links and map links) aren't working.
@basics.cgi_page
def cgi_biblio(pif):
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append(pif.request_uri, pif.ren.title)

    def pic_formatter(x):
        img = pif.ren.img.find_file([str(y) for y in x])
        return ('/' + '/'.join(pif.ren.img.find_file([str(y) for y in x]))) if ''.join(img) else ''

    row_link_formatters = {
        'map': lambda x: '' if '' in x else (map_url + ','.join(x)).replace(' ', '+'),
        'url': lambda x: x[0],
        'pic': pic_formatter,
        'issues': lambda x: f'/biblio/issues/?id={x[0]}',
    }

    period_id = pif.form.get_str('id') if pif.page_id == 'mag' else None
    if period_id:
        # crumb
        pass

    page_info = biblios.get(pif.page_name, {})
    sections = pif.dbh.fetch_sections(page_id=pif.page_id)
    lsection = render.Section(section=sections[0] if sections else None)
    tab_name = page_info.get('tab', pif.page_name)
    pif.dbh.get_table_data(tab_name)
    row_links = page_info.get('links', {})

    wheres = [f'flags&{config.Flag.ITEM_HIDDEN}=0']
    if page_info.get('mags') is not None:
        wheres.append(f'flags&{config.Flag.BOOK_MAGAZINE}={page_info["mags"]}')
    if period_id:
        wheres.append(f'pub_id={period_id}')
    # period
    table = pif.dbh.depref(tab_name, pif.dbh.fetch(tab_name, where=wheres, tag='Biblio', verbose=True))

    lrange = render.Range(entry=list())
    lsection.range = [lrange]

    editable = pif.form.get_bool('edit') and pif.is_allowed('a')
    if editable:
        lsection.colist.append('edit')
        lsection.headers['edit'] = '&nbsp;'
        row_link_formatters['edit'] = lambda x: f'{pif.secure_host}/editor/{tab_name}/?id={x[0]}'
    for key, hdr in zip(page_info['show'], page_info['headers']):
        if hdr.startswith('*'):
            hdr = useful.fmt.link(f'/biblio/{pif.page_name}/', hdr[1:], args={'sort': key})
        lsection.colist.append(key)
        lsection.headers[key] = hdr

    sortkey = []
    this_sort = pif.form.get_str('sort', page_info.get('sort'))
    if this_sort:
        if this_sort.isdigit():
            this_sort = max(0, min(len(lsection.colist) - 1, int(this_sort)))
            this_sort = lsection.colist[this_sort]
        sortkey.append(this_sort)
    if page_info.get('lastsort') and page_info['lastsort'] not in sortkey:
        sortkey.append(page_info['lastsort'])
    if sortkey:
        table.sort(key=lambda x: [x[y] for y in sortkey if y in lsection.colist])

    def bib_field(fdict, field):
        cont = str(fdict.get(field, '&nbsp'))
        url = ''
        if field in row_links:
            if field == 'edit':
                cont = str(fdict['id'])
            cmd, arg = row_links[field].split(':')
            arg = [str(fdict.get(x, getattr(lsection, x, ''))) for x in arg.split(',')]
            if ''.join(arg):
                url = row_link_formatters[cmd](arg)

        edlink = ''
        if field == 'title' and editable:
            if os.path.exists(f"{config.ImgDir.BOOK.rel}/{fdict['pic_id']}.jpg"):
                edlink += ' ' + useful.fmt.link(
                    '/imawidget/', useful.sym.paintbrush(),
                    args={'d': f'{config.ImgDir.BOOK.rel}', 'f': f"{fdict['pic_id']}.jpg"})
            edlink += ' ' + useful.fmt.link(
                '/upload/', useful.sym.upload(),
                args={'d': f'{config.LibDir.BOOK.rel}', 'n': f"{fdict['pic_id']}.jpg"})

        return useful.fmt.link(url, cont) + edlink

    lrange.entry = [{field: bib_field(fdict, field) for field in lsection.colist}
                    for fdict in table if not fdict['flags'] & config.Flag.ITEM_HIDDEN]
    pif.ren.set_button_comment(pif)
    return pif.ren.format_template('simplix.html', listix=render.Listix(section=[lsection]))


# -- calendar


@basics.cgi_page
def cgi_calendar(pif):
    pif.ren.title = (f'Bay Area {pif.ren.img.format_art("matchboxw", also={"align": "absmiddle"})} '
                     'Collectors Association Calendar')
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append(pif.request_uri, 'Calendar')

    sections = pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id=pif.page_id))
    kv = pif.dbh.fetch_key_values(pif.page_id, order='display_order')
    for sec in sections:
        sec.events = [x for x in kv if x['section_id'] == sec.id]

    return pif.ren.format_template('calendar.html', sections=sections)


# -- glossary


@basics.cgi_page
def cgi_glossary_main(pif):
    pif.ren.set_button_comment(pif)
    kv = pif.dbh.fetch_key_values(pif.page_id, order='display_order')
    header = kv.pop(0)
    header = (
        header['entry_value'] + '\n<p>\n' + ' - '.join([
            f'<a href="#{letter.lower()}" style="font-weight: bold;">{letter}</a>' for letter in string.ascii_uppercase]))
    kv.sort(key=lambda x: x['entry_key'].lower())
    return pif.ren.format_template('simplix.html', defix=render.Defix(header=header, range=[
        render.Range(id=letter, name=f'<h2 id="{letter.lower()}">{letter}</h2>', entry=[
            render.Entry(text=x['entry_key'], data=x['entry_value']) for x in kv if x['entry_key'].startswith(letter)])
        for letter in string.ascii_uppercase]))

# 86, 98, 107-109, 122-123, 135, 143-146, 180-187
