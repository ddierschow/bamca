#!/usr/local/bin/python

import glob
from io import open
import os
import pprint
import random
import re

import basics
import config
import images
import mbdata
import render
import useful


# ------- index ------------------------------------------------------------------


@basics.cgi_page
def cgi_index(pif):
    pif.ren.set_button_comment(pif)
    sections = pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id=pif.page_id))
    links = pif.dbh.make_link_line_items(pif.dbh.fetch_link_lines(page_id=pif.page_id, order='display_order'))
    for section in sections:
        section.links = [x for x in links if x.section_id == section.id]
    auth = pif.dbh.fetch_key_value(page_id='about', entry_key='authorization')['entry_value']
    pictures = get_pictures(pif)
    kv = {x['entry_key']: x['entry_value'] for x in pif.dbh.fetch_key_values(page_id=pif.page_id, section_id='body')}
    pif.ren.footer = f'<div style="padding: 12px;">\n{kv["footer"]}</div>'
    return pif.ren.format_template(
        "index.html", sections=sections, auth=auth, pictures=pictures[:3], pic_count=pictures[3], kv=kv)


def get_pictures(pif):
    pics = pif.dbh.fetch_random_pictures_next()
    if pics:
        return (pics['picture_1'], pics['picture_2'], pics['picture_3'], pics['number'])

    return load_more_pictures(pif)


def load_more_pictures(pif, count=20):
    pf = (
        glob.glob(f'{config.ImgDir.MAN.rel}/s_*.jpg') +
        glob.glob(f'{config.ImgDir.VAR.rel}/s_*.jpg') +
        glob.glob('./prod/*/s_*.jpg'))
    pic_count = len(pf)

    for _ in range(count):
        pif.dbh.insert_random_pictures(*[random.choice(pf) for _ in range(3)], count=pic_count)
    return [random.choice(pf) for _ in range(3)] + [pic_count]


# ------- comment ----------------------------------------------------------------


@basics.cgi_page
def cgi_submit_comment(pif):
    if pif.method == 'POST':
        return submit_comment(pif)
    # raise useful.Redirect('/comment/')

    bad_ip = pif.dbh.fetch_blacklist_counts(f'target="{os.getenv('REMOTE_ADDR')}"')
    if bad_ip and bad_ip[0]['target'] and bad_ip[0]['c']:
        return pif.ren.format_template("blank.html", content='''<br>
The IP address you're using has generated too much spam to our servers.
The comment capability has been disabled.  You can try sending email if you really want to get through,
but don't hope for too much.
''')

    pif.ren.set_page_extra(pif.ren.reset_button_js)
    header = (
        '<p>We welcome any comments you might have on the website.  Everything will be read, and if you provide '
        'an email address, we will try to respond.<p>' +
        pif.form.put_form_start(action='/comment/send/', name='comment', method='post', enctype="multipart/form-data") +
        pif.form.put_hidden_input(pif.form)
    )
    cols = ['title', 'value']
    entries = [
        ('My Subject', pif.form.put_text_input('mysubject', 80, 80)),
        ('My Comment', pif.form.put_textarea_input('mycomment', showlength=80, showheight=6)),
        ('My Name', pif.form.put_text_input('myname', 80, 80) + ' (optional)'),
        ('My E-mail Address', pif.form.put_text_input('myemail', 80, 80) + ' (optional)'),
        ('A Relevant Picture', pif.form.put_file_input('pic', maxlength=80, showlength=80) + ' (optional)'),
        ('Photographer Credit', pif.form.put_text_input('credit', 80, 80) + ' (optional)'),
        ('', pif.form.put_button_input() + pif.form.put_button_reset('comment')),
    ]

    return pif.ren.format_template(
        'simplix.html',
        listix=render.Listix(section=[
            render.Section(
                colist=cols,
                range=[render.Range(entry=[{x: y for x, y in zip(cols, z)} for z in entries], styles={'title': '2'})],
                note='', noheaders=True, header=header, footer='</form>')]), nofooter=True)


