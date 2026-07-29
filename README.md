# 🌐 Live-Service Game Infrastructure & Product Analytics

**A data-driven decision framework for a small game studio answering two very different questions from two unrelated data sources: which product features to prioritize, and which 1-2 server regions to host in.**

Combines **RAWG** game-catalogue metadata with **RIPE Atlas** real internet-latency measurements — ending in a working Streamlit tool a studio could actually use to pick server regions.

---

## The Two Questions

**1. What kind of games in this catalogue actually get rated highly?**
**2. Given a studio can only afford 1-2 server regions, which ones cover the most players globally?**

Both are answered from real measured data, not assumptions — and both come with an honest "the obvious answer isn't quite right" finding.

## Pipeline

```mermaid
flowchart LR
    A[RAWG API<br/>400 games] --> C[Clean + engineer features]
    B[RIPE Atlas<br/>3,945 probe×region pings] --> D[Aggregate latency by region/country]
    C --> E[K-Means clustering +<br/>Random Forest / Logistic Regression]
    D --> F[Region coverage search<br/>across every combination]
    E --> G[Product priorities]
    F --> G
    G --> H[Streamlit decision tool]
```

### 1. Product side — 400 RAWG games clustered and modeled

- **Clustering:** K-Means on rating, playtime, platform count, genre count, and popularity signals. Tested k=2 through k=7 by silhouette score — **k=2 won clearly** (silhouette 0.261 vs. 0.18-0.20 for higher k). DBSCAN found no real density structure to exploit; hierarchical clustering converged on the same two groups.
- **Predicting high-rated games (rating > 4.0):** compared plain Logistic Regression against a grid-searched Random Forest (5-fold CV, tuned over `n_estimators`/`max_depth`/`min_samples_leaf`/`class_weight`).

  | Model | 5-fold CV AUC |
  |---|---|
  | **Logistic Regression (baseline)** | **0.809** |
  | Random Forest (tuned) | 0.787 |

  **The plain logistic regression beat the tuned random forest.** On a held-out test set the forest scored 0.735 AUC with reasonable precision on "not-high" games (0.89) but weak recall on the minority "high" class (0.56) — a genuinely honest result rather than a "our model wins" narrative.
- Top genre by average rating: **Puzzle (3.77)**.

### 2. Infrastructure side — 3,945 real latency measurements

- Joined raw RIPE Atlas ping results to probe metadata across **994 probes in 107 countries**, aggregated to median round-trip time per candidate region (EU-West/Frankfurt, NA-East/Ashburn, Asia-SE/Singapore, SA-East/São Paulo).
- Exhaustively searched every 1, 2, and 3-region combination for coverage under a 100ms "playable" threshold.

  | Regions | Best combination | Countries covered (<100ms) |
  |---|---|---|
  | 1 | EU-West | 50.8% |
  | 2 | **Asia-SE + EU-West** | **69.5%** |

  Frankfurt alone reaches half the world's markets acceptably — but the second-best single addition isn't the "obvious" second European or American hub, it's Singapore, because it picks up the whole underserved Asian market a Western-only pair would miss.

### 3. The demo — an actual decision tool, not just a chart

`tools/app.py` is a working Streamlit app: pick a server budget (1-3 regions) → see the recommended region combination, coverage %, and a world map colored by latency tier (green ≤60ms, orange ≤100ms, red uncovered) — reading live from the processed measurement data, nothing simulated.

![Region coverage map](figures/fig6_region_coverage_map.png)
![Feature importance](figures/fig5_feature_importance.png)

---

## Tech Stack

| Layer | Tools |
|---|---|
| Ingestion | `requests`, RAWG API, RIPE Atlas API |
| Analysis | pandas, NumPy, scikit-learn (KMeans, RandomForest, LogisticRegression, GridSearchCV) |
| Visualization | Matplotlib, Seaborn |
| Demo | Streamlit, Plotly (choropleth map) |

## Project Structure

```
Live-Service-Game-Infra-Analytics/
├── notebooks/
│   ├── data_fetching.ipynb          # RAWG + RIPE Atlas ingestion → data/raw/
│   └── analysis_and_modeling.ipynb  # cleaning, clustering, classification, region-coverage search
├── tools/app.py                      # Streamlit server-placement decision tool
├── config/config.yaml                # API filters (keys blanked out — see Setup)
├── data/raw/                         # Raw RAWG + RIPE Atlas CSVs
├── data/processed/                   # Cluster profiles, region scores, coverage tables
├── figures/                          # 6 exported charts
└── requirements.txt
```

## Running It

```bash
pip install -r requirements.txt
```
1. Get a free RAWG key at https://rawg.io/apidocs and paste it into `config/config.yaml`. (A RIPE Atlas key is only needed if you want to create new measurements — reading the public anchoring data used here needs none.)
2. Run `notebooks/data_fetching.ipynb` top-to-bottom → writes to `data/raw/`.
3. Run `notebooks/analysis_and_modeling.ipynb` → clustering, models, region search, figures.
4. Launch the demo:
   ```bash
   streamlit run tools/app.py
   ```

The processed data is already included, so the app and notebook 2 can also just be explored directly without re-fetching anything.

## Known Limitations

- The classification target (`rating > 4.0`) is a fairly coarse binary split of a small (400-game) catalogue — the weak minority-class recall on "high-rated" games reflects a real class-imbalance and sample-size constraint, not a modeling bug.
- RIPE Atlas anchors are a proxy for game-server locations, not actual game-hosting infrastructure — real cloud regions (AWS/GCP/Azure) would shift the exact RTT numbers, though the regional pattern should hold.

---

## Author

Built by [Saurabh Mastud](https://github.com/SaurabhMastud).
