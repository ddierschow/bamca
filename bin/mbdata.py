import enum
import re

import config

modsperpage = 100  # a laudable goal

verno = ' abcdefghijklmnopqrstuvwxyz'


class Region(enum.Enum):
    W = ("Worldwide", '', '')
    U = ("United States", 'W', 'USA')
    R = ("Rest of World", 'W', 'International')
    A = ("Australia", 'R', 'Australia (1981, 1987, 1991-1993, 1997, 2000, 2001)')
    B = ("Britain", 'R', 'UK (2000, 2001)')
    D = ("Germany", 'R', 'Germany (1999-2001)')
    L = ("Latin America", 'W', 'Latin America (2008-2011)')
    J = ("Japan", 'R', 'Japan (1977-1992)')
    X = ("Worldwide", 'W', '')

    def __new__(cls, value, parent, dbname):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.parent = parent
        obj.dbname = dbname
        return obj

    def __init__(self, value, parent, dbname):
        pass

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name].value if cls.has(name) else default

    @classmethod
    def key(cls, value, default):
        for x in cls:
            if x.name == value:
                return x.name
        return default

    @classmethod
    def select(cls, prefix=''):
        return [(f'{prefix}{x.name}', x.value) for x in cls]

    @classmethod
    def regionlist(cls):
        return [x.name for x in cls if x.name != 'X']

    @classmethod
    def tree(cls, region):
        lreg = region.upper()
        if lreg.startswith('X'):
            return [lreg]
        line_regions = []
        while lreg:
            line_regions.append(lreg)
            lreg = cls[lreg].parent if cls.has(lreg) else ''
        return line_regions


class ModelType(enum.Enum):
    AC = ('Accessory', 'Casting', config.ImgDir.ACC.rel)
    ET = ('Early Toy', 'Casting')
    KS = ('King Size', 'Casting', config.ImgDir.KING.rel)
    RW = ('Regular Wheel', 'Casting', config.ImgDir.PROD_LRW.rel)
    SB = ('Sky Buster', 'Casting', config.ImgDir.SKY.rel)
    SF = ('Superfast', 'Casting')
    BR = ('Budget Range', 'Casting')
    YY = ('YesterYear', 'Casting')
    CH = ('Character Car', 'Casting')
    PS = ('Playset', 'Casting')
    CC = ('Carrying Case', 'Case')
    PK = ('Packaging', 'Publication', config.ImgDir.PACKAGE.rel)
    PC = ('Pocket Catalog', 'Publication')
    DC = ('Dealer Catalog', 'Publication')
    RY = ('Roadway', 'Publication')
    PZ = ('Puzzle', 'Publication')
    GM = ('Game', 'Publication', config.ImgDir.GAME.rel)
    BK = ('Book', 'Publication', config.ImgDir.BOOK.rel)
    PD = ('Periodical', 'Publication')
    AD = ('Advertisement', 'Advertisement', config.ImgDir.ADS.rel)
    MP = ('Multipack', 'Package', config.ImgDir.PROD_PACK.rel)
    SE = ('Series', 'Package')
    LI = ('Lineup', 'Package')

    def __new__(cls, value, title, imgdir=None):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.title = title
        obj.imgdir = imgdir
        return obj

    def __init__(self, value, title, imgdir=None):
        pass

    @classmethod
    def has(cls, value):
        return value in cls.__members__

    @classmethod
    def select(cls, prefix=''):
        return [(f'{prefix}{x.name}', x.value) for x in cls]

    @classmethod
    def titles(cls):
        return [x.title for x in cls]


