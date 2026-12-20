#!/usr/local/bin/python

import uuid

import basics
import config
import render
import useful


# ------ user editor


def print_users(pif):
    table_data = pif.dbh.get_table_data('user')
    entries = []
    for user in pif.dbh.fetch_users():
        user['user_id'] = useful.fmt.link(f'/user/{user["id"]}/', user["user_id"])
        flags = [x[1] for x in table_data.bits.get('flags', []) if (user['flags'] & int(x[0], 16))]
        user['flags'] = '<br>'.join(flags)
        entries.append(user)

    llistix = render.Listix(section=[
        render.Section(colist=table_data.columns, headers=table_data.title, range=[render.Range(entry=entries)])])
    return pif.ren.format_template('simplix.html', listix=llistix)


def print_user_form(pif, id):
    user = pif.dbh.fetch_user(id)
    if not user:
        return print_users(pif)

    cols = ['title', 'value']
    heads = dict(zip(cols, ['Titles', 'Values']))
    entries = []
    table_data = pif.dbh.get_table_data('user')
    for col in table_data.columns:
        title = table_data.title[col]
        if col == 'id':
            value = f'{pif. form.put_hidden_input(id=user[col])}<div class="lefty">{user[col]}</div>'
            value += useful.fmt.button('delete', f'/user/{id}/', args={'delete': 1}, also={'style': 'float:right'})
        elif col in table_data.bits:
            value = pif.form.put_checkbox(col, table_data.bits[col], useful.bit_list(user[col], digits=4))
        elif col == 'email':
            value = pif.form.put_text_input(col, 60, value=user[col])
        else:
            value = pif.form.put_text_input(col, 80, value=user[col])
        entries.append({'title': title, 'value': value})

    chpass = f"{pif.secure_host}/chpass/?id={id}"
    lrange = render.Range(entry=entries, note='')
    lsection = render.Section(colist=cols, headers=heads, range=[lrange],
                              header=pif.form.put_form_start(action='/user/',
                                                             name='userform', method='post', token=True),
                              footer=(
        f'{pif.form.put_button_input("save changes", "submit")} -\n'
        f'{pif.form.put_button_reset("userform")} -\n'
        f'{useful.fmt.button("change password", chpass)}</form>'))
    llistix = render.Listix(section=[lsection])
    return pif.ren.format_template('simplix.html', listix=llistix)


def delete_user(pif):
    pif.dbh.delete_user(pif.form.get_str('id'))


def update_user(pif):
    newuser = pif.dbh.fetch_user(user_id=pif.form.get_str('user_id'))
    if newuser and newuser['id'] != pif.form.get_int('id'):
        raise useful.SimpleError('The requested user ID is already in use.', status=409)
    pif.form.set_val('flags', pif.form.get_bits('flags'))
    pif.dbh.update_user(pif.form.get_int('id'), **pif.form.get_dict(keylist=pif.dbh.get_table_data('user').columns))


@basics.cgi_page
def cgi_user_main(pif):
    pif.ren.set_button_comment(pif)
    pif.restrict('a')
    pif.ren.set_page_extra(pif.ren.reset_button_js)
    if pif.form.has('user_id'):
        update_user(pif)
    elif pif.form.has('delete'):
        delete_user(pif)
    elif pif.form.has('id'):
        return print_user_form(pif, pif.form.get_str('id'))
    return print_users(pif)


# ------ login


@basics.cgi_page
def cgi_login_main(pif):
    if pif.form.has('user_id') and pif.form.has('p'):
        user = pif.dbh.fetch_user(user_id=pif.form.get_str('user_id'), passwd=pif.form.get_str('p'))
        if user:
            pif.dbh.update_user_last_login(user['id'])
            pif.create_cookie(user)
            if not user['flags'] & config.Flag.USER_VERIFIED:
                raise useful.Redirect('/validate/')
            raise useful.Redirect(pif.form.get_str('dest', '/'))
        useful.msg.warn("Login Failed!")

    return pif.ren.format_template('login.html', dest=pif.form.get_str('dest', '/'),
                                   register='signup.cgi?dest=' + pif.form.get_str('dest', '/'),
                                   forgot='recover.cgi')


# ------ logout


@basics.cgi_page
def cgi_logout_main(pif):
    pif.dbh.delete_cookie(pif.user_id, ip=pif.remote_addr)
    pif.ren.set_cookie(pif.ren.secure.clear_cookie(['id']))
    raise useful.Redirect(pif.form.get_str('dest', '/'))


# ------ signup