def submit_comment(pif):
    mysubject = pif.form.get_str('mysubject')
    mycomment = pif.form.get_str('mycomment')
    myname = pif.form.get_str('myname')
    myemail = pif.form.get_str('myemail')
    credit = pif.form.get_str('credit')
    fname = pif.form.get_str('pic.name')
    fimage = pif.form.get('pic')
    if isinstance(fimage, list):
        fimage = b''.join([x for x in fimage if x])
    pif.form.delete('pic')

    def comment_error(msg):
        return f"<dl><dt>ERROR</dt><dd>{msg}</dd></dl>"

    if myemail and '@' not in myemail:
        return comment_error('Badly formatted email address.  Try again.')

    pif.form.change_key('page', 'page_id')
    fn = useful.fil.fn_dt("../../comments/comment.")

    if any([x in y for x in ('http://', 'https://') for y in (mysubject, mycomment, myemail)]):
        return comment_error(
            "Whoa there.  This isn't for submitting links.  Please use the SUGGEST A LINK feature from the link list.")

    ostr = (
        "I am sending this comment for you. <dl>\n"
        f"<dt>My Subject</dt><dd>{mysubject}</dd>\n"
        f"<dt>My Comment</dt><dd>{mycomment}</dd>\n"
        f"<dt>My Name</dt><dd>{myname}</dd>\n"
        f"<dt>My Email</dt><dd>{myemail}</dd>\n")

    if fimage:
        dest_filename = useful.fil.save(config.INC_DIR, images.get_next_upload_filename(), fimage)
        images.file_log(f"{config.INC_DIR}/{dest_filename}", config.INC_DIR)

        open(f'{config.LOG_ROOT}/descr.log', 'a+').write('\t'.join([
            dest_filename, '-', '-', '-',
            mbdata.multi_spaces_re.sub(' ', mycomment) if mycomment else '-',
            mbdata.multi_spaces_re.sub(' ', credit) if credit else '-',
            mbdata.multi_spaces_re.sub(' ', myname) if myname else '-']) + '\n')
        ostr += (
            f"<dt>Relevant File</dt><dd>{fname}<br>\n"
            '<div class="warning">Thank you for submitting that file.</div><br>\n</dd>\n')
    ostr += (
        "</dl>\n"
        "Thanks for sending that.  Now please use the BACK button on your browser to return to where you were.")

    open(fn, "wt").write(f"_POST\n\n{pprint.pformat(pif.form, indent=2, width=132)}\n\n"
                         f"REMOTE_ADDR={os.getenv('REMOTE_ADDR')}\n")
    return pif.ren.format_template("blank.html", content=ostr)


# ------- club -------------------------------------------------------------------


@basics.cgi_page
def cgi_club_main(pif):
    pif.ren.title = (f'Bay Area {pif.ren.img.format_art('matchboxw', '[Matchbox]', {'class': 'mblogo'})} '
                     'Collectors Association History')
    pif.ren.set_button_comment(pif)
    return pif.ren.format_template(
        'simplix.html', listix=render.Listix(footer='<hr>', container='club', section=[render.Section(
            noheaders=True, colist=['entry_key', 'entry_value'], range=[render.Range(
                styles={'entry_value': 2},
                entry=pif.dbh.fetch_key_values(pif.page_id))])]))


# ------- contact ----------------------------------------------------------------


@basics.cgi_page
def cgi_contact_main(pif):
    pif.ren.set_button_comment(pif)
    pif.ren.add_tail('contact')
    pif.ren.hide_title = True
    return pif.ren.format_template(
        'contact.html', paragraphs=pif.dbh.fetch_key_values(pif.page_id, order='display_order'))


# ------- counts -----------------------------------------------------------------


