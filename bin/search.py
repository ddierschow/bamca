#!/usr/local/bin/python

import glob

import basics
import config
import cvfind
import imglib
import lineup
import matrix
import mbdata
import mbmods
import multip
import prints
import render
import single
import useful
import varias


def search_name(pif):
    return pif.dbh.fetch_casting_list(
        where=[f"base_id.rawname like '%{x}%'" for x in pif.form.search('query')], verbose=True)


# specific id request goes through here
# would like to accept K43a like things
def search_id(pif):
    cid = get_casting_id(pif.form.get_str('id'))
    mod = pif.dbh.fetch_casting(cid)
    var_id = pif.form.get_str('var')
    if mod:
        mod = pif.dbh.make_man_item(mod)
        if var_id:
            raise useful.Redirect(f'/id/{mod.id}/{var_id}/')
        else:
            raise useful.Redirect(f'/id/{mod.id}/')

    mod = pif.dbh.fetch_castings_by_alias(cid)
    if len(mod) == 1:
        mod = mod[0]
        if mod.get('alias.id'):
            if var_id:
                raise useful.Redirect(f"/id/{mod['casting.id']}/{var_id}/")
            else:
                raise useful.Redirect(f"/id/{mod['casting.id']}/")

    if not mod:
        mod1 = pif.dbh.fetch_casting_list(where=f"casting.id like '%{pif.form.get_str('id')}%'")
        mod2 = pif.dbh.fetch_aliases(where=f"alias.id like '%{pif.form.get_str('id')}%'")
        mod = [x for x in mod1 + mod2 if x.get('section.page_id', 'manno') in ['manls', 'manno']]
    return mod


def get_casting_id(id):
    if not id:
        return ''
    ok = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/'
    id = ''.join([x for x in list(id) if x in ok])
    if not id:  # pragma: no cover
        return {}
    if id.upper().startswith('MW'):
        id = 'MB' + id[2:]
    if id.upper().startswith('MI') and id[2:].isdigit():
        if int(id[2:]) < 700:
            id = 'MB' + id[2:]
    if id.upper().startswith('LR'):
        id = 'RW' + id[2:]
    if id.upper().startswith('LS'):
        id = 'SF' + id[2:]
    return id


def create_var_lineup(pif, mods, var_id):
    sect = pif.dbh.fetch_sections(page_id=pif.page_id)[0]
    lran = render.Range()
    for mod in mods:
        manitem = pif.dbh.make_man_item(mod)
        for var in pif.dbh.fetch_variation_query_by_id(manitem.id, var_id):
            var['img'] = pif.ren.img.format_required(
                var['v.mod_id'], prefix=mbdata.ImgSiz.SMALL.value, nobase=True,
                vars=var.get('v.picture_id') or var['v.var'])
            var['link'] = f"/id/{var['v.mod_id']}/{var['v.var']}/"
            var['name'] = var['base_id.rawname'].replace(';', ' ')
            lran.entry.append(render.Entry(data=var))
    lsec = render.Section(section=sect, range=[lran], columns=4)
    return render.Matrix(columns=4, section=[lsec], container='search')


def create_lineup(pif, mods):
    sect = pif.dbh.fetch_sections(page_id=pif.page_id)[0]
    return render.Matrix(columns=4, container='search', section=[
        render.Section(section=sect, columns=4, range=[render.Range(entry=[
            render.Entry(data=mbmods.make_model_table_pic_link_man_item(pif, mod))
            for mod in pif.dbh.make_man_items(mods)])])])