class Country(enum.Enum):
    AF = "Afghanistan"
    AL = "Albania"
    DZ = "Algeria"
    AD = "Andorra"
    AO = "Angola"
    AG = "Antigua and Barbuda"
    AR = "Argentina"
    AM = "Armenia"
    AU = "Australia"
    AT = "Austria"
    AZ = "Azerbaijan"
    BS = "Bahamas"
    BH = "Bahrain"
    BD = "Bangladesh"
    BB = "Barbados"
    BY = "Belarus"
    BE = "Belgium"
    BZ = "Belize"
    BJ = "Benin"
    BT = "Bhutan"
    BO = "Bolivia"
    BA = "Bosnia and Herzegovina"
    BW = "Botswana"
    BR = "Brazil"
    BN = "Brunei Darussalam"
    BG = "Bulgaria"
    BF = "Burkina Faso"
    BI = "Burundi"
    KH = "Cambodia"
    CM = "Cameroon"
    CA = "Canada"
    CV = "Cape Verde"
    CF = "Central African Republic"
    TD = "Chad"
    CL = "Chile"
    CN = "China"
    CO = "Colombia"
    KM = "Comoros"
    CD = "Congo Democratic Republic"
    CG = "Congo"
    CR = "Costa Rica"
    CI = "Cote D'Ivoire"
    HR = "Croatia (Hrvatska)"
    CU = "Cuba"
    CY = "Cyprus"
    CZ = "Czech Republic"
    DK = "Denmark"
    DJ = "Djibouti"
    DO = "Dominican Republic"
    DM = "Dominica"
    DD = "East Germany"
    EC = "Ecuador"
    EG = "Egypt"
    SV = "El Salvador"
    GQ = "Equatorial Guinea"
    ER = "Eritrea"
    EE = "Estonia"
    ET = "Ethiopia"
    EU = "Europe"
    FJ = "Fiji"
    FI = "Finland"
    FR = "France"
    GA = "Gabon"
    GM = "Gambia"
    GE = "Georgia"
    DE = "Germany"
    GH = "Ghana"
    GR = "Greece"
    GD = "Grenada"
    GT = "Guatemala"
    GW = "Guinea-bissau"
    GN = "Guinea"
    GY = "Guyana"
    HT = "Haiti"
    HN = "Honduras"
    HK = "Hong Kong"
    HU = "Hungary"
    IS = "Iceland"
    IN = "India"
    ID = "Indonesia"
    IR = "Iran"
    IQ = "Iraq"
    IE = "Ireland"
    IL = "Israel"
    IT = "Italy"
    JM = "Jamaica"
    JP = "Japan"
    JO = "Jordan"
    KZ = "Kazakhstan"
    KE = "Kenya"
    KI = "Kiribati"
    KP = "North Korea"
    KR = "South Korea"
    KW = "Kuwait"
    KG = "Kyrgyzstan"
    LA = "Lao"
    LV = "Latvia"
    LB = "Lebanon"
    LS = "Lesotho"
    LR = "Liberia"
    LY = "Libyan Arab Jamahiriya"
    LI = "Liechtenstein"
    LT = "Lithuania"
    LU = "Luxembourg"
    MO = "Macau"
    MK = "Macedonia"
    MG = "Madagascar"
    MW = "Malawi"
    MY = "Malaysia"
    MV = "Maldives"
    ML = "Mali"
    MT = "Malta"
    MH = "Marshall Islands"
    MR = "Mauritania"
    MU = "Mauritius"
    MX = "Mexico"
    FM = "Micronesia"
    MD = "Moldova"
    MC = "Monaco"
    MN = "Mongolia"
    MA = "Morocco"
    MZ = "Mozambique"
    MM = "Myanmar"
    NA = "Namibia"
    NR = "Nauru"
    NP = "Nepal"
    NL = "Netherlands"
    NZ = "New Zealand"
    NI = "Nicaragua"
    NG = "Nigeria"
    NE = "Niger"
    NO = "Norway"
    OM = "Oman"
    PK = "Pakistan"
    PW = "Palau"
    PS = "Palestinian Authority"
    PA = "Panama"
    PG = "Papua New Guinea"
    PY = "Paraguay"
    PE = "Peru"
    PH = "Philippines"
    PL = "Poland"
    PT = "Portugal"
    QA = "Qatar"
    RO = "Romania"
    RU = "Russia"
    RW = "Rwanda"
    KN = "Saint Kitts and Nevis"
    LC = "Saint Lucia"
    VC = "Saint Vincent and the Grenadines"
    WS = "Samoa"
    SM = "San Marino"
    ST = "Sao Tome and Principe"
    SA = "Saudi Arabia"
    SN = "Senegal"
    CS = "Serbia and Montenegro"
    SC = "Seychelles"
    SL = "Sierra Leone"
    SG = "Singapore"
    SK = "Slovakia"
    SI = "Slovenia"
    SB = "Solomon Islands"
    SO = "Somalia"
    ZA = "South Africa"
    ES = "Spain"
    LK = "Sri Lanka"
    SD = "Sudan"
    SR = "Suriname"
    SZ = "Swaziland"
    SE = "Sweden"
    CH = "Switzerland"
    SY = "Syria"
    TW = "Taiwan"
    TJ = "Tajikistan"
    TZ = "Tanzania"
    TH = "Thailand"
    TL = "Timor-Leste"
    TG = "Togo"
    TO = "Tonga"
    TT = "Trinidad and Tobago"
    TN = "Tunisia"
    TR = "Turkey"
    TM = "Turkmenistan"
    TV = "Tuvalu"
    UG = "Uganda"
    UA = "Ukraine"
    AE = "United Arab Emirates"
    GB = "United Kingdom"
    US = "United States"
    UY = "Uruguay"
    UZ = "Uzbekistan"
    VU = "Vanuatu"
    VA = "Vatican (Holy See)"
    VE = "Venezuela"
    VN = "Viet Nam"
    EH = "Western Sahara"
    YE = "Yemen"
    ZM = "Zambia"
    ZW = "Zimbabwe"
    ROW = "Rest of World"
    LAM = "Latin America"

    @classmethod
    def all(cls):
        return list(sorted([x for x in cls], reverse=True, key=lambda x: x.value))

    @classmethod
    def select(cls, prefix=''):
        return [(f'{prefix}{x.name}', x.value) for x in cls.all()]

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name].value if cls.has(name) else default

    @property
    def image(self):
        return f'{config.ImgDir.FLAG.top}/{self.name.lower()}.gif'


