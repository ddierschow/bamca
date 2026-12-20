#!/usr/local/bin/python

import glob
from io import open
import os
import urllib
import urllib.error
import urllib.request

import basics
import config
import mbdata
import render
import useful

'''
00001-00019 associable
00101-00119 c1
00121-00139 c2
00141-00159 c3
00161-00179 c4
00181-00199 c5
00201-00219 c6
00221-00239 c7
00241-00259 c8
00261-00279 l1
00281-00319 l2
00321-00339 l3
00341-00359 lsm
00381-00399 Labout
00401-00419 database
00421-00449 index
00461-00499 mbhistory
00901-00999 private
'''

# -- links


# main entry point for toylinks
@basics.cgi_page
def cgi_links(pif):
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/links/', 'Toy Links')
    if pif.form.get_int('id'):
        if link := pif.dbh.fetch_link_line(pif.form.get_int('id')):
            return single_link(pif, pif.dbh.make_link_line_item(link))
    pif.ren.set_page_extra(pif.ren.reset_button_js)
    if pif.page_id != 'links.toylinks':
        pif.ren.hierarchy_append(f'/links/{pif.page_id[6:]}/', pif.ren.title)
    return link_page(pif)


def single_link(pif, link):
    if link.page_id != 'links.toylinks':
        pif.ren.hierarchy_append(f'/links/{pif.page_id[6:]}/', pif.ren.title)
    pif.ren.hierarchy_append('', 'Specific Link')
    extra = ''
    if pif.is_allowed('m'):  # pragma: no cover
        extra = f'- {useful.fmt.button("edit", f"/link/{link.id}/edit/")}'
    return pif.ren.format_template('tlink.html', link=link, extra=extra)


def link_page(pif):
    pif.ren.add_tail('flags')
    pif.ren.add_tail('links')
    pif.ren.set_button_comment(pif)
    page_id = 'makes' if pif.page_id == 'links.makes' else pif.page_id
    section_id = useful.clean_id(pif.form.get_str('section'))
    sections = pif.dbh.make_sec_items(pif.dbh.fetch_sections(
        page_id=page_id, section_id=section_id)) if page_id != 'makes' else pif.dbh.make_sec_items(
        [{'page_id': 'makes', 'id': 'all'}])
    linklines = pif.dbh.make_link_line_items(pif.dbh.fetch_link_lines(page_id, order='display_order'))
    sect_links = {}
    for link in linklines:
        if link.link_type != 'x' and not link.new and not link.hidden:
            link.link_type = 'b' if pif.is_allowed('m') and link.last_status == 'exc' else link.link_type
            link.comment = True
            link.text = format_entry(pif, link)
            sec_id = 'all' if page_id == 'makes' else link.section_id
            sect_links.setdefault(sec_id, list())
            sect_links[sec_id].append(link)

    llineup = render.Listix(id=pif.page_id, container="about", section=[render.Section(
        section=x, anchor=x.id,
        range=[render.Range(id='range', entry=sect_links.get(x.id, []))]) for x in sections])

    return pif.ren.format_template('tlinks.html', llineup=llineup)


def format_entry(pif, ent):
    dict_flag = {
        '': pif.ren.img.format_art('wheel.gif', also={'class': 'dlm'}),
        'Reciprocal': useful.sym.reciprocal(),
        'PayPal': useful.sym.paypal(),
    }
    dlms = []
    if ent.country:
        dlms.append(ent.country)
    if ent.reciprocal:
        dlms.append('Reciprocal')
    if ent.paypal:
        dlms.append('PayPal')
    if not dlms and ent.description and not ent.format_large:
        dlms.append('')

    ostr = useful.fmt.link(
        '' if ent.disabled else ent.url, (f'{ent.section_id} - ' if ent.page_id == 'makes' else '') + ent.name) + ' '
    # also = {'class': 'dlm'}
    for dlm in dlms:
        if flag := pif.ren.img.show_flag(dlm):
            ostr += useful.fmt.img_src(flag[1], also={'class': 'dlm'})
        elif dlm in dict_flag:
            ostr += dict_flag[dlm]
        else:
            useful.msg.comment(f'tlinks.format_entry: dlm {dlm} not found {dict_flag}')
    return ostr