@basics.cgi_page
def cgi_run_search(pif):
    # form['var'] is now a possibility
    if pif.form.has('bid'):
        return bamca_id_search(pif, pif.form.get_id('bid'))

    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append(pif.request_uri, 'Model Search')
    mods = None
    if pif.form.has('date'):
        return date_search(pif, pif.form.get_str('dt'), pif.form.get_str('yr'))
    if pif.form.has('query'):
        targ = pif.form.get_str('query')
        firstyear = pif.form.get_int('syear', 1)
        lastyear = pif.form.get_int('eyear', 9999)
        pif.ren.title = 'Models matching name: ' + targ
        mods = [x for x in search_name(pif) if x['section.page_id'] in ('manls', 'manno') and
                int(x['base_id.first_year']) >= firstyear and int(x['base_id.first_year']) <= lastyear]
    elif pif.form.has('id'):
        targ = pif.form.get_str('id')
        mods = search_id(pif)
        if mods is None:
            raise useful.SimpleError("Your query parameters do not make sense.  Please try something different.", status=406)
        pif.ren.title = 'Models matching ID: ' + targ
    else:
        raise useful.SimpleError("Your query parameters do not make sense.  Please try something different.", status=406)
    if not mods:
        raise useful.SimpleError("Your query did not produce any models.  Sorry 'bout that.", status=404)

    mods.sort(key=lambda x: x.get('base_id.rawname', ''))
    var_id = pif.form.get_str('var')
    pif.ren.set_button_comment(pif, keys={'query': 'query'})
    if var_id:
        llineup = create_var_lineup(pif, mods, var_id)
        return pif.ren.format_template('vsearch.html', matrix=llineup.prep())
    llineup = create_lineup(pif, mods)
    return pif.ren.format_template('man_item.html', matrix=llineup.prep())


def get_mack_numbers(pif, mod_id):
    def fmt_mack_id(m):
        return (f'{m[0]}-' if m[0] else '') + (f'{m[1]:03}-{m[2]:2}' if m[2] else f'{m[1]:03}')

    ret = []
    mack = mbdata.get_mack_number(mod_id)
    if mack[0] is not None and mod_id.startswith('RW') or mod_id in (
            'MI740', 'MI816', 'MI861') or (mack and mack[0] and mack[2]):
        ret.append(fmt_mack_id(mack))
    return ret


descs = ['body', 'base', 'interior', 'windows', 'wheels']