def create(pif):
    # os.environ['PYTHON_EGG_CACHE'] = '/var/tmp'
    user_id = pif.form.get_str('user_id')
    p1 = pif.form.get_str('p')
    p2 = pif.form.get_str('p2')
    email = pif.form.get_str('email')
    if not user_id or (set(user_id) - set(useful.idchars)):
        raise useful.SimpleError('That is not a legal user ID.', status=406)
    if pif.dbh.fetch_user(user_id=user_id):
        raise useful.SimpleError('That ID is already in use.', status=409)
    if not email:
        raise useful.SimpleError('Please specify an email address.', status=406)
    if not p1 or p1 != p2:
        raise useful.SimpleError('Please specify the same password in both password boxes.', status=406)

    vkey = useful.generate_token(10)
    rec_id = pif.dbh.create_user(passwd=p1, vkey=vkey, privs='b', **pif.form.form)
    if rec_id:
        user = pif.dbh.fetch_user(id=rec_id)
        generate_signup_email(pif, user)
        useful.msg.warn("Your account has been created.  Please check your email for the verification.")
        raise useful.Redirect("/validate/")

    return pif.ren.format_template('signup.html', dest=pif.form.get_str('dest'))


def generate_signup_email(pif, user):
    msg = load_email(pif, user, 'signup')
    useful.sub.simple_process(('/usr/sbin/sendmail', '-t',), msg)


def load_email(pif, user, email):
    text = pif.dbh.fetch_key_value('user', email).key_value
    text = text.replace('{host}', pif.server_name)
    text = text.replace('{secure_host}', pif.secure_host)
    text = text.replace('{validate}', "{secure_host}/validate/?user_id={user_id}&vkey={vkey}")
    for k in ["email", "first_name", "host", "last_name", "user_id", "validate", "vkey"]:
        text = text.replace(f'{{{k}}}', user[k])
    return text


@basics.cgi_page
def cgi_register_main(pif):
    if pif.form.get_str('user_id'):
        return create(pif)

    return pif.ren.format_template('signup.html', dest=pif.form.get_str('dest'))


# ------ chpass


@basics.cgi_page
def cgi_change_password_main(pif):
    pif.ren.title = 'Change Password'
    pif.ren.hide_title = False

    if not pif.user_id:
        raise useful.SimpleError("It doesn't look like you're logged in!", status=401)
    if pif.form.has('id') and pif.is_allowed('a') and pif.form.get_int('id') != pif.user_id:
        user = pif.dbh.fetch_user(pif.form.get_int('id'))
    else:
        user = pif.user
    if not user:
        raise useful.SimpleError(f'That user record ({pif.user_id}) was not found.', status=404)

    if pif.is_allowed('a') and 'p1' in pif.form:
        user_id = pif.form.get_int('id')
        if pif.form.get_str('p1') != pif.form.get_str('p2'):
            useful.msg.warn("The new passwords don't match!")
        else:
            pif.dbh.update_password(user_id, pif.form.get_str('p2'))
            useful.msg.warn("This password has been changed.")
    elif 'op' in pif.form:
        newuser = pif.dbh.fetch_user(user_id=pif.user_id, passwd=pif.form.get_str('op'))
        if not newuser:
            useful.msg.warn("That password isn't correct!")
        elif pif.form.get_str('p1') != pif.form.get_str('p2'):
            useful.msg.warn("The new passwords don't match!")
        else:
            pif.dbh.update_password(pif.user_id, pif.form.get_str('p2'))
            pif.dbh.update_user(pif.user_id, ckey=uuid.uuid4())
            pif.create_cookie()
            useful.msg.warn("Your password has been changed.")

    entries = [
        {'title': 'Old password:', 'value': pif.form.put_password_input('op')},
        {'title': 'New password:', 'value': pif.form.put_password_input('p1')},
        {'title': 'Retry new password:', 'value': pif.form.put_password_input('p2')},
    ]
    lsection = render.Section(
        colist=['title', 'value'],
        range=[render.Range(entry=entries)],
        noheaders=True,
        header=pif.form.put_form_start(method='post', token=pif.dbh.create_token()),
        footer=pif.form.put_hidden_input(id=user['id']) + pif.form.put_button_input() + "</form>",
    )
    return pif.ren.format_template(
        'simplix.html',
        header='''<br>You have requested to change your password.<br>''',
        listix=render.Listix(section=[lsection]), nofooter=True)


# ------ validate


@basics.cgi_page
def cgi_validate_main(pif):

    if not pif.user_id:
        raise useful.Redirect("/login/")
    user = pif.user
    if 'vkey' in pif.form:
        if user and user.vkey == pif.form.get_str('vkey'):
            rec_id = user.id
            pif.dbh.verify_user(rec_id)
            useful.msg.warn("Your account has been verified!")
            raise useful.Redirect("/", delay=5)
        else:
            useful.msg.warn("That code is not correct.  Please try again.")

    if 'resend' in pif.form:
        generate_signup_email(pif, pif.user)
        useful.msg.warn("The code has been resent.")

    return pif.ren.format_template('validate.html', user_id=pif.user.user_id, dest=pif.form.get_str('dest'))


