import random
import rnet

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/137.0.0.0 Safari/537.36"
)

ACCEPT_LANGS = [
    "en-US,en;q=0.9",
    "en-US,en;q=0.9,es;q=0.8",
    "en-US,en;q=0.9,fr;q=0.8",
    "en-US,en;q=0.9,de;q=0.8",
    "en-US,en;q=0.9,pt;q=0.8",
    "en-US,en;q=0.9,ja;q=0.8",
    "en-US,en;q=0.9,zh-CN;q=0.8",
    "en-US,en;q=0.9,it;q=0.8",
    "en-GB,en;q=0.9,en-US;q=0.8",
    "en,en-US;q=0.9",
]

PROFILE_UA_MAP: dict[str, str] = {
    "Chrome137/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
    "Chrome137/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
    "Chrome136/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "Chrome135/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    "Chrome134/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Chrome134/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Chrome133/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",
    "Chrome132/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36",
    "Chrome131/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Chrome131/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Chrome130/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Chrome129/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Chrome128/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Chrome127/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
    "Chrome126/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Chrome124/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Chrome123/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Chrome120/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Chrome120/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Chrome117/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
    "Firefox139/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:139.0) Gecko/20100101 Firefox/139.0",
    "Firefox136/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:136.0) Gecko/20100101 Firefox/136.0",
    "Firefox135/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/135.0",
    "Firefox133/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
    "Firefox128/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Firefox117/Linux": "Mozilla/5.0 (X11; Linux x86_64; rv:117.0) Gecko/20100101 Firefox/117.0",
    "Firefox139/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:139.0) Gecko/20100101 Firefox/139.0",
    "Firefox136/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:136.0) Gecko/20100101 Firefox/136.0",
    "Safari18.5/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Safari/605.1.15",
    "Safari18.3/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.3 Safari/605.1.15",
    "Safari18.2/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
    "Safari18/Mac":   "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",
    "Safari17.5/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Safari17.4.1/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15",
    "Safari17.2.1/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
    "Safari17/Mac":   "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
    "Safari16.5/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Safari/605.1.15",
    "Safari16/Mac":   "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/605.1.15",
    "Safari15.6.1/Mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.6.1 Safari/605.1.15",
    "Edge134/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36 Edg/134.0.0.0",
    "Edge131/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
    "Edge127/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36 Edg/127.0.0.0",
    "Edge122/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0",
    "Opera119/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36 OPR/119.0.0.0",
    "Opera118/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36 OPR/118.0.0.0",
    "Opera117/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36 OPR/117.0.0.0",
    "Opera116/Win": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/116.0.0.0",
}

CHROME_HINTS = [
    {"arch": '"x86"', "bitness": '"64"', "memory": "8",  "viewport": "1920"},
    {"arch": '"x86"', "bitness": '"64"', "memory": "16", "viewport": "2560"},
    {"arch": '"arm"', "bitness": '"64"', "memory": "8",  "viewport": "1440"},
    {"arch": '"x86"', "bitness": '"64"', "memory": "32", "viewport": "1280"},
    {"arch": '"x86"', "bitness": '"64"', "memory": "4",  "viewport": "1366"},
]

ACCEPT_BY_BROWSER: dict[str, str] = {
    "chrome":  "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "firefox": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "safari":  "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "edge":    "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "opera":   "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
}


def get_priority(ver: int) -> str:
    if ver >= 124:
        return "u=4, i"
    return "u=1, i"


CHROME_HEADER_ORDER = [
    "host", "sec-ch-ua", "sec-ch-ua-mobile", "sec-ch-ua-platform",
    "sec-ch-ua-arch", "sec-ch-ua-bitness", "device-memory",
    "upgrade-insecure-requests", "user-agent", "accept", "sec-fetch-site",
    "sec-fetch-mode", "sec-fetch-dest", "sec-fetch-storage-access",
    "referer", "accept-encoding", "accept-language", "cookie", "priority",
]
FIREFOX_HEADER_ORDER = [
    "host", "user-agent", "accept", "accept-language", "accept-encoding",
    "referer", "cookie", "sec-fetch-dest", "sec-fetch-mode", "sec-fetch-site",
    "te",
]
SAFARI_HEADER_ORDER = [
    "host", "accept", "sec-fetch-site", "cookie", "accept-language",
    "sec-fetch-mode", "user-agent", "referer", "sec-fetch-dest",
    "accept-encoding",
]