def date_search(pif, dt=None, yr=None):
    llineup = render.Matrix(columns=4, container='search')
    if dt:  # specific month page
        mbusa = {(x['mbusa.mod_id'], x['mbusa.var_id']): x for x in pif.dbh.fetch_mbusa_entries(date=dt)}
        lsec = render.Section()
        lran = render.Range()
        pif.ren.title = dt
        vars = pif.dbh.depref('variation', pif.dbh.fetch_variations_by_date(dt, imported_from=dt if '-' in dt else None))
        prefixes = imglib.get_tilley_file(pif)
        last = None
        ver_count = ver_poss = 0
        for var in vars:
            mod_id = var['mod_id']
            var_id = var['var']
            mbusa_ent = mbusa.get((mod_id, var_id), {})
            ldir = f'man/{mod_id.lower()}'
            vss = pif.dbh.fetch_variation_selects(mod_id=mod_id, var_id=var_id)
            vs = ', '.join(['-'.join([y[x] for x in ['ref_id', 'sec_id', 'ran_id']]) for y in vss])
            categories = [x['category'] for x in vss if x['category']]
            verified = ['1'] if var['flags'] & config.Flag.MODEL_VARIATION_VERIFIED else []
            id_mismatch = ['1'] if var['flags'] & config.Flag.MODEL_ID_INCORRECT else []
            if not var_id.startswith('f') and var['manufacture'] not in mbdata.Plant.other():
                ver_poss += 1
                ver_count += 1 if verified else 0
            aliases = [x['alias.id'] for x in pif.dbh.fetch_aliases(
                mod_id, 'mack') if x['alias.flags'] & config.Flag.ALIAS_PRIMARY]
            mack_id = aliases[0] if aliases else mod_id
            macks = get_mack_numbers(pif, mack_id)
            var['sort'] = macks[0] if macks else mod_id
            mvid = f"{mod_id}-{var_id}"

            done = all([var[x.field] != '' for x in mbdata.AttrInfo if not x.optional])  # ignore text_with for now
            done = useful.sym.star('green' if done else 'red')
            cats = f"({var['category']}/{' '.join(categories)})"

            def desct(x):
                if x == 'base':
                    return f"{var['text_base']} {var['text_text']}"
                return var[f'text_{x}']

            desc = [f"{x}: {desct(x)}" for x in descs]
            if var['text_with']:
                desc.append(f"with: {var['text_with']}")
            var['shown'] = ''
            vt = '2' if var['category'] in mbdata.code2_cats else '1' if categories else '0'
            var['class_name'] = f'ln{vt} {"yay" if verified else "meh" if not mbusa_ent else "noo"}'
            if last != mod_id:
                var['shown'] += (
                    useful.fmt.link(f'/id/{mod_id}/', f'<b>{mack_id} ({mod_id}) ') +
                    useful.fmt.link(f'/id/{mod_id}/vars/?edt=1', var['base_id.rawname'].replace(';', ' ')) + '</b>' + (
                        '' if ''.join(pif.ren.img.find_file(
                            mod_id.lower(), prefix='s_', pdir=config.ImgDir.MAN.rel)) else useful.sym.star('red')) +
                    useful.fmt.link(f'/id/{mod_id}/pics/?t=1', ' - DT<br>')
                )
                last = mod_id
            prefix = f"&has={prefixes[mod_id.lower()][0]}" if mod_id.lower() in prefixes else ""
            var['shown'] += (
                useful.fmt.link(
                    f'/traverse/?g=1&d=lib/{ldir}&man={mod_id}&var={var_id}&suff={prefix}&lty=mss&r=1',
                    # &mr=1&credit=DT&til=1',
                    pif.ren.img.format_required(
                        mod_id, vars=[var['picture_id'] or 'unmatchable', var_id],
                        also={'class': 'righty'}, nobase=True, largest=mbdata.ImgSiz.SMALL.value)) +
                pif.form.put_hidden_input({f'v.{mvid}': '1'}) +
                pif.form.put_checkbox(f'c.{mvid}', [('1', '',)], checked=verified, sep='\n') +
                pif.form.put_checkbox(f'i.{mvid}', [('1', '',)], checked=id_mismatch, sep='\n') +
                useful.fmt.link(f'/id/{mod_id}/{var_id}/?edt=1', f"({var_id}) {var['text_description']}") +
                f"{done}<i>{var['note']}</i> -{vs}-&nbsp;" +
                pif.form.put_text_input(
                    f's.{mvid}', 12, showlength=10, value=(
                        mbusa_ent['mbusa.file'] if mbusa_ent else '') or var['imported_from']) + '\n' + (
                    'file mismatch\n' if (
                        mbusa_ent and mbusa_ent['mbusa.file'] and var['imported_from'] != 'mbusa' and
                        mbusa_ent['mbusa.file'] != var['imported_from']) else '') +
                cats + ' ' + (useful.sym.check('green') if (mod_id, var_id) in mbusa else '') +
                useful.fmt.ul_list(desc) + ((
                    useful.fmt.link(useful.fmt.editor_link('mbusa', id=mbusa_ent['mbusa.id']),
                                    useful.sym.caret_right(color='green')) +
                    ' ' + mbusa_ent['mbusa.variation'] + ' ' + mbusa_ent['mbusa.description']) if mbusa_ent else '') + '\n'
            )
        vars.sort(key=lambda x: x['sort'])
        lran.entry = [render.Entry(text=x['shown'], class_name=x['class_name']) for x in vars]
        lsec.columns = 1
        mbusa_files = sorted(glob.glob(f'lib/docs/mbusa/{dt}-*.png'))
        llineup.header += (
            f'Verified: {ver_count} of {ver_poss} -\n{len(mbusa)} in magazine -\n' +
            useful.fmt.link(f'/mass/var/?mbusa=MBUSA&date={dt}', 'MBUSA') + '\n' +
            '\n'.join([useful.fmt.link(f'/{x}', x[x.rfind('/') + 1:x.rfind('.')]) for x in mbusa_files]) +
            '\n<form action="/mass/dates/" method="post">')
        llineup.footer += pif.form.put_button_input() + '</form>'
        lsec.range = [lran]
        llineup.section = [lsec]
    else:  # list of months page
        pif.ren.title = 'Search Dates'
        date_d = {}
        first_year = last_year = 1984
        for dt in pif.dbh.fetch_variation_dates(yr=yr):
            y = first_year - 1 if dt['date'] < str(first_year) else int(dt['date'][:4])
            date_d.setdefault(y, [])
            date_d[y].append((dt['date'], dt['count(*)']))
            last_year = max(y, last_year)

        for dt in pif.dbh.fetch_mbusa_dates(yr=yr):
            y = first_year - 1 if dt['date'] < str(first_year) else int(dt['date'][:4])
            date_d.setdefault(y, [])
            for x in date_d[y]:
                if x[0] == dt['date']:
                    break
            else:
                date_d[y].append((dt['date'], 0))
            last_year = max(y, last_year)

        def fmt_datelink(year, month):
            ym = f'{year}-{month:02}' if month else f'{year}'
            for d, c in date_d[year]:
                if d == ym:
                    return useful.fmt.link(f'/search/text/?date=1&dt={d}', f'{d} ({c})' if c else f'{d}')
            return '' if month else ym

        lsec = render.Section(range=[render.Range(
            entry=[render.Entry(
                class_name='ln0',
                text=useful.fmt.link(f'/search/text/?date=1&dt={d}',
                                     f'{d or "unset"} ({c})')) for d, c in date_d[first_year - 1]])
        ])
        classbool = True

        for year in range(first_year, last_year + 1):
            lran = render.Range(
                class_name='ln' + str(int(classbool)),
                entry=[render.Entry(text=fmt_datelink(year, x)) for x in range(13)])
            lran.entry.insert(7, render.Entry())
            lsec.range.append(lran)
            classbool = not classbool

        lsec.columns = 7
        llineup.section.append(lsec)
    llineup.footer += (
        f'<hr><form action="/search/text/">Year = /{pif.form.put_hidden_input(date=1)}'
        f'{pif.form.put_text_input('yr', 4)} {pif.form.put_button_input("go")}</form>'
        f'<form action="/search/text/">Mod ID: {pif.form.put_text_input('id', 12)} '
        f'Var ID: {pif.form.put_text_input('var', 12)} {pif.form.put_button_input("go")}</form>')
    return pif.ren.format_template('simplix.html', matrix=llineup.prep())


