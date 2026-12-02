"""Shared text-processing helpers for the Market News Intelligence project.

The same functions are used in the notebooks (training) and in the Streamlit
dashboard (prediction), so a new article is always cleaned exactly like the
training data.
"""
import re

import numpy as np
from scipy import sparse
from sklearn.base import BaseEstimator, TransformerMixin

# ---------------------------------------------------------------- outlets & labels
OUTLETS = ["antaranews", "detik", "cnbcindonesia", "kontan", "bisnis"]

POSITIVE_DOMAINS = {
    "market.bisnis.com", "finansial.bisnis.com", "ekonomi.bisnis.com",
    "investasi.kontan.co.id", "keuangan.kontan.co.id", "finansial.kontan.co.id", "industri.kontan.co.id",
    "finance.detik.com",
}
POSITIVE_SECTIONS = {
    "www.cnbcindonesia.com/market", "www.cnbcindonesia.com/research", "www.cnbcindonesia.com/syariah",
}
NEGATIVE_DOMAINS = {
    "sport.detik.com", "hot.detik.com", "wolipop.detik.com", "food.detik.com", "travel.detik.com",
    "health.detik.com", "oto.detik.com", "inet.detik.com", "rekomendit.detik.com", "fyb.detik.com",
    "news.detik.com", "bola.bisnis.com", "sportsetup.kontan.co.id", "lifestyle.kontan.co.id",
    "lifestyle.bisnis.com", "otomotif.antaranews.com",
}
NEGATIVE_SECTIONS = {
    "www.cnbcindonesia.com/lifestyle",
    *[f"www.detik.com/{s}" for s in ["edu", "pop", "hikmah", "jatim", "jabar", "bali", "sumut",
                                       "sulsel", "jateng", "sumbagsel", "kalimantan", "jogja"]],
}


def outlet_of(domain):
    """Group a sub-domain (e.g. market.bisnis.com) into its news outlet (bisnis)."""
    for name in OUTLETS:
        if isinstance(domain, str) and name in domain:
            return name
    return "other"


def label_from_url(domain, section):
    """1 = market news section, 0 = clearly non-market section, NaN = mixed/unknown section."""
    if domain in POSITIVE_DOMAINS or section in POSITIVE_SECTIONS:
        return 1
    if domain in NEGATIVE_DOMAINS or section in NEGATIVE_SECTIONS:
        return 0
    return np.nan


# ---------------------------------------------------------------- cleaning
BOILERPLATE_LINE = re.compile(
    r"^\s*(baca juga|cek berita|sumber\s*:|pewarta\s*:|editor\s*:|penerjemah\s*:|copyright|"
    r"dilarang keras|disclaimer|simak|advertisement|scroll to|foto bisnis|video\s*:)",
    flags=re.IGNORECASE,
)
OUTLET_RE = re.compile("|".join([
    r"bisnis\.com,?\s*[A-Z ]*\s*[—–-]",
    r"KONTAN\.CO\.ID\s*-\s*([A-Z ]+\.)?",
    r"\s-\s*ANTARA News[A-Za-z ]*$",
    r"\(ANTARA\)\s*-",
    r"CNBC Indonesia",
    r"\bdetik\w*\b",
    r"\bantara(news)?\b",
    r"\bkontan\b", r"\bbisnis\.com\b",
]), flags=re.IGNORECASE)


def clean_text(text):
    """Remove images, links, boilerplate lines and outlet signatures."""
    text = str(text)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    lines = [ln for ln in text.split("\n") if not BOILERPLATE_LINE.match(ln)]
    text = " ".join(lines)
    text = re.sub(r"\(\w{2,4}/\w{2,4}\)", " ", text)
    text = OUTLET_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


STOPWORDS_ID = set('''
yang dan di ke dari pada untuk dengan dalam ini itu adalah juga tidak akan sebagai oleh karena
atau ada telah sudah bisa dapat lebih para kata ia mereka kami kita saya anda tersebut secara
hingga saat bahwa jika namun serta agar seperti antara setelah sebelum masih belum baru hanya
harus pun lagi bagi tak tetap maupun sejak yakni yaitu menjadi merupakan dia nya tahun hari
rabu selasa senin kamis jumat sabtu minggu jakarta juli agustus wib tim pihak ujar ujarnya
katanya mengatakan menurut kepada terhadap atas tentang sangat banyak beberapa sejumlah
'''.split())


