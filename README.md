# PS5 vs Xbox Series X|S, 2020–2025

Data science course final project: a technical report that asks what three independent public data
sources can (and cannot) tell us about the PlayStation 5 and Xbox Series X|S ecosystems.

**Main deliverable:** `notebooks/ps5_vs_xbox_report.ipynb`

## Data (all in `data/raw/`)
| File | Source | Link |
|---|---|---|
| `virtwave-playstation-statistics.csv` | Virtwave, compiled from Sony disclosures | https://www.virtwave.com/industry-news/playstation-statistics |
| `virtwave-xbox-statistics.csv` | Virtwave, compiled from Microsoft SEC filings / IR | https://www.virtwave.com/industry-news/xbox-statistics |
| `xbox_playstation_games_dataset.csv` | Kaggle: aliimranqadri/xbox-playstation-games-dataset | https://www.kaggle.com/datasets/aliimranqadri/xbox-playstation-games-dataset/data?select=xbox_playstation_games_dataset.csv |

## Research questions
1. PS5 shipment trend, seasonality and comparison with the PS4
2. Do Xbox hardware revenue growth and PS5 shipment growth move together?
3. Services/revenue growth: Sony Game & Network Services vs Xbox
4. Exclusive games, subscriptions and the drivers of game sales

## Project layout
```
data/raw/       original CSV files
notebooks/      the report
src/            code
```