@basics.cgi_page
def cgi_run_super_search_ask(pif):
    pif.ren.title = 'Super Search'
    pif.ren.set_page_extra(pif.ren.reset_button_js + pif.ren.increment_js + pif.ren.increment_select_js)
    pif.ren.set_button_comment(pif)
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')

    pif.get_vehicle_types()
    kv = pif.dbh.fetch_key_values(pif.page_id, order='display_order')
    sects = pif.dbh.fetch_sections(page_id='manno')
    vmakes = [pif.form.put_radio('make', [x], '') for x in [
        ('', 'any'), ('unk', 'unknown'), ('unl', 'unlicensed'), ('makename', 'Specific make:')]] + [
        pif.form.put_text_input('makename', 32, 20, also={'onFocus': 'document.ss.make[3].checked=true;'})]
    vdescs = [(x.title, pif.form.put_text_input(x.name.lower(), x.length, 40)) for x in mbdata.AttrInfo]
    form = {
        'casting': [
            ('Manufacturing ID',
                f"{pif.form.put_text_input('cid', 12, id='idSS')}"
                f"{pif.form.put_radio('cidx', [['0', 'partial', 1], ['1', 'exact']], checked='0')}"),
            ("Casting name", pif.form.put_text_input('cname', 128, 40)),
            ("Section", pif.form.put_select(
                'section', [('', 'all sections')] + [(x['id'], x['name']) for x in sects], id='csec') +
                pif.form.put_button_up_down_select('csec')),
            ("Numbers",
                f"<table><tr><td>{pif.form.put_radio('range', [('', 'All numbers')], checked='1')}</td>"
                f"<td>{pif.form.put_radio('range', [('', 'Some numbers')])}</td></tr>"
                "<tr><td></td><td class='righty'>starting at:</td><td class='updown'>"
                f"{pif.form.put_text_input('idst', 4, 4, 1, 'cidst', {'onFocus': 'document.ss.range[1].checked=true;'})}"
                f"{pif.form.put_button_up_down_limit('cidst', 1, 9999, 'document.ss.range[1].checked=true')}</td></tr>"
                "<tr><td></td><td class='righty'>ending at:</td><td class='updown'>"
                f"{pif.form.put_text_input('idend', 4, 4, 9999, 'ciden', {'onFocus': 'document.ss.range[1].checked=true;'})}"
                f"{pif.form.put_button_up_down_limit('ciden', 1, 9999, 'document.ss.range[1].checked=true')}"
                f"</td></tr></table>"),
            ("Model Type:", pif.form.put_select('mtype', [('', 'all types')] + mbdata.ModelType.select(), id='cmt') +
                pif.form.put_button_up_down_select('cmt')),
        ],
        'vmake': vmakes,
        'vtype': pif.form.put_ynm_table('ynmtable', id='ynm1'),
        'variation': [
            ('Variation ID',
                f"{pif.form.put_text_input('vid', 12, id='idSS')}"
                f"{pif.form.put_radio('vidx', [['0', 'partial', 1], ['1', 'exact']], checked='0')}"),
            *vdescs,
            ('Manufacture Location', pif.form.put_select('plant', [
                ('', 'any location')] + mbdata.Plant.select() + [
                ('unset', 'location unknown or not set')], '', id='vml') + pif.form.put_button_up_down_select('vml')),
            ('Codes', pif.form.put_checkbox('codes', [('1', 'Code 1 Models'), ('2', 'Code 2 Models')], '12', ' - ')),
        ] + ([
            ('<i>Area</i>', pif.form.put_text_input("area", 128, 40)),
            ('<i>Category</i>', pif.form.put_text_input("category", 128, 40)),
            ('<i>Date</i>', pif.form.put_text_input("date", 128, 40)),
            ('<i>Note</i>', pif.form.put_text_input("note", 128, 40)),
        ] if pif.is_allowed('a') else []),
        'listsel': [
            ('Sort results by',
             pif.form.put_radio('stype', [('i', 'IDs'), ('n', 'Casting name'), ('s', 'Casting section')], 'i', '<br>')),
            ('Show results as',
             pif.form.put_radio('ltype', [('c', 'Castings'), ('v', 'Variations')], 'c', '<br>')),
            ('Show results as size',
             pif.form.put_radio('ptype', [('s', 'Small'), ('m', 'Medium'), ('l', 'Large')], 's', '<br>')),
        ],
        'note': (kv[0]['entry_key'], kv[0]['entry_value']),
        'buttons': (
            f"{pif.form.put_button_input('SEE THE MODELS', 'submit')} "
            f"{pif.form.put_button_reset('ss')} "
            f"{pif.form.put_checkbox('ss', [('verbose', '<i>Verbose</i>')]) if pif.ren.is_admin else ''}"
        )
    }
    return pif.ren.format_template('search.html', form=form)