@basics.cgi_page
def cgi_counts_main(pif):
    pif.ren.title = 'Site Counts'

    counts = pif.dbh.fetch_counts()
    v = {c['model_type']: c['count'] for c in counts[1]}
    for c in counts[0]:
        c['name'] = mbdata.ModelType[c['model_type']].value
        c['type'] = mbdata.ModelType[c['model_type']].title
        c['vars'] = v.get(c['model_type'], 0)

    things = []
    for mt in sorted(set(mbdata.ModelType.titles())):
        ents = [x for x in counts[0] if x['type'] == mt]
        tot = sum([x['count'] for x in ents])
        vc = sum([x['vars'] for x in ents])
        if tot:
            things.append(render.Section(
                name=mt,
                colist=['name', 'count'] + (['vars'] if vc else []),
                headers={'name': 'Model Type', 'count': 'Count', 'vars': 'Variations'},
                range=[render.Range(entry=ents + [{'name': 'total', 'count': tot, 'vars': vc}])],
            ))

    names = {
        '01': 'pkg', '02': 'cat', '03': 'ads',
        '11': 'ser', '14': 'col', '15': 'mvp', '17': 'pro', '19': 'cy',
        '21': 'ey', '22': 'maj', '23': 'ks', '24': 'rwr', '25': 'srigs', '31': 'moy',
        '41': 'acc', '42': 'sb', '51': 'bui', '52': 'ps', '53': 'cc',
        '60': 'ps', '61': 'gs', '62': '2p', '63': '3p', '65': '5p', '66': 'l5p', '67': 't5p', '68': '9/10',
        '71': 'rwy', '72': 'gm', '73': 'bk',
    }
    grid = {'': names}
    cols = set([' year'])
    for sec in pif.dbh.fetch_sections_lineup_counts():
        year = sec['page_id'][5:]
        sec_id = sec['id']
        sec_id = sec_id[2:] if sec_id.startswith('X') else sec_id[0]
        grid.setdefault(year, {' year': year})
        grid[year][sec_id] = useful.fmt.hidden(sec['lcount'], sec['flags'] & config.Flag.SECTION_HIDDEN)
        cols.add(sec_id)
    things.append(
        render.Section(range=[render.Range(entry=[y for x, y in sorted(grid.items())] + [names])], colist=sorted(cols)))

    page_ids = [x['id'] for x in pif.dbh.fetch_pages()]
    res = pif.dbh.depref('counter', pif.dbh.fetch_counters())
    sortorder = pif.form.get_raw('s', 'id')
    revorder = pif.form.get_int('r')
    res.sort(key=lambda x: x[sortorder])
    if revorder:
        res.reverse()
    for ent in res:
        ent['id'] = useful.fmt.hidden(ent['id'], ent['id'] not in page_ids)

    columns = ['id', 'value', 'timestamp', 'health']
    headers = dict(zip(columns, ['ID', 'Value', 'Timestamp', 'Health']))
    things.append(render.Section(
        colist=columns, range=[render.Range(entry=useful.printablize(res))], note='',
        headers={col: useful.fmt.link('', headers[col], args={'s': col, 'r': 1}) for col in columns}))

    return pif.ren.format_template('simplix.html', listix=render.Listix(section=things))


# ------- status -----------------------------------------------------------------


@basics.cgi_page
def cgi_status_main(pif):
    pif.ren.set_button_comment(pif)
    kv = pif.dbh.fetch_key_values(pif.page_id, order='display_order')

    version, downtime = read_version_file()
    ccounts = pif.dbh.fetch_casting_limits()

    paras = [
        f"<b>Current Release Version:</b> {version}<br>\n"
        f"<b>Next Down Time Expected:</b> {downtime}<br>\n"
        f"<b>Number of Castings:</b> {ccounts['count']}<br>\n"
        f"<b>Number of Variations:</b> {pif.dbh.fetch_variations_count()['count']}<br>\n"]
    paras += [f'<h2 class="section">{x['entry_key']}</h2>\n{x['entry_value']}<p>\n' for x in kv]

    return pif.ren.format_template('simplix.html', content=''.join(paras))


def read_version_file():
    fim = open("version.txt").read()
    fim_m = re.compile(r'version = "(?P<v>[^"]*)".*next_down_time = "(?P<n>[^"]*)"', re.M | re.S).search(fim)
    return (fim_m.group('v'), fim_m.group('n')) if fim_m else ('unknown', 'unknown')


# ------- faq --------------------------------------------------------------------


@basics.cgi_page
def cgi_faq_main(pif):
    pif.ren.set_button_comment(pif)
    kv = pif.dbh.fetch_key_values(pif.page_id, order='display_order')
    return pif.ren.format_template(
        'simplix.html', content=kv[0]['entry_value'] + '<p>\n\n<table>\n' +
        '<tr><td>&nbsp;</td></tr>\n'.join([
            f'''<!-- {x['display_order']} -->\n'''
            f'''<tr><td class="eh">Q:</td>\n<td class="eb">{x['entry_key']}\n</td></tr>\n'''
            f'''<tr><td class="eh">A:</td>\n<td class="eb">{x['entry_value']}\n</td></tr>\n'''
            for x in kv[1:]]) + '</table>')


