# MarketPulse · Market News Intelligence

Filtering Indonesian market news and reading its sentiment with classic machine learning and IndoBERT.
Portfolio project, DQLab Machine Learning Bootcamp, Batch 26 · Dahya

**Live dashboard:** https://marketpulse-dahya.streamlit.app

## The problem

Thousands of Indonesian news articles appear every day, but investors only need the few that move the market.
MarketPulse is a three-stage pipeline:

1. **Stage 1 · Market news filter**: is this article market news? (TF-IDF + Logistic Regression, test F1 0.905, recall 0.91 at threshold 0.40)
2. **Stage 2 · Sentiment**: is that market news positive, neutral or negative for investors? (TF-IDF + finance word list with phrase rules + Logistic Regression, macro F1 0.598 vs 0.511 for keyword rules)
3. **Stage 3 · Market map**: what is the market news about, and which stocks are at the centre? (K-Means finds 8 topics without labels; a stock co-mention network with PageRank)

Frozen IndoBERT features were compared with TF-IDF and performed about the same (test F1 0.893 vs 0.905) at a much higher cost.

**Real case:** on 7,878 articles the models never saw (second crawl, 1–4 Aug 2026) the filter scores F1 0.861 with URL labels (0.94 outside Detik). A blind human check of the 124 Detik disagreements found the model right in 81 and the URL label in 43; with those labels corrected F1 is 0.926 (upper estimate). Five other models score the same with URL labels, so the drop comes from the labels, not the model.

## Repository contents

| Path | What it is |
|---|---|
| `data/data_full.xlsx` | 5,000 crawled news articles from five Indonesian portals (training crawl) |
| `data/data_full_published_new.xlsx` | Second crawl, 16,351 rows (not in the repo: 15 MB; put it here to re-run notebook 05) |
| `data/sentiment_labels_300.xlsx` | 300 market headlines labeled positive / neutral / negative |
| `notebooks/01_market_news_filter.ipynb` | Stage 1: EDA, cleaning, URL labels, TF-IDF vs IndoBERT, 6 models, threshold, per-outlet check |
| `notebooks/02_sentiment_analysis_and_dashboard_assets.ipynb` | Stage 2: sentiment models vs keyword rules, phrase rules, fixed 80/20 test; exports dashboard assets |
| `notebooks/03_indobert_sentiment.ipynb` | IndoBERT vs the Hybrid sentiment model on the 300 headlines (run locally: needs `torch` and `transformers`) |
| `notebooks/04_market_map_topics_and_network.ipynb` | Stage 3: K-Means topics (elbow, silhouette, stability) and the stock network (PageRank, Louvain) |
| `notebooks/05_real_case_unseen_data.ipynb` | Real case: 7,878 unseen articles from a second crawl (1–4 Aug 2026). Stage 1 scored on new data (F1 0.861), Stage 2 and Stage 3 applied without retraining. Needs `data/data_full_published_new.xlsx` locally |
| `data/hard_cases.xlsx` | Tricky headlines (e.g. 'laba melemah', 'rekor terburuk') to test which model understands context |
| `dashboard/app.py` | Streamlit dashboard in four groups: Overview (Overview, Workflow) · Training (Data Source, EDA, Model Results, Tools) · Real case (Unseen Data, New-Data Check, Market Map, Stock Profile) · Try it (Test News). Test News accepts a news link or pasted text; hover the (i) icons to see what each chart means; switch light / dark mode in the sidebar |
| `dashboard/text_utils.py` | Shared cleaning functions used by the notebooks and the dashboard |
| `dashboard/market_map.py` | Shared topic clustering and stock network functions (notebook 04 and the dashboard) |
| `dashboard/assets/` | Article texts, sentiment labels, real examples and results; the dashboard reads the saved answers (predictions.csv.gz) for a fast start and trains its models only when Test News needs them |
| `data/review_detik_124.xlsx` | Label-quality check: the 124 Detik articles where the URL label and the model disagree on the unseen data, labeled by hand (used in notebook 05) |
| `presentation/MarketPulse_Presentasi_ID.pptx` / `.pdf` | 20-slide presentation in Indonesian with speaker notes (about 9 minutes); the PDF embeds the fonts |
| `presentation/MarketPulse_Penjelasan_Lengkap.docx` | Full explanation in Indonesian: data, T1, T2, T3 step by step with examples, likely questions and answers, glossary |

## Run the dashboard locally

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

On Windows with Smart App Control, newly installed packages can be blocked; use the Anaconda `base` environment
(`conda install streamlit plotly`) or the online version instead.

## Deploy on Streamlit Community Cloud

Repository: this repo · Branch: `main` · Main file path: `dashboard/app.py` · Python version: 3.12 (Advanced settings).