@basics.cgi_page
def cgi_run_super_search(pif):
    pif.ren.title = 'Super Search'
    pif.ren.hierarchy_append('/', 'Home')
    pif.ren.hierarchy_append('/database/', 'Database')
    pif.ren.hierarchy_append('/search/', 'Search')
    pif.get_vehicle_types()
    # useful.msg.write(pif.form)

    searcher = cvfind.Searcher(pif.form, withaliases=True)
    sections = searcher.run_query(pif)

    llineup = render.Matrix(columns=searcher.columns, tail=['', '', ''], container='search')
    pif.ren.set_button_comment(pif, keys={'sel': 'selection', 'ran': 'range', 'start': 'start', 'end': 'end'})
    lsec = render.Section(columns=searcher.columns)
    for sect in sections:
        mods = sect['models'] if not any(searcher.varsq.values()) else [x for x in sect['models'] if x.variations]
        if mods:
            mbmods.make_man_items_with_vars(pif, mods, mbdata.ImgSiz(searcher.pic_type).value)
            entries = [render.Entry(data=x) for y in mods for x in y.variations] if searcher.list_type == 'v' else [
                render.Entry(data=x) for x in mods]
            lsec.range.append(render.Range(name=sect['name'], anchor=sect['id'], entry=entries))
    llineup.section = [lsec]
    if searcher.more or searcher.start:
        qf = searcher.make_search_criteria(pif)
        if searcher.start > 0:
            llineup.tail[1] += useful.fmt.button(
                "previous", f'/search/?{qf}&start={max(searcher.start - mbdata.modsperpage, 0)}') + ' '
        if searcher.more:
            llineup.tail[1] += useful.fmt.button(
                "next", f'/search/?{qf}&start={searcher.start + mbdata.modsperpage}')
    llineup.tail[2] = (
        f'{searcher.cascount} casting{useful.plural(searcher.cascount)} found.' if searcher.list_type == 'c' else
        f'{searcher.varcount} variation{useful.plural(searcher.varcount)} in '
        f'{searcher.cascount} casting{useful.plural(searcher.cascount)} found.')

    return pif.ren.format_template('ssearch.html', list_type=searcher.list_type, matrix=llineup.prep())