# ------- database ---------------------------------------------------------------


@basics.cgi_page
def cgi_database(pif):
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.body_style = 'body'
    pif.ren.set_button_comment(pif)
    pif.ren.set_page_extra(pif.ren.increment_js)
    pif.ren.set_page_extra(pif.ren.increment_select_js)
    pif.ren.set_page_extra(pif.ren.reset_button_js)
    pif.ren.set_page_extra(pif.ren.toggle_display_js)

    pif.get_vehicle_types()
    sections = [x for x in pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id=pif.page_id))
                if not x.flags & 1 or pif.is_allowed('a')]
    line_year_min, line_year_max, line_num_max = (int(x) for x in pif.dbh.fetch_lineup_limits().values())
    man_year_min, man_year_max, man_count = (int(x) for x in pif.dbh.fetch_casting_limits().values())
    year_listtype_sl = [('', 'Normal'), ('txt', 'Text'), ('ckl', 'Checklist'), ('csv', 'CSV'), ('jsn', 'JSON')]
    if pif.is_allowed('a'):
        year_listtype_sl.extend([('lrg', 'Large'), ('myr', 'Multi-Year')])
    regions = [(x, mbdata.Region[x].dbname) for x in 'URJLBDA']
    ptypes = [
        ("man", "Main line models"),
        ("series", "Series"),
        ("ks", "Larger Scale Models"),
        ("acc", "Accessories"),
        ("yy", "Yesteryears and Matchbox Collectibles"),
        ("pack", "Packs and Gift Sets"),
        ("bld", "Buildings"),
        ("pub", "Publications"),
    ]
    man_listtype_sl = [
        ('', 'Normal'), ('ckl', 'Checklist'), ('thm', 'Thumbnails'), ('csv', 'CSV'), ('jsn', 'JSON'),
        ('vcs', 'CSV with Variations')]
    if pif.is_allowed('a'):
        man_listtype_sl += [
            ('adl', 'Admin List'), ('pxl', 'Picture List'), ('lnl', 'Links List'), ('vtl', 'Vehicle Type'),
            ('txt', 'Text List')]
    man_secs = [(x.id, x.name) for x in pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id='manno'))] + [
        ('all', 'All Ranges')]
    packs = [(x.id, x.name) for x in pif.dbh.make_sec_items(pif.dbh.fetch_sections_by_page_type('packs'))
             if not x.flags & 1 and x.id != 'packs']
    pubs = [(x.id, x.name) for x in pif.dbh.make_sec_items(pif.dbh.fetch_sections_by_page_type('pub'))
            if not x.flags & 1 and x.id != 'pub']
    series = [(x.id, x.title)
              for x in pif.dbh.make_page_items(pif.dbh.fetch_pages('format_type="matrix"', order='description'))
              if not x.flags & 1]
    cats = [(x['id'], x['name']) for x in pif.dbh.depref('category', pif.dbh.fetch_categories()) if x['flags'] & 4]
    links = pif.dbh.make_link_line_items(pif.dbh.fetch_link_lines(page_id='database', section='other', order='display_order',
                                                                  not_flags=0 if pif.is_allowed('a') else 1))
    box_styles = [(x, f'{x} type') for x in 'ABCDEFGHIJKL'] + [('all', 'All')]
    c2sec = [(x.id, x.name) for x in pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id='code2'))]

    for sec in sections:
        sec.hidden = sec.flags & 1

        if sec.id == 'ss':
            pass

        elif sec.id == 'id':
            sec.form = {
                'cn': pif.form.put_text_input("id", 12, id="idId"),
                'cr': useful.fmt.button("random", "/id/random/casting/"),
                'vn': pif.form.put_text_input("var", 12, id="idVar"),
                'vr': useful.fmt.button("random", "/id/random/var/"),
            }
            if pif.is_allowed('a'):
                sec.form['bn'] = pif.form.put_text_input("bid", 12, id="idBid")

        elif sec.id == 'year':
            sec.form = {
                'yr': pif.form.put_select_year('year', 'yearYear', line_year_max, line_year_min, line_year_max),
                'rg': pif.form.put_radio('region', regions, 'U', sep='<br>', id='yearregion'),
                'lt': pif.form.put_select_up_down(
                    'listtype', year_listtype_sl, selected='', blank=None, id='listtype_yrList'),
                'ls': pif.form.put_checkbox('lty', ptypes, checked=[x[0] for x in ptypes], sep='<br>', id='year_lty'),
            }

        elif sec.id == 'rank':
            sec.form = {
                'br': pif.form.put_hidden_input(byrank=1),
                'mx': line_num_max,
                'rs': pif.form.put_number_input('num', 'rankSNum', 3, 1, line_num_max),
                'rg': pif.form.put_radio('region', regions, 'U', sep='<br>', id='rankregion'),
                'ys': pif.form.put_select_year('syear', 'rankSYear', line_year_min, line_year_min, line_year_max),
                'ye': pif.form.put_select_year('eyear', 'rankEYear', line_year_max, line_year_min, line_year_max),
            }
            if pif.is_allowed('a'):
                sec.form['re'] = pif.form.put_number_input('enum', 'rankENum', 3, 1, line_num_max)
                sec.form['lg'] = pif.form.put_checkbox('large', [('1', 'Large')])
                sec.form['pp'] = pif.form.put_checkbox('prodpic', [('1', 'Product Pics')])

        elif sec.id == 'manno':
            sec.form = {
                'mr': pif.form.put_select_up_down('section', man_secs,
                                                  selected='', blank='Please select a range.', id='manno_section'),
                'na': pif.form.put_radio('range', [['all', 'All numbers']], checked='all'),
                'ns': pif.form.put_radio('range', [['some', 'Some numbers']]),
                'ms': pif.form.put_number_input(
                    'start', 'manStart', 4, 1, 9999, 1,
                    'onFocus="document.manno.range[1].checked=true;"', "document.manno.range[1].checked=true;"),
                'me': pif.form.put_number_input(
                    'end', 'manEnd', 4, 1, 9999, 9999,
                    'onFocus="document.manno.range[1].checked=true;"', "document.manno.range[1].checked=true;"),
                'lt': pif.form.put_select_up_down('listtype', man_listtype_sl, id='manno_listtype'),
                'yn': f"{pif.form.put_button_input_visibility('ynm', True)}" +
                      pif.form.put_ynm_table('ynm', 3 if pif.is_allowed('a') else 2, id='ynm'),
            }
            if pif.is_allowed('a'):
                sec.form.update({
                    'nd': pif.form.put_checkbox('nodesc', [('1', '<i>No Notes</i>')], ' ', id='manno_nodesc'),
                    'rv': pif.form.put_checkbox('revised', [('1', '<i>Revised Only</i>')], id='manno_revised'),
                    'ys': pif.form.put_select_year('syear', 'manSYear', man_year_min, man_year_min, man_year_max),
                    'ye': pif.form.put_select_year('eyear', 'manEYear', man_year_max, man_year_min, man_year_max),
                    'lg': pif.form.put_checkbox('large', [('1', '<i>Large</i>')], '', id='manno_large'),
                })

        elif sec.id == 'mack':
            sec.form = {
                'sb': pif.form.put_radio('sect', [('all', 'Both sections')], 'all', id='macksect'),
                'sr': pif.form.put_radio('sect', [('rw', 'Regular Wheels')], id='macksect'),
                'ss': pif.form.put_radio('sect', [('sf', 'SuperFast')], id='macksect'),
                'ra': pif.form.put_radio('range', [('all', 'All numbers')], 'all', id='mackrange'),
                'rs': pif.form.put_radio('range', [('some', 'Only numbers')], id='mackrange'),
                'ns': pif.form.put_number_input('start', 'mackStart', 3, 1, line_num_max, 1),
                'ne': pif.form.put_number_input('start', 'mackEnd', 3, 1, line_num_max, line_num_max),
                'pw': pif.form.put_radio('text', [('pic', 'with pictures')], 'pic', id='mackpic'),
                'tl': pif.form.put_radio('text', [('txt', 'as text list')], id='macktxt'),
            }

        elif sec.id == 'makes':
            sec.form = {
                'mu': pif.form.put_radio('make', [('unk', 'unknown'), ('unl', 'unlicensed')], 'unk', '<br>', id='makemake'),
                'mt': pif.form.put_radio('make', [('text', 'Specific make:')], id='makemake'),
                'tm': pif.form.put_text_input('text', 40, also={'onFocus': "document.makes.make[2].checked=true;"}),
            }

        elif sec.id == 'search':
            sec.form = {
                'st': pif.form.put_text_input('query', 128, 40),
                'ys': pif.form.put_select_year('syear', 'manSyear', man_year_min, man_year_min, man_year_max),
                'ye': pif.form.put_select_year('eyear', 'manEyear', man_year_max, man_year_min, man_year_max),
            }

        elif sec.id == 'vsearch':
            sec.form = {
                'na': pif.form.put_text_input('casting', 64, 40),
                'c1': pif.form.put_checkbox('codes', [('1', 'Code 1 Models')], '1'),
                'bo': pif.form.put_text_input('body', 64, 40),
                'c2': pif.form.put_checkbox('codes', [('2', 'Code 2 Models')], '2'),
                'os': pif.form.put_button_input_visibility('vsc', True),
                'ba': pif.form.put_text_input('base', 64, 40, sep=''),
                'in': pif.form.put_text_input('interior', 64, 40, sep=''),
                'wh': pif.form.put_text_input('wheels', 64, 40, sep=''),
                'wi': pif.form.put_text_input('windows', 64, 40, sep=''),
                'bt': pif.form.put_text_input('text', 64, 40, sep=''),
                'wt': pif.form.put_text_input('with', 64, 40, sep=''),
            }
            if pif.is_allowed('a'):
                sec.form.update({
                    'ar': pif.form.put_text_input('area', 64, 40, sep=''),
                    'ca': pif.form.put_text_input('cat', 64, 40, sep=''),
                    'dt': pif.form.put_text_input('date', 64, 40, sep=''),
                    'no': pif.form.put_text_input('note', 64, 40, sep=''),
                })

        elif sec.id == 'packs':
            sec.form = {
                'pt': pif.form.put_select_up_down('sec', packs, blank='Please select a pack type.', id='packspacks'),
                'ti': pif.form.put_text_input('title', 64, 40),
            }

        elif sec.id == 'pubs':
            sec.form = {
                'ps': pif.form.put_select_up_down('sec', pubs, blank='Please select a publication type.', id='pubspubs'),
                'ti': pif.form.put_text_input('title', 64, 40),
            }

        elif sec.id == 'sets':
            sec.form = {'ss': pif.form.put_select_up_down(
                'page', series, blank='Please select a series type.', id='setsseries')}
            if pif.is_allowed('a'):
                sec.form['lg'] = pif.form.put_checkbox('large', [('1', 'Large')])

        elif sec.id == 'cats':
            sec.form = {'cs': pif.form.put_select_up_down(
                'cat', cats, blank='Please select a category type.', id='catscats')}

        elif sec.id == 'boxes':
            sec.form = {
                'sa': pif.form.put_radio('series', [('', 'All')], '', id='boxesseries'),
                'ns': pif.form.put_number_input('start', 'boxStart', 3, 1, 75, 1),
                'sr': pif.form.put_radio('series', [('RW', 'Regular Wheels')], id='boxesseries'),
                'ne': pif.form.put_number_input('end', 'boxEnd', 3, 1, 75, 75),
                'ss': pif.form.put_radio('series', [('SF', 'Superfast')], id='boxesseries'),
                'bs': pif.form.put_select_up_down(
                    'style', box_styles, id='boxStyle', blank='Please select a box style.', udjs='boxExample();',
                    also={'onkeyup': 'boxExample();', 'onchange': 'boxExample();', 'onmouseup': 'boxExample();'}),
                'co': pif.form.put_checkbox('c1', [('1', 'Compact')], 'boxes_c1'),
            }

        elif sec.id == 'code2':
            sec.form = {
                'cs': pif.form.put_select_up_down(
                    'section', c2sec, selected='', blank='Please select a range.', id='code2_c2sec'),
            }

        elif sec.id == 'plants':
            sec.form = {
                'lm': pif.form.put_select_up_down('plant', blank='Please select a location.', id='plantsplants',
                                                  options=mbdata.Plant.select()),
            }

        elif sec.id == 'other':
            sec.form = links

    form = {
        'sections': sections,
        'line_year_min': line_year_min,
        'line_year_max': line_year_max,
        'line_num_max': line_num_max,
        'man_year_min': man_year_min,
        'man_year_max': man_year_max,
    }
    return pif.ren.format_template('database.html', form=form)