# -- addlink


def read_config(pif, showall=False):
    cats = []
    indices = []
    reject_cats = []
    cats_lu = {}
    allpages = pif.dbh.make_page_items(pif.dbh.fetch_pages("id like 'links.%'"))
    if pif.is_allowed('a'):  # and pif.ren.is_beta:  # pragma: no cover
        showpage = {x.id: True for x in allpages}
    else:
        showpage = {x.id: not x.is_hidden for x in allpages}
    sections = pif.dbh.make_sec_items(pif.dbh.fetch_sections_by_page_type("links"))
    for section in sections:
        if section.page_id not in indices:
            indices.append(section.page_id)
        if showpage.get(section.page_id):
            cats.append((section.id, section.name))
        if section.page_id == 'rejects':
            reject_cats.append((section.id, section.name))
        cats_lu[section.id] = section.page_id
    return cats, indices, cats_lu, reject_cats


def read_blacklist(pif):
    blacklist = pif.dbh.fetch_blacklist()
    reject = [x['blacklist.target'] for x in blacklist if x['blacklist.reason'] == 'site']
    banned = [x['blacklist.target'] for x in blacklist if x['blacklist.reason'] == 'ip']
    return reject, banned


def is_blacklisted(url, rejects):
    url = url.lower()
    for reject in rejects:
        if reject in url:
            return reject
    return ''


def fix_url(url):
    url = url.lower()
    if url[-1] == '/':
        url = url[:-1]
    return url


def read_all_links(pif):
    highest_disp_order = {}
    all_links = []
    for section in pif.dbh.make_sec_items(pif.dbh.fetch_sections_for_page_like('links%')):
        highest_disp_order.setdefault((section.page_id, section.id), 0)
    for link in pif.dbh.fetch_link_lines():
        link = pif.dbh.make_link_line_item(link)
        highest_disp_order.setdefault((link.page_id, link.section_id), 0)
        if link.display_order > highest_disp_order[(link.page_id, link.section_id)]:
            highest_disp_order[(link.page_id, link.section_id)] = link.display_order
        if link.url and link.link_type in 'lsx':
            all_links.append(fix_url(link.url))
    return all_links, highest_disp_order


def add_new_link(pif, cats_lu, rejects):
    reasons = []
    ostr = "<hr>"
    # columns: [id page_id section_id display_order flags link_type country url name description note]
    all_links, highest_disp_order = read_all_links(pif)
    link = {}
    try:
        link['url'] = url = pif.form.get_str('url', '')
        link['section_id'] = pif.form.get_str('cat', '')
        link['page_id'] = f"links.{cats_lu[link['section_id']]}"
        link['display_order'] = highest_disp_order[
            (link.get('page_id', 'unknown'), link.get('section_id', 'unknown'))] + 1
    except Exception:
        reasons.extend([
            "Some information was missing.",
            "The request was badly formed.",
            "The request was not made by the supplied web form."])

    link['flags'] = config.Flag.LINK_LINE_NEW
    if pif.is_allowed('a'):  # pragma: no cover
        link['flags'] = 0
    link['link_type'] = 'l'
    link['name'] = pif.form.get_str('name', '')
    link['country'] = pif.form.get_str('country', '')
    link['description'] = pif.form.get_str('desc', '')
    link['note'] = f"{pif.remote_addr}/{pif.remote_host}. {pif.form.get_str('note', '')}"

    url = fix_url(url)
    for reject in rejects:
        if reject in url:
            reasons.append("The URL is on a banned list.")
            break
    if url in all_links and not pif.form.get('dup'):
        reasons.append("The site has already been submitted.")
    if url.find('://') < 0:
        reasons.append("The URL is not properly formed.")
    if (link['description'].find('<') >= 0) or (link['name'].find('<') >= 0):
        reasons.extend("The description text or the notes text contains HTML.")
    if (link['description'].find('\n') >= 0) or (link['name'].find('\n') >= 0):
        reasons.extend([
            "The request was badly formed.",
            "The request was not made by the supplied web form."])

    if link['country'] == 'US':
        link['country'] = ''

    if reasons:
        ostr += (
            "<b>The site submitted is being rejected.  Sorry.</b><br>\n"
            f"Possible reason{useful.plural(reasons)}:\n{useful.fmt.ul_list(reasons)}"
            "If your submission has to do with sex, drugs, hotel reservations or ringtones, "
            "please go away and never come back.  Seriously.<p>\n"
            "Feel free to use your browser's BACK button to fix your entry, then resubmit; or,\n"
            "if you think this rejection was in error, you can send email.  Just don't hope for too much.\n")
        open(os.path.join(config.LOG_ROOT, 'trash.log'), 'a+').write(f"{link}\n")
    else:
        link['id'] = pif.dbh.insert_link_line(link)
        ostr += "Your suggestion has been sent to the site administrators.  Thank you.<br>"
        check_link(pif, pif.dbh.make_link_line_item(link))
    return ostr