@basics.cgi_page
def cgi_id_main(pif):
    return bamca_id_search(pif, pif.form.get_str('id'), pif.form.get_str('var'))


def bamca_id_search(pif, bid, var=None):
    if not var:
        bid = bid.replace('/', '-')
        bid, var = bid.split('-', 1) if '-' in bid else (bid, '')
    base_id = pif.dbh.fetch_base_id(bid)
    if base_id:  # eventually these will all become just this easy
        match base_id['model_type']:
            case 'AC' | 'BR' | 'CH' | 'ET' | 'KS' | 'RW' | 'SB' | 'SF' | 'YY':
                if var:
                    pif.set_page_info('vars')
                    return varias.main(pif, man_id=bid, var_id=var)
                pif.set_page_info('single')
                return single.main(pif, model_id=bid)
            case 'AD' | 'BK' | 'DC' | 'GM' | 'PC' | 'PD' | 'PK' | 'PZ' | 'RY':
                pif.set_page_info('pub')
                return prints.publication(pif, pub_id=bid)
            case 'CC':
                pif.set_page_info('carry')
                return multip.carry_main(pif, pid=bid)
            case 'GW':
                pif.set_page_info('giftware')
                return multip.giftware_main(pif, pid=bid)
            case 'LI':
                lm = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model({'base_id': bid}))
                lm = lm[0]
                region = lm['region'] if lm['region'] != 'W' or not lm['region'].startswith('X') else 'U'
                # num = f"{lm['region'].replace('.', '')}.{lm['number']}"
                return lineup.year_main(pif, lm["year"], region={region})
            case 'MP':
                pif.set_page_info('packs')
                return multip.packs_main(pif, pid=bid)
            case 'PS':
                pif.set_page_info('playset')
                return multip.play_main(pif, pid=bid)
            case 'SE':
                mm = pif.dbh.depref('matrix_model', pif.dbh.fetch_matrix_model_by_base_id(bid))
                return matrix.series_main(pif, mm["page_id"])

    # oh.  hrm.  maybe base_id hasn't been populated yet.
    mm = pif.dbh.depref('matrix_model', pif.dbh.fetch_matrix_model_by_base_id(bid))
    if mm:
        return matrix.series_main(pif, mm["page_id"])

    lm = pif.dbh.depref('lineup_model', pif.dbh.fetch_lineup_model({'base_id': bid}))
    if lm:
        lm = lm[0]
        region = lm['region'] if (lm['region'] != 'W' or not lm['region'].startswith('X')) else 'U'
        # num = f"{lm['region'].replace('.', '')}.{lm['number']}"
        return lineup.year_main(pif, lm["year"], region={region})

    raise useful.SimpleError("Your query did not produce any models.  Sorry 'bout that.", status=404)
