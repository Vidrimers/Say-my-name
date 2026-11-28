"""Target language options per translation model."""

# NLLB / M2M100 — common subset (code, label)
WIDE = [
    ("en", "English"),
    ("ru", "Русский"),
    ("uk", "Українська"),
    ("de", "Deutsch"),
    ("fr", "Français"),
    ("es", "Español"),
    ("it", "Italiano"),
    ("pt", "Português"),
    ("pl", "Polski"),
    ("tr", "Türkçe"),
    ("nl", "Nederlands"),
    ("sv", "Svenska"),
    ("da", "Dansk"),
    ("no", "Norsk"),
    ("fi", "Suomi"),
    ("el", "Ελληνικά"),
    ("cs", "Čeština"),
    ("ro", "Română"),
    ("hu", "Magyar"),
    ("uk", "Українська"),
    ("ar", "العربية"),
    ("he", "עברית"),
    ("fa", "فارسی"),
    ("hi", "हिन्दी"),
    ("zh", "中文"),
    ("ja", "日本語"),
    ("ko", "한국어"),
    ("vi", "Tiếng Việt"),
    ("id", "Bahasa Indonesia"),
    ("th", "ไทย"),
]

# opus-mt pair models: only their target language
PAIR = {
    "opus-mt-en-ru": [("ru", "Русский")],
    "opus-mt-ru-en": [("en", "English")],
    "opus-mt-mul-en": [("en", "English")],
    "m2m100_418M": WIDE,
    "nllb-200-distilled-600M": WIDE,
    "nllb-200-1.3B": WIDE,
}


ALIASES = {
    "en": "english angl anglais англ",
    "ru": "russian русский",
    "uk": "ukrainian украинский",
    "de": "german deutsch немецкий",
    "fr": "french français французский",
    "es": "spanish español испанский",
    "it": "italian italiano итальянский",
    "pt": "portuguese português португальский",
    "pl": "polish polski польский",
    "tr": "turkish türkçe турецкий",
    "nl": "dutch nederlands нидерландский",
    "sv": "swedish svenska шведский",
    "da": "danish dansk датский",
    "no": "norwegian norsk норвежский",
    "fi": "finnish suomi финский",
    "el": "greek ελληνικά греческий",
    "cs": "czech čeština чешский",
    "ro": "romanian română румынский",
    "hu": "hungarian magyar венгерский",
    "ar": "arabic العربية арабский",
    "he": "hebrew עברית иврит",
    "fa": "persian farsi فارسی персидский",
    "hi": "hindi हिन्दी хинди",
    "zh": "chinese zhongwen 中文 китайский",
    "ja": "japanese 日本語 японский",
    "ko": "korean 한국어 корейский",
    "vi": "vietnamese tiếng việt вьетнамский",
    "id": "indonesian bahasa indonesia индонезийский",
    "th": "thai ไทย тайский",
}


def _fold(s: str) -> str:
    """Lowercase + strip accents so 'turkce' matches 'Türkçe'."""
    import unicodedata

    s = s.lower()
    for a, b in (("ß", "ss"), ("æ", "ae"), ("œ", "oe")):
        s = s.replace(a, b)
    nk = unicodedata.normalize("NFKD", s)
    return "".join(c for c in nk if not unicodedata.combining(c))


def search_text(code: str, label: str) -> str:
    return _fold(f"{label} {code} {ALIASES.get(code, '')}")


NLLB_CODES = {
    "en": "eng_Latn",
    "ru": "rus_Cyrl",
    "uk": "ukr_Cyrl",
    "de": "deu_Latn",
    "fr": "fra_Latn",
    "es": "spa_Latn",
    "it": "ita_Latn",
    "pt": "por_Latn",
    "pl": "pol_Latn",
    "tr": "tur_Latn",
    "nl": "nld_Latn",
    "sv": "swe_Latn",
    "da": "dan_Latn",
    "no": "nob_Latn",
    "fi": "fin_Latn",
    "el": "ell_Grek",
    "cs": "ces_Latn",
    "ro": "ron_Latn",
    "hu": "hun_Latn",
    "ar": "arb_Arab",
    "he": "heb_Hebr",
    "fa": "fas_Arab",
    "hi": "hin_Deva",
    "zh": "zho_Hans",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "vi": "vie_Latn",
    "id": "ind_Latn",
    "th": "tha_Thai",
}

M2M_CODES = {
    "en": "en", "ru": "ru", "uk": "uk", "de": "de", "fr": "fr",
    "es": "es", "it": "it", "pt": "pt", "pl": "pl", "tr": "tr",
    "nl": "nl", "sv": "sv", "da": "da", "no": "no", "fi": "fi",
    "el": "el", "cs": "cs", "ro": "ro", "hu": "hu", "ar": "ar",
    "he": "he", "fa": "fa", "hi": "hi", "zh": "zh", "ja": "ja",
    "ko": "ko", "vi": "vi", "id": "id", "th": "th",
}


def nllb_code(short: str) -> str:
    return NLLB_CODES.get(short, "eng_Latn")


def m2m_code(short: str) -> str:
    return M2M_CODES.get(short, "en")


def label_for(code: str, default: str = "") -> str:
    for c, l in WIDE:
        if c == code:
            return l
    return default or code


def languages_for(model_id: str) -> list:
    """Dedup labels, keep order."""
    seen = set()
    out = []
    for code, label in PAIR.get(model_id, WIDE):
        if code in seen:
            continue
        seen.add(code)
        out.append((code, label))
    return out