# ------- control panel ----------------------------------------------------------


@basics.cgi_page
def cgi_panel(pif):
    pif.restrict('am', '/login/?dest=/panel/')
    pif.ren.styles.append('stuff')
    pif.ren.body_style = 'body_stuff'
    version, _ = read_version_file()
    pif.ren.title = f'BAMCA STUFF {version}'
    pif.ren.hide_title = False

    links = pif.dbh.make_link_line_items(pif.dbh.fetch_link_lines(page_id='links.stuff', order='display_order'))
    sections = pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id="links.stuff"))
    sec_lu = {x.id: x for x in sections}
    for sec in sections:
        sec.links = [x for x in links if x.section_id == sec.id]

    if pif.ren.is_beta:
        sec_lu['l1'].links[1].name = 'release'
        sec_lu['l1'].links[1].url = 'https://www.bamca.org/panel/'
    elif pif.ren.is_alpha:
        sec_lu['l1'].links[0].name = 'release'
        sec_lu['l1'].links[0].url = 'https://www.bamca.org/panel/'
    newerrors = pif.dbh.fetch_health()
    imagename = open('/home/bamca/logs/descr.log', "rt").readlines()[-1]

    return pif.ren.format_template(
        'panel.html',
        sections=sections,
        sec_lu=sec_lu,
        meatcols=len([1 for x in sec_lu if x.startswith('c')]),
        newerrors=newerrors,
        errcounter=sum([x['health'] for x in newerrors]),
        newusers=pif.dbh.fetch_users("flags & 2"),
        newlinks=pif.dbh.fetch_link_lines(where="flags & 128"),
        tumblr=pif.dbh.fetch_tumblr_posts(),
        commentfiles=glob.glob("../../comments/comment.*"),
        imagefiles=glob.glob("../../inc/*"),
        imagename=imagename[:imagename.find('\t')],
        randompics=pif.dbh.fetch_random_pictures_info(),
        nofooter=True)