class ImgSiz(enum.Enum):

    ENORMOUS = ('e', 1200, 720)
    GIGANTIC = ('g', 1000, 600)
    HUGE = ('h', 800, 480)
    LARGE = ('l', 600, 360)
    MEDIUM = ('m', 400, 240)
    PETITE = ('p', 300, 180)
    SMALL = ('s', 200, 120)
    TINY = ('t', 100, 60)
    MICRO = ('u', 50, 30)
    VERY_SMALL = ('v', 25, 15)

    LARGEST = ENORMOUS

    def __new__(cls, value, size_x, size_y):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.size_x = size_x
        obj.size_y = size_y
        return obj

    def __init__(self, value, size_x, size_y):
        pass

    @classmethod
    def sizes(cls):
        return list(sorted([x.value for x in cls], reverse=True))

    @classmethod
    def common_sizes(cls):
        return [cls.TINY, cls.SMALL, cls.MEDIUM, cls.LARGE]

    @classmethod
    def select(cls, prefix='', short=False):
        return [(f'{prefix}{x.value}', x.text[0] if short else x.text) for x in cls]

    @property
    def size(self):
        return (self.size_x, self.size_y)

    @property
    def text(self):
        return self.name.lower().replace('_', ' ')

    @property
    def uvalue(self):
        return self.value.upper()


