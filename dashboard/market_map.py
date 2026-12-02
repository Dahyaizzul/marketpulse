"""Stage 3 · Market map: topic clustering (K-Means) and the stock co-mention network.

The same functions are used in notebook 04 (analysis) and in the dashboard (display),
so both always show the same topics and the same network.
"""
import itertools

import numpy as np
import pandas as pd

RANDOM_STATE = 42
N_TOPICS = 8

# Words from TV-programme blocks (e.g. CNBC 'Squawk Box' videos) that formed a meaningless cluster of their own
TOPIC_NOISE = ("squawk box video program lunch selengkapnya bagikan august berikut simak tayangan cnbc indonesia").split()

# Topic names are given from the strongest words of each cluster (checked by hand in notebook 04)
TOPIC_RULES = [
    (("antam", "gram", "buyback", "emas"), "Gold price (Antam)"),
    (("rupiah", "dolar", "tukar", "uang"), "Rupiah exchange rate"),
    (("laba", "semester", "pendapatan", "perseroan"), "Company earnings"),
    (("ojk", "otoritas", "jasa"), "OJK & financial regulation"),
    (("ihsg", "indeks", "bursa", "poin"), "Stock market today"),
    (("mobil", "kendaraan", "insentif", "giias"), "Autos & EV policy"),
    (("minyak", "inflasi", "pangan", "komoditas"), "Prices & commodities"),
]
DEFAULT_TOPIC = "Government & economy"


def name_topic(words):
    """Name a cluster from its strongest words: the first rule with at least 2 matching words in the top 6."""
    top = set(words[:6])
    for keys, name in TOPIC_RULES:
        if len(top.intersection(keys)) >= 2:
            return name
    return DEFAULT_TOPIC


def topic_vectorizer():
    """TF-IDF -> LSA (100 dimensions) -> length 1. K-Means works much better on this than on raw sparse TF-IDF."""
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import Normalizer
    return make_pipeline(TfidfVectorizer(min_df=3, max_df=0.5, sublinear_tf=True, stop_words=TOPIC_NOISE),
                         TruncatedSVD(100, random_state=RANDOM_STATE), Normalizer(copy=False))


def fit_topics(texts, k=N_TOPICS, seed=RANDOM_STATE):
    """Fit the topic model. Returns (vectorizer, kmeans, top words per cluster, name per cluster)."""
    from sklearn.cluster import KMeans
    texts = list(texts)
    vec = topic_vectorizer()
    Z = vec.fit_transform(texts)
    km = KMeans(k, n_init=10, random_state=seed).fit(Z)
    tfidf = vec[0]
    X = tfidf.transform(texts)
    terms = tfidf.get_feature_names_out()
    words = {c: [terms[i] for i in np.asarray(X[km.labels_ == c].mean(0)).ravel().argsort()[::-1][:10]] for c in range(k)}
    names = {c: name_topic(words[c]) for c in range(k)}
    # two clusters may get the same name: keep it readable by numbering the second one
    seen = {}
    for c in sorted(names, key=lambda c: -(km.labels_ == c).sum()):
        n = names[c]
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[c] = f"{n} ({seen[n]})"
    return vec, km, words, names


def codes_list(tickers):
    """'BBCA, BBRI' -> ['BBCA', 'BBRI']"""
    return [t for t in str(tickers).split(", ") if t]


def co_mention_graph(code_lists):
    """Stocks are nodes; two stocks are linked when they appear in the same article (weight = number of articles)."""
    import networkx as nx
    G = nx.Graph()
    for cs in code_lists:
        cs = sorted(set(cs))
        G.add_nodes_from(cs)
        for a, b in itertools.combinations(cs, 2):
            G.add_edge(a, b, weight=G[a][b]["weight"] + 1 if G.has_edge(a, b) else 1)
    return G


def importance(G):
    """PageRank: a stock is important when it is linked to other important stocks (weighted by co-mentions)."""
    import networkx as nx
    H = G.subgraph([n for n in G if G.degree(n) > 0])
    return pd.Series(nx.pagerank(H, weight="weight")).sort_values(ascending=False)


# ---------------------------------------------------------------- light topic predictor for the dashboard
# The dashboard does not run K-Means itself: it loads the fitted numbers from notebook 04 (topic_model.npz)
# and repeats the same steps with plain numpy: TF-IDF -> LSA -> length 1 -> nearest cluster centre.
def export_topic_model(path, vec, km, names):
    tfidf, svd = vec[0], vec[1]
    vocab = tfidf.get_feature_names_out()
    np.savez_compressed(path, vocab=np.array(vocab, dtype=str), idf=tfidf.idf_.astype(np.float32),
                        components=svd.components_.astype(np.float32), centers=km.cluster_centers_.astype(np.float32),
                        names=np.array([names[c] for c in range(len(names))], dtype=str))


class TopicPredictor:
    def __init__(self, path):
        from sklearn.feature_extraction.text import TfidfVectorizer
        d = np.load(path, allow_pickle=False)
        self.index = {w: i for i, w in enumerate(d["vocab"].tolist())}
        self.idf, self.components, self.centers = d["idf"], d["components"], d["centers"]
        self.names = d["names"].tolist()
        self.analyzer = TfidfVectorizer(stop_words=TOPIC_NOISE).build_analyzer()   # same tokens as in training, no fitting needed

    def vector(self, text):
        x = np.zeros(len(self.idf), dtype=np.float32)
        for tok in self.analyzer(text):
            j = self.index.get(tok)
            if j is not None:
                x[j] += 1
        nz = x > 0
        x[nz] = (1 + np.log(x[nz])) * self.idf[nz]            # sublinear tf x idf
        n = np.linalg.norm(x)
        x = x / n if n else x
        z = self.components @ x                                # LSA
        n = np.linalg.norm(z)
        return z / n if n else z

    def predict(self, text):
        z = self.vector(text)
        return self.names[int(np.argmin(((self.centers - z) ** 2).sum(1)))]