# ------- commands ---------------------------------------------------------------


def picture_info(pif, count=0):
    res = pif.dbh.fetch_random_pictures_info()
    if res['count'] < 30:
        load_more_pictures(pif, int(count))
        res = pif.dbh.fetch_random_pictures_info()
    print(f"Next ID: {res['next_id']}  Number waiting: {res['count']}")


def combine_counters(pif, c_to, *c_froms):

    def combine(counter, counter_from):
        if counter['id'] != counter_from['id']:
            counter['value'] += counter_from['value']
            counter['timestamp'] = counter['timestamp'] if (
                counter['timestamp'] > counter_from['timestamp']) else counter_from['timestamp']
            counter['health'] = counter['health'] + counter_from['health']
            pif.dbh.set_counter(counter['id'], counter['value'], timestamp=counter['timestamp'])
            pif.dbh.delete_counter(counter_from['id'])

    counter = pif.dbh.fetch_counter(c_to)
    print(c_to, counter)
    for c_from in c_froms:
        if '%' in c_from:
            for counter_from in pif.dbh.depref('counter', pif.dbh.fetch_counters(f"id like '{c_from}'")):
                print(c_from, counter_from)
                combine(counter, counter_from)
        else:
            counter_from = pif.dbh.fetch_counter(c_from)
            print(c_from, counter_from)
            if counter_from and counter:
                combine(counter, counter_from)
    print()


def delete_counter(pif, *counters):
    for counter in counters:
        print(counter)
        pif.dbh.delete_counter(counter)


def rename_counter(pif, old_c, new_c):
    pif.dbh.write('counter', values={'id': new_c}, where=f"id='{old_c}'", modonly=True, tag='RenameCounter')


def fix_counters(pif):
    for year in pif.dbh.fetch_page_years():
        combine_counters(pif, year['page_info.id'], year['page_info.id'] + '%n')


cmds = [
    ('p', picture_info, "picture info"),
    ('cc', combine_counters, "combine counters <to> <from> [<from> ...]"),
    ('dc', delete_counter, "delete counter <counter> [<counter> ...]"),
    ('rc', rename_counter, "rename counter <old> <new>"),
    ('fc', fix_counters, "fix counters"),
]


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list('editor', cmds=cmds)