def _make_chrome(imp, imp_os, label, ver, brand_chunk):
    plat = '"Windows"' if imp_os == rnet.ImpersonateOS.Windows else '"macOS"'
    return {
        "impersonate": imp, "impersonate_os": imp_os,
        "label": label, "browser": "chrome", "ver": ver,
        "ua": PROFILE_UA_MAP.get(label, DEFAULT_USER_AGENT),
        "sec_ch_ua": brand_chunk, "platform": plat,
        "accept_encoding": "gzip, deflate, br, zstd",
        "headers_order": CHROME_HEADER_ORDER,
    }


def _make_edge(imp, imp_os, label, ver, brand_chunk):
    plat = '"Windows"'
    return {
        "impersonate": imp, "impersonate_os": imp_os,
        "label": label, "browser": "edge", "ver": ver,
        "ua": PROFILE_UA_MAP.get(label, DEFAULT_USER_AGENT),
        "sec_ch_ua": brand_chunk, "platform": plat,
        "accept_encoding": "gzip, deflate, br, zstd",
        "headers_order": CHROME_HEADER_ORDER,
    }


def _make_firefox(imp, imp_os, label):
    return {
        "impersonate": imp, "impersonate_os": imp_os,
        "label": label, "browser": "firefox", "ver": 0,
        "ua": PROFILE_UA_MAP.get(label, DEFAULT_USER_AGENT),
        "sec_ch_ua": None, "platform": None,
        "accept_encoding": "gzip, deflate, br",
        "headers_order": FIREFOX_HEADER_ORDER,
    }


def _make_safari(imp, imp_os, label):
    return {
        "impersonate": imp, "impersonate_os": imp_os,
        "label": label, "browser": "safari", "ver": 0,
        "ua": PROFILE_UA_MAP.get(label, DEFAULT_USER_AGENT),
        "sec_ch_ua": None, "platform": None,
        "accept_encoding": "gzip, deflate, br",
        "headers_order": SAFARI_HEADER_ORDER,
    }


def _make_opera(imp, imp_os, label, ver, brand_chunk):
    return {
        "impersonate": imp, "impersonate_os": imp_os,
        "label": label, "browser": "opera", "ver": ver,
        "ua": PROFILE_UA_MAP.get(label, DEFAULT_USER_AGENT),
        "sec_ch_ua": brand_chunk, "platform": '"Windows"',
        "accept_encoding": "gzip, deflate, br, zstd",
        "headers_order": CHROME_HEADER_ORDER,
    }