class ImgAdd(enum.Enum):

    ADVERTISEMENT = 'f'
    BASEPLATE = 'b'
    COMPARISON = 'z'
    CUSTOM = 'a'
    DETAIL = 'd'
    ERROR = 'e'
    INTERIOR = 'i'
    PROTOTYPE = 'p'
    REAL = 'r'
    BOX = 'x'
    GROUP = 'g'
    ARTWORK = 'w'
    VERTICAL_ART = 'v'

    @property
    def text(self):
        return self.name.lower().replace('_', ' ')

    @property
    def uvalue(self):
        return self.value.upper()

    @classmethod
    def adds(cls):
        return list(sorted([x for x in cls], key=lambda x: x.name))

    @classmethod
    def select(cls, prefix=''):
        return [(f'{prefix}{x.value}', x.text) for x in cls.adds()]


class ImgType(enum.Enum):

    bmp = ('BMP', 'Content-Type: image/bmp', [['/usr/local/bin/bmptopnm']], [['/usr/local/bin/ppmtobmp']])
    gif = ('GIF', 'Content-Type: image/gif', [['/usr/local/bin/giftopnm']],
           [['/usr/local/bin/pnmquant', '256'], ['/usr/local/bin/ppmtogif']])
    ico = ('ICO', 'Content-Type: image/x-icon', [['/usr/local/bin/winicontoppm']], [['/usr/local/bin/ppmtowinicon']])
    jpg = ('JPG', 'Content-Type: image/jpeg', [['/usr/local/bin/jpegtopnm']], [['/usr/local/bin/pnmtojpeg']])
    jpeg = ('JPEG', 'Content-Type: image/jpeg', [['/usr/local/bin/jpegtopnm']], None)
    png = ('PNG', 'Content-Type: image/png', [['/usr/local/bin/pngtopnm']], [['/usr/local/bin/pnmtopng']])
    tif = ('TIF', 'Content-Type: image/tiff', [['/usr/local/bin/tifftopnm']], None)
    webp = ('WEBP', 'Content-Type: image/webp', [['/usr/local/bin/dwebp', '-pam']], None)
    xbm = ('XBM', 'Content-Type: image/x-xbitmap', [['/usr/local/bin/xbmtopbm']], None)
    _ = ('', 'Content-Type: image/jpeg', [['/usr/local/bin/jpegtopnm']], None)

    def __new__(cls, value, ctype, inputter, outputter):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.ctype = ctype
        obj.inputter = inputter
        obj.outputter = outputter
        return obj

    def __init__(self, value, ctype, inputter, outputter):
        pass

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default=None):
        return cls[name].value if cls.has(name) else default

    @classmethod
    def get_inputter(cls, name, default=None):
        return cls[name].inputter if cls.has(name) else default

    @classmethod
    def get_outputter(cls, name, default=None):
        return cls[name].outputter if cls.has(name) else default

    @classmethod
    def itypes(cls):
        return [x.name for x in cls if x.value and x.inputter]

    @classmethod
    def otypes(cls):
        return [x.name for x in cls if x.value and x.outputter]


class VehicleTypeEnum(enum.Enum):

    def __new__(cls, value):
        obj = object.__new__(cls)
        obj._value_ = value['name']
        obj.slot = value['slot']
        obj.icon = value['icon']
        return obj

    def __init__(self, value):
        pass

    @classmethod
    def chars(cls):
        return ''.join(
            sorted([x.name for x in cls if x.slot == 1], key=lambda x: cls[x].value) +
            sorted([x.name for x in cls if x.slot == 2], key=lambda x: cls[x].value))

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default=None):
        name = f'{name}'  # just in case it got mutated to a friggin number
        return cls[name].value if cls.has(name) else default

    @classmethod
    def get_icon(cls, value, default=None):
        value = f'{value}'
        return cls[value].icon if cls.has(value) else default

    @classmethod
    def select(cls, prefix=''):
        # might want to rewrite this to use the explicit order in chars()
        return [(f'{prefix}{cls[x].name}', cls[x].value) for x in cls.chars()]

    @classmethod
    def text_types(cls, typespec):
        return ', '.join([cls.get(t) for t in (typespec or []) if t])

    @staticmethod
    def check(props, avail):
        def type_match(t1, t2):
            return not (set(t1 or '') - set(t2 or ''))

        prop_n, prop_y = (
            props if isinstance(props, tuple) else
            (props.get('n'), props.get('y'),) if isinstance(props, dict) else
            (None, None))
        if prop_n or prop_y:
            if prop_n and any([type_match(x, avail) for x in prop_n]):
                return False
            if prop_y and not type_match(prop_y, avail):
                return False
        return True