# def verify(pif, user_id, vkey):
#     user = pif.dbh.fetch_user(vkey=vkey, user_id=user_id)
#     if user:
#         rec_id = user.id
#         pif.dbh.verify_user(rec_id)
#         useful.msg.warn("Your account has been verified!  Now please log in.<br><hr>")
#         raise useful.Redirect("/login/", delay=5)
#
#     useful.msg.warn("You have not verified your account.  Please contact staff@bamca.org for help.")
#     raise useful.Redirect("/", delay=5)


# ------ recover


@basics.cgi_page
def cgi_recover_main(pif):
    hide_vkey = recovering = False
    user_id = None
    if pif.form.has('user_id'):
        if pif.form.has('vkey'):
            user = pif.dbh.fetch_user(user_id=pif.form.get_alnum('user_id'), vkey=pif.form.get_alnum('vkey'))
            if user:
                if pif.form.has('p1') and pif.form.get_str('p1') == pif.form.get_str('p2'):
                    pif.dbh.update_password(user['id'], pif.form.get_str('p2'))
                    pif.dbh.update_user(rec_id=user['id'], flags=user['flags'] & ~config.Flag.USER_PASSWORD_RECOVERY)
                    pif.ren.set_cookie(pif.ren.secure.clear_cookie(['id']))
                    useful.msg.warn("Your password has been changed.")
                    raise useful.Redirect('/login/', delay=5)
                else:
                    user_id = user['user_id']
                    recovering = hide_vkey = True
        else:
            user = pif.dbh.fetch_user(email=pif.form.get_str('user_id'))
            if not user:
                user = pif.dbh.fetch_user(user_id=pif.form.get_alnum('user_id'))
            if user:
                pif.dbh.update_user(rec_id=user['id'], flags=user['flags'] | config.Flag.USER_PASSWORD_RECOVERY)
                generate_recovery_email(pif, user)
                recovering = True
                user_id = user['user_id']
    return pif.ren.format_template('recover.html', recovering=recovering, user_id=user_id, show_vkey=not hide_vkey)


def generate_recovery_email(pif, user):
    msg = load_email(pif, user.todict(), 'password')
    useful.sub.simple_process(('/usr/sbin/sendmail', '-t',), msg)


# ------ user profile


@basics.cgi_page
def cgi_profile_main(pif):
    pif.ren.title = 'User Profile'
    pif.ren.hide_title = False

    if not pif.user_id:
        raise useful.SimpleError("It doesn't look like you're logged in!", status=401)
    table_data = pif.dbh.get_table_data('user')
    user = pif.user
    if not user:
        raise useful.SimpleError(f'That user record ({pif.user_id}) was not found.', status=404)
    if 'user_id' in pif.form:
        newuser = pif.dbh.fetch_user(user_id=pif.form.get_str('user_id'))
        if newuser and newuser.id != pif.form.get_int('id'):
            raise useful.SimpleError('Sorry, but that user ID is already in use.', status=409)
        if pif.dbh.update_profile(user, **pif.form.form):
            useful.msg.warn('Your profile has been updated.')
        else:
            useful.msg.warn('Updating your profile failed.')
    # if email changed, clear verified

    header = pif.form.put_form_start(method='post', token=pif.dbh.create_token())
    rows = table_data.editable

    def prof_row(row):
        return {'title': table_data.title[row], 'value': pif.form.put_text_input(
            row, table_data.fields[row]['length'], 80, value=user[row]) + (
            '<br>If you change your email address, you will have to verify the new one.' if row == 'email' else '')}

    entries = [prof_row(row) for row in rows]
    if user['flags'] & config.Flag.USER_BAMCA_MEMBER:
        entries[0]['value'] += ' ' + pif.ren.img.format_art('bamca_member')
    footer = pif.form.put_hidden_input(id=user['id'])
    footer += pif.form.put_button_input() + "</form>"
    footer += useful.fmt.button('change password', '/chpass/')
    if user['photographer_id']:
        footer += useful.fmt.button('your pictures', f'/photogs/{user['photographer_id']}/')
    lsection = render.Section(colist=['title', 'value'], range=[render.Range(entry=entries)],
                              noheaders=True, header=header, footer=footer)
    return pif.ren.format_template(
        'simplix.html',
        header=('''<br>Currently this information is only available to administrators of this website.  We're '''
                '''looking at possibly doing more in the future though.<br><br>'''),
        listix=render.Listix(section=[lsection]), nofooter=True)


# ------ commands ------------------------


def user_list(pif):
    print(pif.dbh.fetch_users())


def daily_count(pif, date):
    year, month = date.split('-')
    total = 0
    ips = {}
    for x in open('/usr/local/www/bamca/logs/www.url' + year + month + '.log').readlines():
        xl = x.split()
        ips.setdefault(xl[0], set())
        ips[xl[0]].add(xl[7])
    for x, y in sorted(ips.items()):
        total += len(y)
        print(x, len(y))
    print('average', total / len(ips))


cmds = [
    ('l', user_list, "list users"),
    ('d', daily_count, "daily count: yyyy-mm-dd"),
]


if __name__ == '__main__':  # pragma: no cover
    basics.process_command_list(cmds=cmds)
