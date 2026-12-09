# Hype vs. Reality: Do YouTube Trailers Predict Netflix Show Success?

Final project for BA777 Business Analytics Toolbox, Boston University MSBA, Fall 2026 (Team A07).

Netflix's marketing team has to decide early which new seasons get a bigger promotional push, and the YouTube trailer is one of the first signals it has. We tested whether trailer hype predicts how a season performs on Netflix, using 1,799 TV seasons that reached the Netflix Top 10 between July 2021 and November 2026, 943 of which we matched to a trailer.

## Contributors

- Omar Tawfik
- Susan Huang
- Ingrid Felix Goncalves
- Teddy Tessel
- Vanshika Gupta

## What we found

- **Hype sizes the first month.** The most-hyped seasons average 22.0M views in their first four weeks, against 3.5M for the least-hyped.
- **Hype does not guarantee a hit.** The overall correlation between trailer views per day and first-month views is 0.11, and 23.5% of the most-hyped seasons leave the Top 10 after one week.
- **The week 1 rank is the better signal.** Seasons that debut in the top 3 stay 4.91 weeks on average, against 2.41 for those that debut at #4–10.
- **Language changes what success looks like.** Non-English seasons last longer (3.35 vs 2.89 weeks) but reach fewer countries (32.9 vs 43.2).

## Links

- **Notebook:** [`A07-Hype-Vs-Reality-Do-YouTube-Trailers-Predict-Netflix-Show-Success.ipynb`](A07-Hype-Vs-Reality-Do-YouTube-Trailers-Predict-Netflix-Show-Success.ipynb). If GitHub cannot render it, open it in [nbviewer](https://nbviewer.org/github/otawfik/hype-vs-reality-netflix-trailers/blob/main/A07-Hype-Vs-Reality-Do-YouTube-Trailers-Predict-Netflix-Show-Success.ipynb).
- **Website:** https://a07-hype-vs-reality.vercel.app
- **Dashboard:** published on the class Tableau Cloud site (BU sign-in required). Screenshots of both pages are in section 5 of the notebook.

## What is in this repository

| Path | What it is |
|---|---|
| `A07-Hype-Vs-Reality-…ipynb` | The final notebook: data cleaning, ten questions answered in BigQuery SQL, dashboard, conclusions |
| `docs/A07-Hype-vs-Reality-ERD.png` | Entity relationship diagram of the 8 clean tables |
| `scripts/` | Python scripts that collected the raw data and loaded it into BigQuery |
| `docs/DATA_COLLECTION.md` | How to run the collection scripts, with sources and licenses |
| `docs/DATA_INVENTORY.md` | Inventory of the raw files |

## Data sources

- [YouTube Data API v3](https://developers.google.com/youtube/v3): uploads from 15 official Netflix channels, pulled 2026-11-05
- [Netflix Top 10](https://www.netflix.com/tudum/top10): weekly global and country lists
- [IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/): ratings and genres
- [UN M49](https://unstats.un.org/unsd/methodology/m49/overview/): country to region lookup

No raw data is stored in this repository. Student project, not affiliated with or endorsed by Netflix, YouTube or IMDb.