VehicleType = None  # placeholder


class ListType(enum.Enum):
    NORMAL = ('',)
    LARGE = ('lrg',)
    CHECKLIST = ('ckl',)
    THUMBNAIL = ('thm',)
    TEXT = ('txt', 'text/plain')
    CSV = ('csv', 'text/csv')
    VAR_CSV = ('vcs', 'text/csv')
    JSON = ('jsn', 'application/json')
    ADMIN = ('adl',)
    PICTURE = ('pxl',)
    LINK = ('lnl',)
    VEHICLE_TYPE = ('vtl',)
    MULTIYEAR = ('myr',)
    TILLEY = ('til',)
    EDITOR = ('edt',)
    DETAIL = ('vdt',)
    DESCR = ('vds',)

    def __new__(cls, value, mime='text/html'):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.mime = mime
        return obj

    def __init__(self, value, mime=None):
        pass

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default=None):
        return cls[name].value if cls.has(name) else default

    @classmethod
    def get_mime_type(cls, name, default='text/html'):
        return cls[name].mime if cls.has(name) else default


class Plant(enum.Enum):

    _ = ('unset', False)
    BR = ('Brazil', True)
    BG = ('Bulgaria', True)
    CN = ('China', False)
    GB = ('England', False)
    HK = ('Hong Kong', False)
    HU = ('Hungary', True)
    JP = ('Japan', True)
    MO = ('Macau', False)
    TH = ('Thailand', False)
    none = ('no origin', False)

    def __new__(cls, value, other):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.other = other
        return obj

    def __init__(self, value, other):
        pass

    @classmethod
    def other(cls):
        return [x.value for x in cls if x.other]

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name].value if cls.has(name) else default

    @classmethod
    def get_value(cls, value, default):
        for x in cls:
            if x.value == value:
                return x.name
        return default

    @classmethod
    def select(cls):
        return [(x.name, x.value) for x in cls if x.name != '_'] + [('unset', 'location unknown or not yet set')]

    @classmethod
    def long_select(cls):
        return sorted([(x.value, x.value) for x in cls])

    @classmethod
    def all(cls):
        return [x.value for x in cls.__members__.values()]


class DecoType(enum.StrEnum):
    _ = ''
    d = 'decal'
    ds = 'decals'
    l = 'label'  # noqa: E741
    ls = 'labels'
    t = 'tampo'
    n = 'no'
    c = 'cast'
    h = 'handpainted'
    m = 'molded plastic'
    f = 'fusion printed'
    i = 'inkjet printed'
    e = 'laser etched'

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name].value if cls.has(name) else default

    @classmethod
    def select(cls):
        return [(x.name if x.name != '_' else '', x.value) for x in cls]


class Material(enum.StrEnum):
    B = 'blisterpack'
    C = 'cardboard'
    S = 'square plastic tube'
    T = 'plastic tube'
    W = 'window box'
    X = 'box'
    L = 'lucite box'
    P = 'plastic'
    U = 'unknown'
    V = 'vinyl'

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name].value if cls.has(name) else default


class BaseLogoEnum(enum.Enum):

    def __new__(cls, value, slot):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.slot = slot
        return obj

    def __init__(self, value, slot):
        pass

    @classmethod
    def has(cls, name):
        return name in cls.__members__

    @classmethod
    def get(cls, name, default):
        return cls[name].value if cls.has(name) else default

    @classmethod
    def logo_type(cls, chars):
        logo = {}
        for ch in chars:
            if cls.has(ch):
                logo[cls[ch].slot] = ch
        return logo.get(1, ''), logo.get(2, '')

    @classmethod
    def select(cls, slot, prefix=''):
        return [('', '(unknown)') if slot == 1 else ('', '')] + [
            (f'{prefix}{x.name}', x.value) for x in cls if x.slot == slot]