def normalise_for_tfidf(text):
    """Lowercase, keep letters only and drop common Indonesian stopwords."""
    text = re.sub(r"[^a-z\s]", " ", str(text).lower())
    return " ".join(t for t in text.split() if len(t) > 2 and t not in STOPWORDS_ID)


def market_text(title, content):
    """Text used by the market news filter: cleaned title + cleaned body."""
    return normalise_for_tfidf(clean_text(title) + ". " + clean_text(content))


def lead_paragraph(content, max_chars=400):
    """First two real paragraphs of an article (what was read during sentiment labeling)."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", str(content))
    t = re.sub(r"https?://\S+", " ", t)
    lines = [ln for ln in t.split("\n")
             if not re.match(r"^\s*(sumber\s*:|baca juga|editor|foto bisnis)", ln, re.I) and len(ln.split()) > 6]
    t = " ".join(lines[:2])
    t = re.sub(r"bisnis\.com,?\s*[A-Z ]*\s*[—–-]|KONTAN\.CO\.ID\s*-\s*([A-Z ]+\.)?|^[A-Z][a-zA-Z ]{2,25}\s-\s", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:max_chars]


def sentiment_text(title, lead):
    """Text used by the sentiment model: headline | lead paragraph, lowercase, letters only.
    The '|' separator is ignored by TF-IDF but lets the word list look at the headline on its own."""
    clean = lambda x: re.sub(r"[^a-z\s]", " ", str(x).lower())
    return clean(title) + " | " + clean(lead)


# ---------------------------------------------------------------- financial lexicon
POS_WORDS = ("naik menguat penguatan melonjak meroket melesat laba untung cuan rekor tumbuh pertumbuhan "
             "positif surplus ekspansi membaik solid optimis optimistis dividen rebound bertahan "
             "menghijau terkerek akumulasi buy").split()
NEG_WORDS = ("turun melemah pelemahan anjlok merosot rugi koreksi tertekan negatif defisit ambles ambruk "
             "terjun ancam ancaman khawatir kekhawatiran penurunan krisis tekanan memerah frontier gagal "
             "sell bangkrut pailit tunggakan terburuk terendah terpuruk terlemah").split()
POS_RE = re.compile(r"\b(" + "|".join(POS_WORDS) + r"|net buy)\b")
NEG_RE = re.compile(r"\b(" + "|".join(NEG_WORDS) + r"|net sell)\b")


def rule_sentiment(title, lead):
    """Keyword-rule baseline: count positive vs negative finance words (title counts double)."""
    t, ld = str(title).lower(), str(lead).lower()
    if re.search(r"rugi (berkurang|menyusut|turun)|inflasi (turun|melandai)", t):
        return "positive"
    score = 2 * (len(POS_RE.findall(t)) - len(NEG_RE.findall(t))) + (len(POS_RE.findall(ld)) - len(NEG_RE.findall(ld)))
    return "positive" if score > 0 else "negative" if score < 0 else "neutral"


# ---------------------------------------------------------------- phrase rules
# Single words can mislead: 'laba' looks positive even in 'laba bersih melemah', 'rekor' even in 'rekor terburuk'.
# These phrases are matched first; a matched phrase counts PHRASE_WEIGHT times and its words are not counted again.
GOOD_THING = r"(laba|pendapatan|penjualan|kinerja|keuntungan|ekspor|cadangan devisa|produksi|permintaan)"
BAD_THING = r"(rugi|kerugian|defisit|inflasi|pengangguran|utang|beban|kredit macet)"
DOWN = r"(turun|menurun|melemah|anjlok|merosot|tergerus|menyusut|berkurang|ambles|terkoreksi|terpangkas|susut)"
UP = r"(naik|meningkat|melonjak|membengkak|melambung|bertambah)"
NEG_PHRASES = [re.compile(p) for p in [
    rf"\b{GOOD_THING}\b(?:\s+\w+){{0,4}}?\s+{DOWN}\b",              # laba bersih ... melemah
    rf"\b(penurunan|pelemahan|koreksi|kontraksi)\s+{GOOD_THING}\b",     # penurunan laba
    rf"\brekor\s+(terburuk|terendah|terlemah)\b",                       # rekor terburuk
    rf"\b{BAD_THING}\b(?:\s+\w+){{0,3}}?\s+{UP}\b",                 # rugi ... membengkak
    rf"\b(kenaikan|peningkatan|lonjakan)\s+{BAD_THING}\b"]]            # kenaikan utang
POS_PHRASES = [re.compile(p) for p in [
    rf"\b{BAD_THING}\b(?:\s+\w+){{0,3}}?\s+{DOWN}\b",               # rugi ... menyusut
    rf"\b(penurunan|pemangkasan)\s+({BAD_THING[1:-1]}|suku bunga)\b"]]  # penurunan suku bunga
PHRASE_WEIGHT = 2


def find_phrases(text):
    """Return the matched phrases as (phrase, 'positive'/'negative'); negative phrases are checked first."""
    t, found = str(text).lower(), []
    for rx, label in [(r, "negative") for r in NEG_PHRASES] + [(r, "positive") for r in POS_PHRASES]:
        for m in rx.finditer(t):
            found.append((m.group(0), label))
        t = rx.sub(" ", t)
    return found


def lexicon_counts(text, phrases=True):
    """Number of positive and negative finance signals in a text (phrases first, then single words)."""
    t, p_ph, n_ph = str(text).lower(), 0, 0
    if phrases:
        for rx in NEG_PHRASES:
            t, k = rx.subn(" ", t); n_ph += k
        for rx in POS_PHRASES:
            t, k = rx.subn(" ", t); p_ph += k
    return len(POS_RE.findall(t)) + PHRASE_WEIGHT * p_ph, len(NEG_RE.findall(t)) + PHRASE_WEIGHT * n_ph


class LexiconFeatures(BaseEstimator, TransformerMixin):
    """Adds 8 domain-knowledge features from the finance word list:
    whole text: positive signals, negative signals, difference, 'more positive?', 'more negative?';
    headline only: positive signals, negative signals, difference (the headline carries the main news).
    With phrases=True (default) the phrase rules above are applied before the single words are counted."""

    def __init__(self, phrases=True):
        self.phrases = phrases

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        rows = []
        for t in X:
            t = str(t)
            p, n = lexicon_counts(t.replace("|", " "), self.phrases)
            hp, hn = lexicon_counts(t.split("|")[0], self.phrases)
            rows.append([p, n, p - n, int(p > n), int(n > p), hp, hn, hp - hn])
        return sparse.csr_matrix(np.array(rows, dtype=float))

    def get_feature_names_out(self, input_features=None):
        return np.array(["lex_pos_count", "lex_neg_count", "lex_balance", "lex_more_pos", "lex_more_neg",
                         "lex_head_pos", "lex_head_neg", "lex_head_balance"])


# ---------------------------------------------------------------- stock codes
NOT_TICKERS = {"IHSG", "MSCI", "BUMN", "LPS", "BPJS", "IDX", "KSEI", "BUMD", "APBN", "UMKM", "PPATK", "ASEAN"}
TICKER_RE = re.compile(r"Tbk\.?\s*\(([A-Z]{4})\)")   # e.g. 'PT Aneka Tambang Tbk. (ANTM)'


def extract_tickers(text):
    """Stock codes written after a listed company name, e.g. '... Tbk. (ANTM)'."""
    return sorted({t for t in TICKER_RE.findall(str(text)) if t not in NOT_TICKERS})


# ---------------------------------------------------------------- read an article from a link (Test News page)
BODY_SELECTORS = [
    ".detail__body-text",                   # detik
    ".detail-text", ".detail_text",         # cnbcindonesia
    ".wrap__article-detail-content", ".post-content",  # antaranews
    ".detailsContent",                      # bisnis
    ".tmpt-desk-kon", ".ctn",               # kontan
    ".read__content",                       # kompas
    "[itemprop='articleBody']", "article",  # generic news sites
]
JUNK_LINE = re.compile(r"^(baca juga|advertisement|scroll to continue|simak (juga|video)|lihat juga|editor\s*:|"
                       r"\(\w{2,4}/\w{2,4}\)$|dapatkan update|ikuti (kami|berita))", re.I)
BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
}


def _paragraphs(node):
    ps = [p.get_text(" ", strip=True) for p in node.find_all("p")]
    if sum(len(p) for p in ps) < 200:  # some sites put text directly in the container
        ps = [t.strip() for t in node.get_text("\n").split("\n")]
    return [p for p in ps if len(p) > 30 and not JUNK_LINE.search(p)]


def parse_article_html(html):
    """Return (headline, body text) from the HTML of a news article page."""
    from bs4 import BeautifulSoup
    try:
        soup = BeautifulSoup(html, "lxml")          # much faster on big pages (lxml comes with Anaconda)
    except Exception:
        soup = BeautifulSoup(html, "html.parser")
    og = soup.find("meta", attrs={"property": "og:title"})
    if og and og.get("content"):
        title = og["content"]
    elif soup.h1:
        title = soup.h1.get_text(" ", strip=True)
    else:
        title = soup.title.get_text(strip=True) if soup.title else ""
    title = re.sub(r"\s[-|–]\s*(ANTARA News|detikFinance|detikNews|CNBC Indonesia|Bisnis\.com|Kontan).*$", "", title).strip()
    title = re.sub(r"\s[-|–]\s*[\w.]+\.(com|co\.id|id|net)\s*$", "", title, flags=re.I).strip()  # e.g. ' - Tribunjateng.com'
    for tag in soup(["script", "style", "noscript", "iframe", "figure", "figcaption", "aside", "form", "table", "nav", "footer"]):
        tag.decompose()
    body = []
    # one fast pass over the page instead of a slow CSS search per selector
    classes = [sel[1:] for sel in BODY_SELECTORS if sel.startswith(".")]
    candidates = sorted(soup.find_all(class_=lambda c: c in classes) if classes else [],
                        key=lambda n: min(classes.index(c) for c in n.get("class", []) if c in classes))
    candidates += [n for n in [soup.find(attrs={"itemprop": "articleBody"}), soup.find("article")] if n is not None]
    for node in candidates:
        body = _paragraphs(node)
        if sum(len(p) for p in body) > 200:
            break
    if sum(len(p) for p in body) <= 200:  # fallback: the block with the most paragraph text
        best = max(soup.find_all(["div", "section", "main"]) or [soup],
                   key=lambda n: sum(len(p.get_text()) for p in n.find_all("p", recursive=False)), default=soup)
        body = _paragraphs(best)
    return title, "\n\n".join(dict.fromkeys(body))


def fetch_article(url, timeout=15, max_bytes=4_000_000):
    """Download a news article and return (headline, body text).

    Protected against slow or very large pages: the download stops after `timeout` seconds (even if the site keeps
    sending data very slowly) or after `max_bytes` bytes. Raises an error if the site blocks the request."""
    import threading
    import time
    import requests
    url = url.strip()
    if not re.match(r"^https?://", url):
        url = "https://" + url
    resp = requests.get(url, headers=BROWSER_HEADERS, timeout=(6, 8), stream=True)
    resp.raise_for_status()
    ctype = resp.headers.get("Content-Type", "").lower()
    if ctype and "html" not in ctype:
        resp.close()
        raise ValueError(f"the link is not a web page ({ctype.split(';')[0]})")
    chunks, start = [], time.time()

    def download():
        size = 0
        try:
            for chunk in resp.iter_content(chunk_size=64 * 1024):
                chunks.append(chunk)
                size += len(chunk)
                if size >= max_bytes:
                    break
        except Exception:
            pass                                    # connection closed by the time limit below
    worker = threading.Thread(target=download, daemon=True)
    worker.start()
    worker.join(timeout)
    if worker.is_alive():                           # still downloading: cut the connection so the reader stops
        try:
            import socket
            resp.raw._connection.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass                                    # if that is not possible, the background reader is simply left behind
        worker.join(1)
    if not worker.is_alive():
        resp.close()
    if not chunks:
        raise TimeoutError(f"the site was too slow (no article after {timeout} seconds)")
    enc = resp.encoding if resp.encoding and resp.encoding.lower() not in ("iso-8859-1", "latin-1") else "utf-8"
    raw = b"".join(chunks)
    m = re.search(rb'<meta[^>]+charset=["\']?([A-Za-z0-9_-]+)', raw[:4096], re.I)   # charset written in the page itself
    if m:
        enc = m.group(1).decode("ascii", "ignore") or enc
    try:
        html = raw.decode(enc, errors="replace")
    except LookupError:
        html = raw.decode("utf-8", errors="replace")
    return parse_article_html(html)
