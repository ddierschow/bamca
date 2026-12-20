#!/usr/local/bin/python

import glob
from io import open
import os

import basics
import config
import lineup
import mbdata


# Start here


def report(area, im_count, pr_count=0):
    print(f"{area:<23} {im_count:6} / {pr_count:6}")


def count_html(fpath):
    fim = open(fpath).read()
    count = 0
    for href in mbdata.href_re.findall(fim):
        if '/' not in href:
            count += 1
    report(fpath, count, count)
    return count


def count_directory(pdir):
    count = len(glob.glob(f'.{pdir}/*.jpg'))
    report(pdir, count, count)
    return count


def count_combo_one_only(pdir, prefs, roots, suffs):
    count = 0
    for root in roots:
        found = False
        for pref in prefs:
            for suff in suffs:
                for ext in mbdata.ImgType.otypes():
                    fl = glob.glob(f'./{pdir}/{pref}{root}{suff}.{ext}')
                    for fn in fl:
                        if os.path.exists(fn):
                            count += 1
                            found = True
                            break
                    if found:
                        found = True
                        break
                if found:
                    found = True
                    break
            if found:
                found = True
                break
    report(pdir, count, len(roots))
    return count


def count_combo(pdir, prefs, roots, suffs):
    count = 0
    for root in roots:
        for pref in prefs:
            for suff in suffs:
                for ext in mbdata.ImgType.otypes():
                    fl = glob.glob(f'./{pdir}/{pref + '_' if pref else ''}{root}{suff}.{ext}')
                    for fn in fl:
                        if os.path.exists(fn):
                            count += 1
    report(pdir, count, len(roots))
    return count


def get_year(pif, region, year):
    pif.ren.set_pic_dir = (
        config.ImgDir.PROD_LRW.top if year < 1970 else
        config.ImgDir.PROD_LSF.top if year < 1982 else
        config.ImgDir.PROD_UNIV.top if year < 1993 else
        config.ImgDir.PROD_TYCO.top if year < 1998 else
        config.ImgDir.PROD_MT_LAUREL.top if year < 2005 else
        config.ImgDir.PROD_EL_SEG.top if year < 2016 else
        config.ImgDir.PROD_MWORLD.top)
    return lineup.picture_count(pif, region, str(year))


def get_years(pif, region, ystart, yend, pr_count, im_count):
    for year in range(ystart, yend + 1):
        l_pr, l_im = get_year(pif, region, year)
        pr_count += l_pr
        im_count += l_im
        print("    {year}  {region}  {l_pr:4} / {l_im:4}")
    return pr_count, im_count


def count_lineups(pif):
    pr_count = im_count = 0
    limits = pif.dbh.fetch_lineup_limits()
    ystart = int(limits['min(year)'])
    yend = int(limits['max(year)'])
    pr_count, im_count = get_years(pif, 'W', ystart, 1970, pr_count, im_count)
    pr_count, im_count = get_years(pif, 'U', 1971, yend, pr_count, im_count)
    pr_count, im_count = get_years(pif, 'R', 1971, yend, pr_count, im_count)
    pr_count, im_count = get_years(pif, 'L', 2008, 2011, pr_count, im_count)
    pr_count, im_count = get_years(pif, 'D', 1999, 2001, pr_count, im_count)
    pr_count, im_count = get_years(pif, 'B', 2000, 2001, pr_count, im_count)
    pr_count, im_count = get_years(pif, 'A', 2000, 2001, pr_count, im_count)
    report("lineups", im_count, pr_count)
    return 0  # count


def count_pub(pif):
    recs = pif.dbh.fetch_publications()
    count = 0
    count += count_combo(
        config.ImgDir.CAT.top, [mbdata.ImgSiz.SMALL, ''], [x['base_id.id'].lower() for x in recs], ['', '_*'])
    count += count_combo(config.ImgDir.MAN.top, [mbdata.ImgSiz.SMALL], [x['base_id.id'].lower() for x in recs], [''])
    return count


def count_pack(pif):
    recs = pif.dbh.fetch_packs()
    count = 0
    count += count_combo_one_only(
        config.ImgDir.PROD_PACK.top,
        [mbdata.ImgSiz.TINY, mbdata.ImgSiz.SMALL, mbdata.ImgSiz.PETITE, mbdata.ImgSiz.MEDIUM],
        [x['base_id.id'].lower() for x in recs], [''])
    count += count_combo(config.ImgDir.PROD_PACK.top, [mbdata.ImgSiz.LARGE, mbdata.ImgSiz.HUGE], [x['base_id.id'].lower()
                         for x in recs], [''])
    count += count_combo(config.ImgDir.MAN.top, [mbdata.ImgSiz.SMALL], [x['base_id.id'].lower() for x in recs], [''])
    return count


def count_man(pif):
    recs = pif.dbh.fetch_casting_list()
    count = 0
    count += count_combo(config.ImgDir.MAN.top, [mbdata.ImgSiz.SMALL],
                         [x['base_id.id'].lower() for x in recs], [''])
    count += count_combo(
        config.ImgDir.ADD.top, ['a', 'b', 'e', 'i', 'p', 'r'], [x['base_id.id'].lower() for x in recs], [''])
    count += count_combo(config.ImgDir.MAN_ICON.top, ['i'], [x['base_id.id'].lower() for x in recs], [''])
    count += count_combo(config.ImgDir.MAN.top, ['z'],
                         [x['base_id.id'].lower() for x in recs], [''])
    return count