base_logo_data = {
    '0': ('(no logo)', 1),
    'a': ('straight "MATCHBOX"', 1),
    'b': ('straight "MATCHBOX" SERIES', 1),
    'c': ('straight MATCHBOX (R)', 1),
    'd': ('italic "MATCHBOX"', 1),
    'e': ('italic MATCHBOX TM', 1),
    'f': ('italic MATCHBOX (R)', 1),
    'g': ('elliptical MATCHBOX', 1),
    'h': ('rectangular "MATCHBOX"', 1),
    'i': ('rectangular "MATCHBOX" small (R)', 1),
    'j': ('rectangular MATCHBOX small TM', 1),
    'k': ('rectangular MATCHBOX large TM', 1),
    'l': ('rectangular MATCHBOX (R) outside', 1),
    'm': ('rectangular MATCHBOX (R) inside', 1),
    '1': ('straight SUPERFAST', 2),
    '2': ('italic SUPERFAST', 2),
    '3': ('Superfast with wheel', 2),
    '4': ('straight MAJOR PACK', 2),
    '5': ('straight KING SIZE', 2),
    '6': ('script Super Kings', 2),
    '7': ('script Speed Kings', 2),
    '8': ('straight MODELS OF YESTERYEAR', 2),
    '9': ('italic MODELS OF YESTERYEAR', 2),
    'y': ('italic DINKY', 2),
    'x': ('Burger King', 2),
    'z': ('elephant', 2),
}
BaseLogo = BaseLogoEnum('BaseLogo', base_logo_data)


class AttrInfo(enum.Enum):

    DESCRIPTION = ('de', 'text_description', 'format_description', 'Description', 'De', 128)
    BODY = ('bo', 'text_body', 'format_body', 'Body', 'Bo', 256)
    BASE = ('ba', 'text_base', 'format_base', 'Base', 'Ba', 128)
    INTERIOR = ('in', 'text_interior', 'format_interior', 'Interior', 'In', 128)
    WINDOWS = ('wi', 'text_windows', 'format_windows', 'Windows', 'Wi', 128)
    WHEELS = ('wh', 'text_wheels', 'format_wheels', 'Wheels', 'Wh', 128)
    TEXT = ('bt', 'text_text', 'format_text', 'Base Text', 'BT', 128)
    WITH = ('wt', 'text_with', 'format_with', 'With', 'W/', 128, True)

    def __new__(cls, value, field, fmt, title, short, length, optional=False):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.field = field
        obj.fmt = fmt
        obj.title = title
        obj.short = short
        obj.length = length  # of the text_ field
        obj.optional = optional
        return obj

    def __init__(self, value, field, fmt, title, short, length, optional=False):
        pass

    @classmethod
    def format_attributes(cls):
        return [x.fmt for x in cls]  # original excluse bt

    @classmethod
    def text_attrs(cls):
        return {x.value: x.field for x in cls}

    @classmethod
    def text_fmts(cls):
        return {x.value: x.fmt for x in cls}

    @classmethod
    def text_titles(cls):
        return {x.value: x.title for x in cls}

    @classmethod
    def text_short_titles(cls):
        return {x.value: x.short for x in cls}


# things that don't make good enums

page_format_types = [
    'biblio',
    'boxart',
    'calendar',
    'compare',
    'lineup',
    'links',
    'makes',
    'manno',
    'matrix',
    'others',
    'package',
    'packs',
    'php',
    'playset',
    'pub',
    'python',
    'sets',
    'single',
]

