LANGUAGE_MAP = {
    # English variants
    "eng": "eng",
    "en": "eng",
    "english": "eng",
    "en-us": "eng",
    "en-gb": "eng",
    
    # Spanish
    "spa": "spa",
    "es": "spa",
    "spanish": "spa",
    "es-es": "spa",
    "es-mx": "spa",
    
    # French
    "fra": "fra",
    "fre": "fra",  # Alternative code
    "fr": "fra",
    "french": "fra",
    "fr-fr": "fra",
    "fr-ca": "fra",
    
    # German
    "deu": "deu",
    "ger": "deu",
    "de": "deu",
    "german": "deu",
    "de-de": "deu",
    
    # Italian
    "ita": "ita",
    "it": "ita",
    "italian": "ita",
    "it-it": "ita",
    
    # Portuguese
    "por": "por",
    "pt": "por",
    "portuguese": "por",
    "pt-pt": "por",
    "pt-br": "por",
    
    # Russian
    "rus": "rus",
    "ru": "rus",
    "russian": "rus",
    "ru-ru": "rus",
    
    # Arabic
    "ara": "ara",
    "ar": "ara",
    "arabic": "ara",
    "ar-sa": "ara",
    "ar-eg": "ara",
    
    # Chinese
    "zho": "zho",
    "chi": "zho",
    "zh": "zho",
    "chinese": "zho",
    "zh-cn": "zho",  # Simplified
    "zh-tw": "zho",  # Traditional
    
    # Japanese
    "jpn": "jpn",
    "ja": "jpn",
    "japanese": "jpn",
    "ja-jp": "jpn",
    
    # Korean
    "kor": "kor",
    "ko": "kor",
    "korean": "kor",
    "ko-kr": "kor",
    
    # Hindi
    "hin": "hin",
    "hi": "hin",
    "hindi": "hin",
    "hi-in": "hin",
    
    # Dutch
    "nld": "nld",
    "dut": "nld",
    "nl": "nld",
    "dutch": "nld",
    "nl-nl": "nld",
    
    # Turkish
    "tur": "tur",
    "tr": "tur",
    "turkish": "tur",
    "tr-tr": "tur",
    
    # Polish
    "pol": "pol",
    "pl": "pol",
    "polish": "pol",
    "pl-pl": "pol",
    
    # Swedish
    "swe": "swe",
    "sv": "swe",
    "swedish": "swe",
    "sv-se": "swe",
    
    # Greek
    "ell": "ell",
    "gre": "ell",
    "el": "ell",
    "greek": "ell",
    "el-gr": "ell",
    
    # Hebrew
    "heb": "heb",
    "he": "heb",
    "iw": "heb",  # Older code
    "hebrew": "heb",
    "he-il": "heb",
    
    # Thai
    "tha": "tha",
    "th": "tha",
    "thai": "tha",
    "th-th": "tha",
    
    # Vietnamese
    "vie": "vie",
    "vi": "vie",
    "vietnamese": "vie",
    "vi-vn": "vie",
    
    # Indonesian
    "ind": "ind",
    "id": "ind",
    "indonesian": "ind",
    "id-id": "ind",
    
    # Undefined/Unknown
    "und": None,
    "unknown": None,
    "": None,
    None: None,
}

def map_language(lang_code):
    if not lang_code:
        return None
    normalized = str(lang_code).strip().lower()
    return LANGUAGE_MAP.get(normalized, normalized)


# Create a separate mapping for display names
LANG_DISPLAY_NAMES = {
    "eng": "English",
    "spa": "Spanish",
    "fra": "French",
    "deu": "German",
    "ita": "Italian",
    "por": "Portuguese",
    "rus": "Russian",
    "ara": "Arabic",
    "jpn": "Japanese",
    "kor": "Korean",
    "zho": "Chinese",
    "hin": "Hindi",
    "nld": "Dutch",
    "tur": "Turkish",
    "pol": "Polish",
    "swe": "Swedish",
    "ell": "Greek",
    "heb": "Hebrew",
    "tha": "Thai",
    "vie": "Vietnamese",
    "ind": "Indonesian",
}