# main routine for addlink
@basics.cgi_page
def cgi_add_page(pif):
    pif.ren.set_page_extra(pif.ren.reset_button_js)

    rejected, blacklist = read_blacklist(pif)
    for ent in blacklist:
        if pif.remote_addr == ent:
            raise useful.SimpleError(
                "You have been banned from using this service because of previous abuses.  "
                "If you have a problem with this, contact us via email, but don't hope for much.", status=401)

    cats, indices, cats_lu, reject_cats = read_config(pif)

    lnk = add_new_link(pif, cats_lu, rejected) if pif.form.get_str('url') else ''

    context = {
        'categories': cats,
        'countries': mbdata.Country.select(),
        'link': lnk,
    }
    return pif.ren.format_template('tlinkadd.html', **context)


# -- edlinks


def edit_single(pif):
    cats, indices, cats_lu, reject_cats = read_config(pif, True)
    cats.append(('single', 'single'))
    makes = [(x['vehicle_make.id'], x['vehicle_make.name']) for x in pif.dbh.fetch_vehicle_makes()]
    table_data = pif.dbh.get_table_data('link_line')
    link_id = pif.form.get_str('id')
    nlink = {x: pif.form.get_str(x) for x in table_data.columns}
    if pif.form.get_str('save'):
        _, highest_disp_order = read_all_links(pif)
        if not nlink['id']:
            nlink['flags'] = 0
            if nlink['section_id'] == 'single' or nlink['page_id'] == 'makes':
                pass
            else:
                nlink['page_id'] = 'links.' + cats_lu.get(
                    pif.form.get_str('section_id', ''), pif.form.get_str('section_id', ''))
            nlink['display_order'] = highest_disp_order.get((nlink['page_id'], nlink['section_id']), 0) + 1
            for flag in pif.form.get_list('flags'):
                nlink['flags'] += int(flag, 16)
            if nlink['flags'] & config.Flag.LINK_LINE_NOT_VERIFIABLE:
                nlink['last_status'] = 'NoVer'
            del nlink['id']
            pif.ren.message(nlink)
            pif.dbh.insert_link_line(nlink)
            pif.ren.message('<br>record added<br>')
        else:
            nlink['flags'] = 0
            if pif.form.get_str('section_id') == 'single':
                pass
            elif pif.form.get_str('page_id') == 'makes':
                pass
            else:
                nlink['page_id'] = 'links.' + cats_lu.get(
                    pif.form.get_str('section_id', ''), pif.form.get_str('section_id', ''))
            nlink['display_order'] = highest_disp_order.get((nlink['page_id'], nlink['section_id']), 0) + 1
            for flag in pif.form.get_list('flags'):
                nlink['flags'] += int(flag, 16)
            if nlink['flags'] & config.Flag.LINK_LINE_NOT_VERIFIABLE:
                nlink['last_status'] = 'NoVer'
            pif.dbh.update_link_line(nlink)
            pif.ren.message('<br>record saved<br>')
    elif pif.form.get_str('test'):
        link = pif.dbh.make_link_line_item(pif.dbh.fetch_link_line(link_id))
        check_link(pif, link)  # don't care about blacklist here, just actual check
    elif pif.form.get_str('delete'):
        pif.dbh.delete_link_line(link_id)
        return "<br>deleted<br>"
    elif pif.form.get_str('reject'):
        nlink = {x: pif.form.get_str(x, '') for x in table_data.columns}
        nlink['page_id'] = 'rejects'
        nlink['display_order'] = 1
        nlink['section_id'] = pif.form.get_str('rejects_sec')
        nlink['flags'] = 0
        pif.dbh.update_link_line(nlink)
        pif.ren.message('<br>record rejected<br>')

    if pif.form.get_str('add'):
        link = {
            'link_line.id': '',
            'link_line.page_id': pif.form.get('page_id', ''),
            'link_line.section_id': pif.form.get('sec', ''),
            'link_line.display_order': 0,
            'link_line.flags': 1,
            'link_line.associated_link': '',
            'link_line.last_status': '-',
            'link_line.link_type': 'l',
            'link_line.country': '',
            'link_line.url': '',
            'link_line.name': '',
            'link_line.description': '',
            'link_line.note': '',
        }
    else:
        link = pif.dbh.fetch_link_line(link_id)
        if not link:
            raise useful.SimpleError("That ID wasn't found.", status=404)
    asslinks = [(0, '')] + [(x['link_line.id'], x['link_line.name'])
                            for x in pif.dbh.fetch_link_lines(flags=config.Flag.LINK_LINE_ASSOCIABLE)]

    header = f'<form>{pif.create_token()}\n{pif.form.put_hidden_input(o_id=link["link_line.id"])}">\n'

    entries = []
    for col in table_data.columns:
        col_long = f'link_line.{col}'
        coltype = table_data.fields.get(col).get('type', 'unknown')
        colsize = table_data.fields.get(col).get('length', 80)
        val = useful.printablize(link.get(col_long, ''))
        # entries.append({'text': '<a href="%s">%s</a>' % (link.get(col_long, ''), link.get(col_long, ''))
        #                if col == 'url' else link[col_long]})
        if col in table_data.readonly:
            cell = f'&nbsp;{pif.form.put_hidden_input({col: val})}'
        # elif col == 'page_id':
        #     cell = '&nbsp;' + pif.form.put_hidden_input({col: val})
        elif col == 'section_id':
            cell = pif.form.put_select('section_id', makes if link['link_line.page_id'] == 'makes' else cats,
                                       selected=val, blank='Please choose one from the list')
        elif col == 'flags':
            cell = pif.form.put_checkbox("flags", table_data.bits['flags'], useful.bit_list(link[col_long], digits=4))
        elif col == 'country':
            cell = pif.form.put_select_country('country', val)
        elif col == 'link_type':
            cell = pif.form.put_select(col, table_data.selects['link_type'], selected=val)
        elif col == 'associated_link':
            cell = pif.form.put_select(col, asslinks, selected=val)
        elif coltype == 'char':
            cell = pif.form.put_text_input(col, colsize, 64, value=val)
        elif coltype == 'int':
            if link[col_long] is None:
                val = 0
            cell = pif.form.put_text_input(col, colsize, value=val)
        else:
            cell = coltype
        entries.append({'col': col, 'old': f'<a href="{val}">{val}</a>' if col == 'url' else val, 'edit': cell})

    footer = ''.join([
        pif.form.put_button_input("save"),
        pif.form.put_button_input("delete"),
        pif.form.put_button_input("test"),
        pif.form.put_button_input("reject"),
        pif.form.put_select('rejects_sec', reject_cats, blank='Please choose one from the list'),
        '</form>',
        useful.fmt.button("edit", link=useful.fmt.editor_link('link_line', id=link_id)),
    ])

    llineup = render.Listix(
        id='tl', name='Edit Link',
        section=[render.Section(id='s', range=[render.Range(entry=entries)],
                 colist=['col', 'old', 'edit'], header=header, footer=footer, noheaders=True)]
    )
    return pif.ren.format_template('simplix.html', listix=llineup.prep())