lineup_types = [
    ("man", "Main line models"),
    ("series", "Series"),
    ("ks", "Larger Scale Models"),
    ("acc", "Accessories and Sky Busters"),
    ("yy", "Yesteryears and Matchbox Collectibles"),
    ("pack", "Packs and Gift Sets"),
    ("bld", "Buildings"),
    ("pub", "Publications"),
]

desc_attributes = ['description', 'base', 'body', 'interior', 'wheels', 'windows', 'with', 'text']

packsize = {'2': '2', '3': '3', '4': '4', '5': '5', '8': '8', 't': '10', 'w': '20'}

casting_arts = {
    'Rolamatics': 'c_rola-matics',
    'Choppers': 'c_choppers',
    'Real Talkin': 'c_realtalkin',
    'D.A.R.E.': 'c_dare',
    'Caterpillar': 'c_caterpillar',
    'Auto Steer': 'c_autosteer',
    'Collectibles': 'c_collectibles',
    'Jurassic Park': 'c_jurassic_park',
    'Jurassic World': 'c_jurassic_world',
    'Originals': 'c_originals',
    'Premieres': 'c_premiere',
    'Color Changers': 'c_colorchangers',
    'Convoy': 'c_convoy',
    'Moving Parts': 'c_movingparts',
    'Collectors Series': 'c_mcoll',
    'Speed Kings': 'c_speed-kings',
    'Mattel Creations': 'c_mattelcreations',
    'SuperGT': 'c_supergt',
    'Super Kings': 'c_super-kings',
    'Sky Busters': 'c_skybusters',
    'White Rose': 'c_white_rose',
    "Hitch 'n Haul": 'c_hnh',
}

model_adds = [
    # prefix, title, separator, columns
    ["b_", "Sample Base", "<p>", 1],
    ["d_", "Detail", " ", 1],
    ["i_", "Interior", "<p>", 1],
    ["p_", "Prototype or Preproduction Model", "<p>", 1],
    ["r_", "Real Vehicle Example", "<p>", 1],
    ["a_", "Customization", "<p>", 1],
    ["f_", "Advertisement", "<p>", 1],
    ["e_", "Error Model", "<p>", 1],
    ["w_", "<hr>", "<p>", 1],
]

var_adds = [
    ["b_", "Base", "<p>", 1],
    ["d_", "Detail", " ", 1],
    ["i_", "Interior", "<p>", 1],
]

var_types = ['c', '1', '2', 'f', 'p']

var_type_names = {
    'c': 'Core',
    '1': 'C1',
    '2': 'C2',
    'f': 'F',
    'p': '2P',
}

ATTRIBUTE_BASE = 1
ATTRIBUTE_BODY = 2
ATTRIBUTE_INTERIOR = 3
ATTRIBUTE_WINDOWS = 4

code2_cats = set(['ASAP', 'C2', 'CCI', 'CQ', 'NC', 'WR', 'YF'])

components = {
    'wheels': {'h': 'hub', 'r': 'rim', 's': 'spoke', 't': 'tire', '_': '', 'F': 'front', 'R': 'rear'},
    'deco': {'b': 'body', 'c': 'cab', 'h': 'hood', 'r': 'roof', 's': 'side', 'w': 'wing', '_': ','},
}

repo_exts = ['cgi', 'css', 'dat', 'html', 'js', 'md', 'php', 'py']

# -------- regular expressions -----------------------------------------

mack_id_re = re.compile(r'(?P<p>\D*)(?P<n>\d*)(?P<l>\D*)')
starting_digits_re = re.compile(r'\d*')
paren_re = re.compile(r'\s*\(.*?\)\s*')
num_paren_re = re.compile(r'\((?P<n>\d*)\)')
angle_re = re.compile(r'''<.*?>''', re.M | re.S)
multi_spaces_re = re.compile(r'\s\s*')
commit_date_re = re.compile(r'Date:\s*(?P<d>... ... \d+ \d+:\d+:\d+ \d+)')
commit_re = re.compile(r'\ncommit ', re.M)
illegal_form_re = re.compile('[^-A-Za-z0-9_ ]+')
sql_fieldwidth_re = re.compile(r'\w+\((?P<w>\d+)\)')
year_re = re.compile(r"^(?P<y>\d{4})")
id_breakdown_re = re.compile(r"^(?P<s>[a-zA-Z]+)(?P<n>\d+)(?P<v>[a-zA-Z]*)$")
bracket_re = re.compile(r"\[(?P<s>[-a-zA-Z0-9,]+)\]")
d_re = re.compile(r'%\d*d')
referral_re = re.compile(r'http(s)?:\/\/(www\.|beta\.|alpha\.)?bamca\.org')
href_re = re.compile(r'''<a href=".*?">''')

