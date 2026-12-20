#!/usr/local/bin/python
# flake8: noqa

import enum


LOG_ROOT                = '/home/bamca/logs'
SRC_DIR                 = '/src'
INC_DIR                 = '/home/bamca/inc'
CSS_DIR                 = '/styles'

DEFAULT_X_SIZE          = 200
DEFAULT_Y_SIZE          = 120
MAX_MACK_NUMBER         = 125

class DirBase(enum.Enum):
    @property
    def pic_dir(self):
        return self.value.replace('lib', 'pic', 1)

    @property
    def lib_dir(self):
        return self.value.replace('pic', 'lib', 1)

    @property
    def top(self):
        return f'/{self.value}'

    @property
    def rel(self):
        return self.value

    @classmethod
    def get(cls, value, default):
        return cls[value].value if cls.has(value) else default

    @classmethod
    def has_value(cls, value):
        for x in cls:
            if x.value == value:
                return True
        return False

class ImgDir(DirBase):
    ACC                 = ('pic/set/acc', 'Accessories', 'psacc')
    ADD                 = ('pic/man/add', 'Additional model pictures', 'pmadd')
    ADS                 = ('pic/pub/ads', 'Advertising', 'pbads')
    ART                 = ('pic/gfx', 'Art', 'pgfx')
    BLISTER             = ('pic/pub/blister', 'Blister packs', 'pbblis')
    BOOK                = ('pic/pub/book', 'Books (products)', 'pbbook')
    BOX                 = ('pic/pub/box', 'Boxes', 'pbbox')
    CAT                 = ('pic/pub/cat', 'Catalogs', 'pbcat')
    COLL_43             = ('pic/set/mcoll', '1:43 Collectibles', 'psmcoll')
    CONVOY              = ('pic/set/convoy', 'Convoys', 'psconvoy')
    FLAG                = ('pic/flags', '', 'pf')
    GAME                = ('pic/pub/game', 'Games', 'pbgame')
    ICON                = ('pic/icon', 'Icons', 'picon')
    KING                = ('pic/set/king', 'King Size', 'psking')
    LESNEY              = ('pic/set/lesney', 'Lesney', 'psles')
    MAKE                = ('pic/make', 'Makes', 'pmake')
    MAN                 = ('pic/man', 'Model Pictures', 'pman')
    MAN_ICON            = ('pic/man/icon', 'Icons', 'pmicon')
    PACKAGE             = ('pic/pub/pkg', 'Packaging', 'pbpkg')
    PICS                = ('pic/misc', 'Miscellaneous', 'ppics')
    PROD_CODE_2         = ('pic/prod/code2', 'Code 2 Models', 'ppcode2')
    PROD_COLL_64        = ('pic/prod/prcoll', '1:64 Collectibles', 'ppprem')
    PROD_EL_SEG         = ('pic/prod/elseg', 'Mattel El Segundo', 'ppelseg')
    PROD_LRW            = ('pic/prod/lrw', 'Lesney RW', 'pplrw')
    PROD_LSF            = ('pic/prod/lsf', 'Lesney SF', 'pplsf')
    PROD_MT_LAUREL      = ('pic/prod/mtlaurel', 'Mattel Mt. Laurel', 'ppmtl')
    PROD_MWORLD         = ('pic/prod/mworld', 'Mattel Matchbox World', 'ppmworld')
    PROD_ODDS           = ('pic/prod/odds', 'Odd Castings', 'ppodds')
    PROD_PACK           = ('pic/prod/pack', 'Multi Packs', 'pppack')
    PROD_PLAYSET        = ('pic/prod/playset', 'Playsets', 'ppplay')
    PROD_PREMIUM        = ('pic/prod/premium', 'Premium', 'pps')
    PROD_PROMOS         = ('pic/prod/promo', 'Promos', 'pppromo')
    PROD_SERIES         = ('pic/prod/series', 'Series', 'ppseries')
    PROD_TYCO           = ('pic/prod/tyco', 'Tyco', 'pptyco')
    PROD_UNIV           = ('pic/prod/univ', 'Universal', 'ppuniv')
    REF                 = ('pic/pub/ref', 'Books (reference)', 'pbref')
    ROOT                = ('pic', '', '')
    SET_PACK            = ('pic/set/pack', 'Multi Packs (contents)', 'pspack')
    SET_PLAYSET         = ('pic/set/playset', 'Playsets (contents)', 'psplay')
    SKY                 = ('pic/set/sky', 'Sky Busters', 'pssky')
    VAR                 = ('pic/man/var', 'Variations', 'pmvar')

    def __new__(cls, value, text, short):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.text = text
        obj.short = short
        return obj

    def __init__(self, value, text, short):
        pass

    @classmethod
    def get_by_short(cls, short, default):
        for x in cls:
            if x.short == short:
                return x.value
        return default

    @classmethod
    def has(cls, value):
        return value in cls.__members__

    @classmethod
    def get_short(cls, value, default=None):
        for x in cls:     # what we probably want
            if x.value == value:
                return x.short
        return cls[value].short if cls.has(value) else default   # hmmmm maybe?

    @classmethod
    def names(cls):
        return {x.rel: x.text for x in cls}