def edit_multiple(pif, good=None):
    stat = pif.form.get_str('stat')
    table_data = pif.dbh.get_table_data('link_line')
    page_id = ''
    sec_id = pif.form.get_str('sec', '')

    where = flags = order = None
    if pif.form.get_str('as'):
        flags = config.Flag.LINK_LINE_ASSOCIABLE
        order = "display_order"
    elif sec_id == 'new':
        flags = config.Flag.LINK_LINE_NEW
    elif sec_id == 'nonf':
        where = ["last_status is not Null", "last_status != 'H200'", "link_type in ('l','s')"
                 "page_id != 'rejects'", "(flags & 32)=0"]
    elif stat:
        where = ["page_id != 'rejects'" if good else "page_id='rejects'",
                 "last_status is NULL" if stat == 'None' else f"last_status='{stat}'"]
        order = 'id'
    elif pif.form.get_str('page_id') == 'makes':
        where = f"page_id='{pif.form.get_str('page_id')}'"
        order = "section_id"
        page_id = 'makes'
    elif sec_id:
        where = f"section_id='{sec_id}'"
        order = "display_order"
        section = pif.dbh.fetch_section(sec_id)
        page_id = section['page_id'] if section else sec_id
    else:
        where = f"page_id='{pif.form.get_str('page_id')}'"
        order = "display_order"

    linklines = pif.dbh.depref('link_line', pif.dbh.fetch_link_lines(where=where, flags=flags, order=order))
    pif.ren.message(len(linklines), 'lines')

    def mangle_item(col, val):
        return (f'<a href="?id={val}">{val}</a>' if col == 'id' else
                f'<a href="{val}">{val}</a>' if col == 'url' else useful.printablize(val))

    entries = [{col: mangle_item(col, link.get(col, '')) for col in table_data.columns}
               for link in linklines]
    footer = useful.fmt.button("add", "/links/edit/", args={'page_id': page_id, 'sec': sec_id, 'add': 1})

    llineup = render.Listix(
        id='tl', name='Edit Link',
        section=[render.Section(id='s', colist=table_data.columns, range=[render.Range(entry=entries)],
                                footer=footer)]
    )
    return pif.ren.format_template('simplix.html', listix=llineup.prep())