def count_var(pif):
    varrecs = pif.dbh.fetch_variations_bare()
    recs = []
    for var in varrecs:
        var_id = var['variation.var']
        if var['variation.picture_id']:
            var_id = var['variation.picture_id']
        recs.append(f'{var['variation.mod_id']}-{var_id}'.lower())
    count = 0
    count += count_combo(config.ImgDir.VAR.top, [mbdata.ImgSiz.SMALL], recs, [''])
    return count


def count_box(pif):
    pr_count, im_count = 0, 0  # multip.count_boxes(pif)
    report("box", im_count, pr_count)
    return im_count


def count_from_file(fpath, tag, fld, pdir):
    pr_count = im_count = 0
    for ln in open(fpath).readlines():
        lns = ln.strip().split('|')
        if lns and lns[0] == tag:
            pr_count += 1
            if os.path.exists(f'{pdir}/{lns[fld]}.jpg'):
                im_count += 1
    report(fpath, im_count, pr_count)
    return im_count


@basics.command_line
def main(pif):
    pif = basics.get_page_info('editor')

    count = 0
    count += count_from_file('src/coll43.dat', 'm', 2, config.ImgDir.COLL_43.top)
    count += count_from_file('src/coll72.dat', 'm', 2, config.ImgDir.COLL_43.top)
    count += count_from_file('src/coll18.dat', 'm', 2, config.ImgDir.COLL_43.top)
    count += count_box(pif)
    count += count_directory(config.ImgDir.PROD_SERIES.top)
    count += count_directory(config.ImgDir.ACC.top)
    count += count_directory(config.ImgDir.BLISTER.top)
    count += count_directory(config.ImgDir.PROD_CODE_2.top)
    count += count_directory(config.ImgDir.PROD_COLL_64.top)
    # count += count_html(config.ImgDir.ADS.top + '/index.php')
    # count += count_html(config.ImgDir.ERRORS.top + '/index.html')
    # count += count_lineups(pif)
    count += count_man(pif)
    count += count_var(pif)
    count += count_pack(pif)
    count += count_pub(pif)

    print()
    report('total', count)


# from lineup.  dumping here for now.
# def picture_count(pif, region, year):
#     # nonfunctional as yet
#     pr_count = im_count = 0
#     return 0, 0
#     year = useful.correct_year(year)
#     region = mbdata.correct_region(region, year)
#     # llineup = {'id': region, 'section': [], 'name': '', 'tail': []}
#
#     region, lsec, secs, xsecs = get_man_sections(pif, year, region, dict(mbdata.lineup_types).keys())
#     if not region:
#         return 0, 0
#
#     modlist = list(generate_man_lineup(pif, year, region))
#
#     endv = len(modlist)
#     for sec in reversed(secs):
#         sec['end'] = endv
#         endv = sec['start']
#
#     lsec['id'] = region
#     lsec['range'] = []
#
#     if secs:
#         for lran in secs:
#             lran.update({
#                 'id': region + '_' + str(lran['display_order']),
#                 'entry': [],
#                 'graphics': pif.ren.img.format_optional(
#                     [(lran['img_format'][:2] + region + 's%02d' % lran['display_order']).lower()])
#             })
#             count = count_section(pif, lsec, lran, modlist[lran['start']:lran['end']], region, year)
#             pr_count += count[0]
#             im_count += count[1]
#     else:
#         lran = copy.deepcopy(lsec)
#         lran.update({'id': region + '_1', 'name': '', 'entry': [], 'note': '', 'graphics': '&nbsp;'})
#         count = count_section(pif, lsec, lran, modlist, region, year)
#         pr_count += count[0]
#         im_count += count[1]
#
#     # ==================================
#
#     # xsecs = get_extra_sections(pif, year)
#     create_extra_lineup(pif, year, xsecs, verbose=pif.ren.verbose)
#
#     for lran in xsecs:
#         lran.update({
#             'id': 'X_' + str(lran['display_order']),
#             'entry': [],
#             'graphics': pif.ren.img.format_optional([(lran['img_format'][:2] + region +
#                 's%02d' % lran['display_order']).lower()])
#         })
#         count = count_section(pif, lsec, lran, lran['mods'], 'X', year)
#         pr_count += count[0]
#         im_count += count[1]
#     return pr_count, im_count
#
#
# def count_section(pif, lsec, lran, mods, region, year):
#     im_count = pr_count = 0
#     for mod in mods:
#         mod.image_format = lran['img_format']
#         pdir = pif.ren.img.pic_dir
#         if lran.get('pic_dir'):
#             pdir = lran['pic_dir']
#         mod.pdir = pdir
#         pr_count += 1
#         im_count += count_lineup_model(pif, mod)
#     return pr_count, im_count


if __name__ == '__main__':  # pragma: no cover
    main()