LibDir = enum.StrEnum("LibDir", {x.name: x.lib_dir for x in ImgDir}, type=DirBase)

# constants for dealing with flags
class Flag(enum.IntFlag):
    MODEL_NOT_MADE              = 0x0001
    MODEL_CODE_2                = 0x0002
    MODEL_NO_VARIATION          = 0x0004
    MODEL_NO_ID                 = 0x0008
    MODEL_ID_INCORRECT          = 0x0008
    MODEL_SHOW_ALL_VARIATIONS   = 0x0010
    MODEL_HIDE_IMAGE            = 0x0020
    MODEL_NO_SPECIFIC_MODEL     = 0x0040
    MODEL_CASTING_REVISED       = 0x0080
    MODEL_VARIATION_VERIFIED    = 0x0080
    MODEL_BASEPLATE_VISIBLE     = 0x0100

    SECTION_HIDDEN              = 0x0001
    SECTION_DEFAULT_IDS         = 0x0002
    SECTION_NO_FIRSTS           = 0x0004
    SECTION_SHOW_IDS            = 0x0008
    SECTION_HIDE_IMAGE          = 0x0010
    SECTION_GROUP_SINGLES       = 0x0020

    ALIAS_PRIMARY               = 0x0002
    MAKE_PRIMARY                = 0x0002
    CASTING_RELATED_SHARED      = 0x0002
    LINEUP_MODEL_MULTI_VARS     = 0x0002
    MATRIX_MODEL_SECONDARY      = 0x0002

    ATTRIBUTE_SPARSE            = 0x0001
    ATTRIBUTE_VISUAL            = 0x0002

    CATEGORY_INDEXED            = 0x0004

    PAGE_INFO_HIDDEN            = 0x0001
    PAGE_INFO_HIDE_TITLE        = 0x0002
    PAGE_INFO_PUBLIC            = 0x0010
    PAGE_INFO_ADMIN_ONLY        = 0x0080

    LINK_LINE_HIDDEN            = 0x0001
    LINK_LINE_RECIPROCAL        = 0x0002
    LINK_LINE_PAYPAL            = 0x0004
    LINK_LINE_INDENTED          = 0x0008
    LINK_LINE_FORMAT_LARGE      = 0x0010
    LINK_LINE_NOT_VERIFIABLE    = 0x0020
    LINK_LINE_ASSOCIABLE        = 0x0040
    LINK_LINE_NEW               = 0x0080
    LINK_LINE_DISABLED          = 0x0100
    LINK_LINE_RAW_HTML          = 0x0200

    PHOTOGRAPHER_PRIVATE        = 0x0002

    BOOK_MAGAZINE               = 0x0010

    ITEM_HIDDEN                 = 0x0001

    USER_BAMCA_MEMBER           = 0x0010
    USER_VERIFIED               = 0x0020
    USER_NEW                    = 0x0080
    USER_PASSWORD_RECOVERY      = 0x0100

LOCKDOWN = 0

# just puttin' this out here for future use
ENV = 'unset'
USER_ID = 0
IS_BETA = False
IS_ALPHA = False
GURU_ID = '__________'
MAIN = 'unset'