def edit_choose(pif):
    reasons = {
        'None': '(Untested)',
        'H200': '(Good)',
        'H202': '(Accepted)',
        'H302': '(Moved)',
        'H400': '(Bad Request)',
        'H401': '(Unauth)',
        'H403': '(Forbidden)',
        'H404': '(Not Found)',
        'H410': '(Gone)',
        'H418': '(Teapot)',
        'H429': '(Too Many Reqs)',
        'H436': '(Security)',
        'H451': '(Legal)',
        'H500': '(Internal Error)',
        'H502': '(Bad Gateway)',
        'H503': '(Unavailable)',
        'H520': '(Server Error)',
        'H521': '(Server Down)',
        'H522': '(Timeout)',
        'NoVer': '(Ignored)',
        'U1': '(Bad Cert)',
        'U2': '(No Server)',
        'U8': '(No DNS)',
        'U60': '(Timeout)',
        'U61': '(Conn Refused)',
        'U65': '(No Route)',
        'exc': '(Exception)',
    }
    ok_link_statuses = {
        str(x['last_status']): x['count(*)']
        for x in pif.dbh.fetch_link_statuses("page_id != 'rejects'")}
    rej_link_statuses = {
        str(x['last_status']): x['count(*)']
        for x in pif.dbh.fetch_link_statuses("page_id='rejects'")}
    # 'link_statuses': ["%s (%s)" % (x, reasons.get(x, 'Unknown')) for x in sorted(pif.dbh.fetch_link_statuses())],

    sections = sorted(pif.dbh.depref('section', pif.dbh.fetch_link_sections()), key=lambda x: x['page_id'])
    context = {
        'sections': sections,
        'blacklist': useful.fmt.editor_link('blacklist'),
        'link_statuses': sorted(ok_link_statuses.items()),
        'link_rejects': sorted(rej_link_statuses.items()),
        'reasons': reasons,
    }
    return pif.ren.format_template('tlinkcats.html', **context)