FINGERPRINT_PROFILES = [
    _make_chrome(rnet.Impersonate.Chrome137, rnet.ImpersonateOS.Windows, "Chrome137/Win", 137,
                 '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"'),
    _make_chrome(rnet.Impersonate.Chrome137, rnet.ImpersonateOS.MacOS, "Chrome137/Mac", 137,
                 '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"'),
    _make_chrome(rnet.Impersonate.Chrome136, rnet.ImpersonateOS.Windows, "Chrome136/Win", 136,
                 '"Chromium";v="136", "Google Chrome";v="136", "Not.A/Brand";v="24"'),
    _make_chrome(rnet.Impersonate.Chrome135, rnet.ImpersonateOS.Windows, "Chrome135/Win", 135,
                 '"Google Chrome";v="135", "Chromium";v="135", "Not-A.Brand";v="24"'),
    _make_chrome(rnet.Impersonate.Chrome134, rnet.ImpersonateOS.Windows, "Chrome134/Win", 134,
                 '"Chromium";v="134", "Not:A-Brand";v="24", "Google Chrome";v="134"'),
    _make_chrome(rnet.Impersonate.Chrome134, rnet.ImpersonateOS.MacOS, "Chrome134/Mac", 134,
                 '"Chromium";v="134", "Not:A-Brand";v="24", "Google Chrome";v="134"'),
    _make_chrome(rnet.Impersonate.Chrome133, rnet.ImpersonateOS.Windows, "Chrome133/Win", 133,
                 '"Not A(Brand";v="99", "Google Chrome";v="133", "Chromium";v="133"'),
    _make_chrome(rnet.Impersonate.Chrome132, rnet.ImpersonateOS.Windows, "Chrome132/Win", 132,
                 '"Not A(Brand";v="99", "Google Chrome";v="132", "Chromium";v="132"'),
    _make_chrome(rnet.Impersonate.Chrome131, rnet.ImpersonateOS.Windows, "Chrome131/Win", 131,
                 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"'),
    _make_chrome(rnet.Impersonate.Chrome131, rnet.ImpersonateOS.MacOS, "Chrome131/Mac", 131,
                 '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"'),
    _make_chrome(rnet.Impersonate.Chrome130, rnet.ImpersonateOS.Windows, "Chrome130/Win", 130,
                 '"Chromium";v="130", "Google Chrome";v="130", "Not?A_Brand";v="99"'),
    _make_chrome(rnet.Impersonate.Chrome129, rnet.ImpersonateOS.Windows, "Chrome129/Win", 129,
                 '"Google Chrome";v="129", "Not=A?Brand";v="8", "Chromium";v="129"'),
    _make_chrome(rnet.Impersonate.Chrome128, rnet.ImpersonateOS.Windows, "Chrome128/Win", 128,
                 '"Chromium";v="128", "Not;A=Brand";v="24", "Google Chrome";v="128"'),
    _make_chrome(rnet.Impersonate.Chrome127, rnet.ImpersonateOS.Windows, "Chrome127/Win", 127,
                 '"Not)A;Brand";v="99", "Google Chrome";v="127", "Chromium";v="127"'),
    _make_chrome(rnet.Impersonate.Chrome126, rnet.ImpersonateOS.Windows, "Chrome126/Win", 126,
                 '"Not/A)Brand";v="8", "Chromium";v="126", "Google Chrome";v="126"'),
    _make_chrome(rnet.Impersonate.Chrome124, rnet.ImpersonateOS.Windows, "Chrome124/Win", 124,
                 '"Chromium";v="124", "Google Chrome";v="124", "Not-A.Brand";v="99"'),
    _make_chrome(rnet.Impersonate.Chrome123, rnet.ImpersonateOS.Windows, "Chrome123/Win", 123,
                 '"Google Chrome";v="123", "Not:A-Brand";v="8", "Chromium";v="123"'),
    _make_chrome(rnet.Impersonate.Chrome120, rnet.ImpersonateOS.Windows, "Chrome120/Win", 120,
                 '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"'),
    _make_chrome(rnet.Impersonate.Chrome120, rnet.ImpersonateOS.MacOS, "Chrome120/Mac", 120,
                 '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"'),
    _make_chrome(rnet.Impersonate.Chrome117, rnet.ImpersonateOS.Windows, "Chrome117/Win", 117,
                 '"Google Chrome";v="117", "Not;A=Brand";v="8", "Chromium";v="117"'),

    _make_firefox(rnet.Impersonate.Firefox139, rnet.ImpersonateOS.Windows, "Firefox139/Win"),
    _make_firefox(rnet.Impersonate.Firefox136, rnet.ImpersonateOS.Windows, "Firefox136/Win"),
    _make_firefox(rnet.Impersonate.Firefox135, rnet.ImpersonateOS.Windows, "Firefox135/Win"),
    _make_firefox(rnet.Impersonate.Firefox133, rnet.ImpersonateOS.Windows, "Firefox133/Win"),
    _make_firefox(rnet.Impersonate.Firefox128, rnet.ImpersonateOS.Windows, "Firefox128/Win"),
    _make_firefox(rnet.Impersonate.Firefox117, rnet.ImpersonateOS.Linux, "Firefox117/Linux"),
    _make_firefox(rnet.Impersonate.Firefox139, rnet.ImpersonateOS.MacOS, "Firefox139/Mac"),
    _make_firefox(rnet.Impersonate.Firefox136, rnet.ImpersonateOS.MacOS, "Firefox136/Mac"),

    _make_safari(rnet.Impersonate.Safari18_5, rnet.ImpersonateOS.MacOS, "Safari18.5/Mac"),
    _make_safari(rnet.Impersonate.Safari18_3, rnet.ImpersonateOS.MacOS, "Safari18.3/Mac"),
    _make_safari(rnet.Impersonate.Safari18_2, rnet.ImpersonateOS.MacOS, "Safari18.2/Mac"),
    _make_safari(rnet.Impersonate.Safari18, rnet.ImpersonateOS.MacOS, "Safari18/Mac"),
    _make_safari(rnet.Impersonate.Safari17_5, rnet.ImpersonateOS.MacOS, "Safari17.5/Mac"),
    _make_safari(rnet.Impersonate.Safari17_4_1, rnet.ImpersonateOS.MacOS, "Safari17.4.1/Mac"),
    _make_safari(rnet.Impersonate.Safari17_2_1, rnet.ImpersonateOS.MacOS, "Safari17.2.1/Mac"),
    _make_safari(rnet.Impersonate.Safari17_0, rnet.ImpersonateOS.MacOS, "Safari17/Mac"),
    _make_safari(rnet.Impersonate.Safari16_5, rnet.ImpersonateOS.MacOS, "Safari16.5/Mac"),
    _make_safari(rnet.Impersonate.Safari16, rnet.ImpersonateOS.MacOS, "Safari16/Mac"),
    _make_safari(rnet.Impersonate.Safari15_6_1, rnet.ImpersonateOS.MacOS, "Safari15.6.1/Mac"),

    _make_edge(rnet.Impersonate.Edge134, rnet.ImpersonateOS.Windows, "Edge134/Win", 134,
               '"Chromium";v="134", "Not:A-Brand";v="24", "Microsoft Edge";v="134"'),
    _make_edge(rnet.Impersonate.Edge131, rnet.ImpersonateOS.Windows, "Edge131/Win", 131,
               '"Microsoft Edge";v="131", "Chromium";v="131", "Not_A Brand";v="24"'),
    _make_edge(rnet.Impersonate.Edge127, rnet.ImpersonateOS.Windows, "Edge127/Win", 127,
               '"Not)A;Brand";v="99", "Microsoft Edge";v="127", "Chromium";v="127"'),
    _make_edge(rnet.Impersonate.Edge122, rnet.ImpersonateOS.Windows, "Edge122/Win", 122,
               '"Chromium";v="122", "Not(A:Brand";v="24", "Microsoft Edge";v="122"'),

    _make_opera(rnet.Impersonate.Opera119, rnet.ImpersonateOS.Windows, "Opera119/Win", 119,
                '"Chromium";v="134", "Not:A-Brand";v="24", "Opera";v="119"'),
    _make_opera(rnet.Impersonate.Opera118, rnet.ImpersonateOS.Windows, "Opera118/Win", 118,
                '"Not A(Brand";v="99", "Opera";v="118", "Chromium";v="133"'),
    _make_opera(rnet.Impersonate.Opera117, rnet.ImpersonateOS.Windows, "Opera117/Win", 117,
                '"Not A(Brand";v="99", "Opera";v="117", "Chromium";v="132"'),
    _make_opera(rnet.Impersonate.Opera116, rnet.ImpersonateOS.Windows, "Opera116/Win", 116,
                '"Google Chrome";v="131", "Chromium";v="131", "Not_A Brand";v="24"'),
]


def pick_fingerprint() -> dict:
    return random.choice(FINGERPRINT_PROFILES)