# ----------------------------------------------------------------------


def correct_region(region, year):
    if year < 1971:
        region = 'W'
    elif region == 'D':
        if year not in (1999, 2000, 2001):
            region = 'R'
    elif region == 'B':
        if year not in (2000, 2001):
            region = 'R'
    elif region == 'A':
        if year >= 2002:  # is this correct?
            region = 'U'
        elif year not in (1981, 1987, 1991, 1992, 1993, 1997, 2000, 2001):
            region = 'R'
    elif region == 'L':
        if year < 2008 or year > 2011:
            region = 'R'
    elif region == 'J':
        if year < 1977 or year > 1992:
            region = 'R'
    elif region not in ['R', 'U']:
        region = ''
    return region


def get_mack_number(cid):
    id_m = mack_id_re.match(cid)
    if id_m:
        if id_m.group('p') == 'SF':
            return ('MB', int(id_m.group('n')), id_m.group('l'))
        if id_m.group('p') == 'RW':
            return ('', int(id_m.group('n')), id_m.group('l'))
    return (None, None, None)


def normalize_var_id(mod, var_id):  # targeted for removal
    if var_id[0].isdigit():
        while var_id and var_id[0] == '0':
            var_id = var_id[1:]
        digs = starting_digits_re.match(var_id).end()
        var_id = '0' * (mod.get('casting.variation_digits', mod.get('variation_digits', 2)) - digs) + var_id
    return var_id


def bamcamark(year=9999):
    if year <= 1969:
        return 'bamca-1.gif'
    if year <= 1974:
        return 'bamca-2.gif'
    if year <= 2000:
        return 'bamca-3.gif'
    if year <= 2005:
        return 'bamca-4.gif'
    if year <= 2011:
        return 'bamca-5.gif'
    if year <= 2018:
        return 'bamca-6.gif'
    return 'bamca-5.gif'


def find_vs_variations(ents, sec_id, ran_id):
    # given a list of ents with "vs.sec_id" and "vs.ran_id", give back the relevant ones
    if sec_id and ran_id:
        if mods := [x for x in ents if x.vs.sec_id == sec_id and x.vs.ran_id == ran_id]:
            return mods
    if sec_id:
        if mods := [x for x in ents if x.vs.sec_id == sec_id]:
            return mods
    if mods := [x for x in ents if x.vs.sec_id == '']:
        return mods
    return [x for x in ents if x.section_id == sec_id and str(x.range_id) == ran_id]


def fix_path(path):
    path = path[2:] if path.startswith('./') else path[1:] if path.startswith('/') else path
    path = path[:-1] if path.endswith('/') else path
    return path


def pic_dir(lib_dir):
    lib_dir = fix_path(lib_dir)
    return (
        lib_dir if lib_dir.startswith('pic') else
        config.ImgDir[config.LibDir(lib_dir).name] if lib_dir.startswith('lib') and lib_dir in config.LibDir else
        '')


def lib_dir(pic_dir):
    pic_dir = fix_path(pic_dir)
    img_dir = config.ImgDir(pic_dir).name if pic_dir.startswith('pic') and config.ImgDir.has_value(pic_dir) else None
    return pic_dir if pic_dir.startswith('lib') else config.LibDir[img_dir] if img_dir else ''
