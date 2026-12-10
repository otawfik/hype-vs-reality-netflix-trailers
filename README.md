# Hype vs. Reality: Do YouTube Trailers Predict Netflix Show Success?

[![Hype vs. Reality website](docs/images/website-home.png)](https://a07-hype-vs-reality.vercel.app)

**[Open the website](https://a07-hype-vs-reality.vercel.app)** · **[Read the notebook](https://nbviewer.org/github/otawfik/hype-vs-reality-netflix-trailers/blob/main/A07-Hype-Vs-Reality-Do-YouTube-Trailers-Predict-Netflix-Show-Success.ipynb)** · **[See the dashboard](https://public.tableau.com/app/profile/vanshika.gupta2804/viz/A07HypevsRealityDoesTrailerHypePredictNetflixSuccess/1Doeshypepredictsuccess)**

Final project for BA777 Business Analytics Toolbox, Boston University MSBA, Fall 2026 (Team A07).

## The question

Netflix's marketing team has to decide early which new seasons get a bigger promotional push. The YouTube trailer is one of the first signals it has. We asked: **does a trailer that gets a lot of views mean the show will do well on Netflix?**

To answer it, we took the 1,799 TV seasons that reached the Netflix global Top 10 between July 2021 and November 2026 and matched 943 of them to a trailer from Netflix's own YouTube channels.

## The short answer

**Partly.** A loud trailer goes with a bigger first month, but it says almost nothing about how long a show lasts.

Each dot below is one season. If trailer hype predicted results, the dots would form a line. They form a cloud, and the correlation is 0.11.

![Scatter plot of trailer views per day against first-month Netflix views, correlation 0.11](docs/images/hype-vs-views-scatter.png)

Grouping the seasons by hype shows both sides of the answer. Average first-month views rise with hype (left), yet almost 1 in 4 of the most-hyped seasons still leaves the Top 10 after a single week (right).

![Bar charts: average first-month views and share gone after one week, by hype group](docs/images/hype-groups.png)

## What we found

| Finding | The numbers |
|---|---|
| **Hype sizes the first month** | The most-hyped seasons average 22.0M views in their first four weeks, against 3.5M for the least-hyped. |
| **Hype does not guarantee a hit** | The correlation between trailer views per day and first-month views is 0.11, and 23.5% of the most-hyped seasons leave the Top 10 after one week. |
| **The week 1 rank is the better signal** | Seasons that debut in the top 3 stay 4.91 weeks on average, against 2.41 for those that debut at #4–10. |
| **Language changes what success looks like** | Non-English seasons last longer (3.35 vs 2.89 weeks) but reach fewer countries (32.9 vs 43.2). |

**What a marketing manager should do with this:** use the trailer to plan the opening, then check the week 1 rank before spending more.

## How we measured it

- **Hype** is trailer views per day: a trailer's YouTube views divided by the days since it was posted. Total views would favor old trailers that have had years to collect them. When a season has several trailers, we use the one with the most views per day.
- **Success** is measured three ways from the Netflix Top 10: views in the first four weeks (audience), weeks in the global Top 10 (staying power), and the number of countries where the season charted (reach).

## How the project works

```mermaid
flowchart LR
    A[YouTube Data API<br/>22,967 trailers] --> E
    B[Netflix Top 10<br/>weekly lists] --> E
    C[IMDb datasets<br/>ratings and genres] --> E
    D[UN M49<br/>country regions] --> E
    E[Python scripts<br/>collect and load] --> F[(BigQuery<br/>raw tables)]
    F --> G[SQL cleaning<br/>and title matching]
    G --> H[(8 clean tables)]
    H --> I[Notebook<br/>10 questions in SQL]
    H --> J[Tableau dashboard]
    H --> K[Website]
```

The four sources share no common ID, so we cleaned every title the same way and matched trailers to seasons on show name and season number. The clean tables fit together like this:

![Entity relationship diagram of the 8 clean tables](docs/A07-Hype-vs-Reality-ERD.png)

## The website

The [website](https://a07-hype-vs-reality.vercel.app) lets you go from the overall pattern down to a single show. You can search any of the 1,799 seasons, filter the scatter plot by genre, language and year, and use the launch planner to see how past seasons with similar trailer hype performed.

![Launch planner showing how 80 past comedy seasons with high-hype trailers performed](docs/images/launch-planner.png)

## What is in this repository

| Path | What it is |
|---|---|
| [`A07-Hype-Vs-Reality-…ipynb`](A07-Hype-Vs-Reality-Do-YouTube-Trailers-Predict-Netflix-Show-Success.ipynb) | The final notebook: data cleaning, ten questions answered in BigQuery SQL, dashboard, conclusions. If GitHub cannot render it, open it in [nbviewer](https://nbviewer.org/github/otawfik/hype-vs-reality-netflix-trailers/blob/main/A07-Hype-Vs-Reality-Do-YouTube-Trailers-Predict-Netflix-Show-Success.ipynb). |
| [`scripts/`](scripts/) | Python scripts that collected the raw data and loaded it into BigQuery |
| [`docs/DATA_COLLECTION.md`](docs/DATA_COLLECTION.md) | How to run the collection scripts, with sources and licenses |
| [`docs/DATA_INVENTORY.md`](docs/DATA_INVENTORY.md) | Inventory of the raw files |
| [`docs/A07-Hype-vs-Reality-ERD.png`](docs/A07-Hype-vs-Reality-ERD.png) | Entity relationship diagram of the 8 clean tables |

## Limitations

- **Only half the seasons have a trailer match.** The 943 matched seasons are bigger hits than the unmatched ones, so the findings describe heavily promoted shows.
- **YouTube views are a snapshot.** They were counted on the day we pulled the data (2026-11-05), so they include views from after a show came out.
- **Every season here already made the Top 10.** We cannot say anything about shows that never charted.
- **These are patterns, not causes.** We do not claim that trailer hype causes a show to succeed or fail.

## Data sources

- [YouTube Data API v3](https://developers.google.com/youtube/v3): uploads from 15 official Netflix channels, pulled 2026-11-05
- [Netflix Top 10](https://www.netflix.com/tudum/top10): weekly global and country lists
- [IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/): ratings and genres
- [UN M49](https://unstats.un.org/unsd/methodology/m49/overview/): country to region lookup

No raw data is stored in this repository.

## Team

Omar Tawfik · Susan Huang · Ingrid Felix Goncalves · Teddy Tessel · Vanshika Gupta

Student project, not affiliated with or endorsed by Netflix, YouTube or IMDb.