# main entry point for links editor
@basics.cgi_page
def cgi_edit_links(pif):
    if pif.form.get_str('id') or pif.form.get_str('add') or pif.form.get_str('save'):
        return edit_single(pif)
    elif pif.form.has_any(['as', 'sec', 'stat', 'page_id']):
        return edit_multiple(pif, good=pif.form.get_bool('good'))
    else:
        return edit_choose(pif)


# -- link checker


def check_links(pif, sections=None, finish=False, retest=False, visible=False):
    reject, _ = read_blacklist(pif)
    for sec in sections or [None]:
        if not finish:
            pif.dbh.clear_link_line_statuses(section=sec, where='last_status != "H200"' if retest else '')
        links = pif.dbh.make_link_line_items(
            pif.dbh.fetch_link_lines(section=sec, where='last_status is NULL' if retest else '', order='id'))
        for link in links:
            check_link(pif, link, reject, visible=visible)


def check_link(pif, link, rejects=[], visible=False):
    if link:
        lstatus = 'unset'
        if visible and (link.hidden or link.page_id == 'rejects'):
            return
        if link.link_type in 'cpnt':  # or link.not_verifiable
            lstatus = 'NoVer'
        elif link.link_type in 'bdfglsx':
            if is_blacklisted(link.url, rejects):
                pif.ren.message(link.id, 'BLACKLISTED and REMOVED')
                pif.dbh.delete_link_line(link.id)
                return
            lurl = link.url
            if lurl.startswith('/'):
                lurl = f'https://alpha.bamca.org{lurl}'
            try:
                url = urllib.request.urlopen(urllib.request.Request(
                    lurl, headers={
                        'User-Agent':
                        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.10; rv:42.0) Gecko/20100101 Firefox/42.0'}))
                pif.ren.message(link.id, 'http success:', url.code)
                lstatus = f'H{url.code}'
            except urllib.error.HTTPError as exc:
                pif.ren.message(link.id, 'http error:', exc)
                lstatus = f'H{exc.code}'
            except urllib.error.URLError as exc:
                pif.ren.message(link.id, 'url error:', exc)
                lstatus = f'U{exc.reason.errno}'
            except Exception as exc:
                pif.ren.message(link.id, 'Exception:', exc)
                lstatus = 'exc'
        if link.last_status != lstatus:
            pif.dbh.update_link_line({'id': str(link.id), 'last_status': lstatus})


# ---- large scale models ---------------------------------


@basics.cgi_page
def cgi_lsm(pif):

    def show_div(css, scr, img, label):
        imgsrc = pif.ren.img.format_icon(f't_{img}', desc=f'[{label}]', also={'title': f'[{label}]'}) if img else ''
        return render.Entry(
            text=f' <div class="tabm">{imgsrc or label}</div>', class_name=css,
            wrapper=f'<a href="{scr}">{{}}</a>')

    return pif.ren.format_template('simplix.html', divix=render.Divix(entry=[
        show_div(x.name, x.url, x.note, x.description) for x in pif.dbh.make_link_line_items(
            pif.dbh.fetch_link_lines(pif.page_id, order='display_order'))]))


# ---- about ----------------------------------------------


@basics.cgi_page
def cgi_about(pif):
    kv = {x['entry_key']: x['entry_value'] for x in pif.dbh.fetch_key_values(pif.page_id)}
    linklines = pif.dbh.make_link_line_items(pif.dbh.fetch_link_lines(section='Labout', order='display_order'))
    for ll in linklines:
        ll.img = pif.ren.img.format_icon(f'a_{ll.note}', desc=ll.name)
    flags = [pif.ren.img.format_flag(x['country'], name='', also={}) for x in pif.dbh.fetch_casting_countries()]
    return pif.ren.format_template(
        'about.html', kv=kv, ll=linklines, flags=flags,
        titlelogo=pif.ren.img.format_icon('a_matchboxb.gif', desc='Matchbox', also={'class': 'mblogo'}),
        nofooter=True)


# ---- matchbox history -----------------------------------


@basics.cgi_page
def cgi_matchbox_history_main(pif):
    pif.ren.set_button_comment(pif)
    pif.ren.add_tail('contact')
    kv = {x['entry_key']: x['entry_value'] for x in pif.dbh.fetch_key_values(pif.page_id)}
    linklines = pif.dbh.make_link_line_items(pif.dbh.fetch_link_lines(page_id=pif.page_id, order='display_order'))

    def fmt_link(link):
        return f'{useful.fmt.link(link.url, link.name)}' + (f' - {link.description}' if link.description else '')

    content = (
        kv.get('head', '') +
        ''.join([
            f"<h2>{y.name}</h2>\n{y.note}\n<p>\n" +
            f"{useful.fmt.ul_list([fmt_link(x) for x in linklines if x.section_id == y.id])}<p>\n"
            for y in pif.dbh.make_sec_items(pif.dbh.fetch_sections(page_id=pif.page_id))]))
    return pif.ren.format_template('simplix.html', content=content)


# ---- commands -------------------------------------------


def check_spam(pif, limit=5):
    limit = int(limit)
    reject, banned = read_blacklist(pif)
    found = {}
    for fn in glob.glob('../../comments/spam/comment.*'):
        for x in open(fn).readlines():
            if x.startswith('REMOTE_ADDR='):
                x = x[12:].strip()
                found.setdefault(x, 0)
                found[x] += 1
    for k, v in found.items():
        if v > limit and k not in reject and k not in banned:
            print(v, k)
            # print(pif.dbh.insert_blacklist(k, 'ip'))


def check_blacklisted_links(pif, sections=None):
    reject, banned = read_blacklist(pif)
    pif.dbh.set_verbose(True)
    for sec in sections if sections else [None]:
        for link in pif.dbh.fetch_link_lines(section=sec):
            link = pif.dbh.depref('link_line', link)
            if link['link_type'] in 'blsxg':
                ret = is_blacklisted(link['url'], reject)
                if ret:
                    print(link['id'], link['section_id'], link['url'], "BLACKLISTED", ret)


def update_links(pif):
    links = pif.dbh.fetch_link_lines()
    good_ids = [x for x in range(100, 3000)]
    bad_ids = []
    for lnk in links:
        id = lnk['link_line.id']
        if id in good_ids:
            good_ids.remove(id)
        elif id < 100 and not lnk['link_line.flags'] & 64:
            bad_ids.append(id)
    bad_ids.sort()
    for ids in zip(good_ids, bad_ids):
        print(f"update link_line set id={ids[0]} where id={ids[1]};")


def cl_check_links(pif, *filelist):
    filelist = list(filelist)  # dammit it's a filelist not a filetuple
    retest = visible = False
    if 'finish' in filelist:
        finish = True
        filelist.remove('finish')
    if 'retest' in filelist:
        retest = True
        filelist.remove('retest')
    if 'visible' in filelist:
        visible = True
        filelist.remove('visible')
    check_links(pif, filelist, finish=finish, retest=retest, visible=visible)


def check_trash(pif):
    keys = None
    num = 0
    for ln in open('../../logs/trash.log'):
        num += 1
        try:
            d = eval(ln)
        except Exception:
            # print(num, '!', ln)
            continue
        print(d['url'], d['name'])
    print(keys)


cmds = [
    ('u', update_links, "update"),
    ('c', cl_check_links, "check"),
    ('b', check_blacklisted_links, 'check blacklist'),
    ('s', check_spam, 'check spam'),
    ('t', check_trash, 'check trash'),
]


# ---- ----------------------------------------------------


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list(cmds=cmds, dbedit='')
