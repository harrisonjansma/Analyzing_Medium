# Analyzing_Medium

## What is Medium?

<a href="https://medium.com/">Medium</a> is a blogging platform where writers and readers share their ideas. With a strong following in the tech community, it is a place where people can come to learn from professionals and industry experts. I began writing on Medium very recently, inspired to write about data-science and machine learning. For more information, check out my writing <a href="https://medium.com/@harrisonjansma">here.</a>


<a href="https://medium.com/@harrisonjansma">
<img align="center" src="img/mediumhome.JPG" height=300></a>

# This Project
In this project I collected data on 1.4 million unique Medium stories from 95 of the most popular writing subjects. I used this data to answer the following questions.
1. What do I need to know about Medium as a writer and as a reader? ([source](Medium_EDA.ipynb))
2. Who are the top Data-Science writers on Medium? ([source](Medium_Author_Leaderboard.ipynb))
3. How can Medium writer's measure the performance of their stories? How can they compare their performance to that of similar writers? ([source](Medium_EDA.ipynb))

After I answered these questions I wrote a story detailing my findings in Medium's largest tech publication, freeCodeCamp. The full article can be found <a href="https://www.freecodecamp.org/news/how-i-analyzed-a-million-medium-articles-to-learn-how-many-claps-great-stories-get-d688cf92759f/">here.</a> I then published the full data-set for public use by the Medium community. All 1.4 million data points are freely available on <a href="https://www.kaggle.com/datasets/harrisonjansma/medium-stories">Kaggle</a>.

This repository is a collection of everything I found while analyzing the Medium data. For a list of key findings look in the next section. 

> **2026 refresh note:** the notebooks in this repo have been updated so they run on
> modern Python (pandas 2.x / numpy 2.x / matplotlib 3.x / seaborn 0.13), and now include
> a few extra "engagement over time" charts. The raw scraped CSVs are **not** part of this
> repo, so `generate_sample_data.py` creates a clearly-labelled *synthetic* dataset with
> the same schema and roughly the same statistical shape. Run it before the notebooks.

# How to run in 2026

```bash
# 1. create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. generate sample data (synthetic stand-in for the scraped archive files)
python generate_sample_data.py

# 3. run the notebooks from top to bottom
jupyter notebook Data_cleaning.ipynb
# then Medium_EDA.ipynb, Medium_EDA_expanded.ipynb, Medium_Author_Leaderboard.ipynb
```

- `Data_cleaning.ipynb` reads `TAG_SCRAPES/*.csv` and produces `Medium_Clean.csv`.
- `Medium_EDA.ipynb` and `Medium_EDA_expanded.ipynb` read `Medium_Clean.csv`.
- `Medium_Author_Leaderboard.ipynb` reads `DS_Clean.csv` (data-science stories only).

To run a notebook non-interactively instead:

```bash
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=python3 Data_cleaning.ipynb
```

If you want the **real** 1.4M-row dataset, download it from
[Kaggle](https://www.kaggle.com/datasets/harrisonjansma/medium-stories), unzip it, and
drop the tag CSV files into `TAG_SCRAPES/` before running the cleaning notebook.


# New for 2026: Engagement over Time

The 2026 refresh adds three time-series charts (produced by the last cells of
`Medium_EDA_expanded.ipynb` from the sample data):

## 8. Median claps per month: engagement builds over the first year of the clap metric.
<img align="center" src="img/trends_2026.png" height=400>

<br>

## 9. Median reading time holds steady around 3 minutes through the year.
<img align="center" src="img/reads_2026.png" height=400>

<br>

## 10. Weekend stories earn slightly more claps than weekday postings.
<img align="center" src="img/weekday_2026.png" height=400>

<br>

# My Findings
<br>

## 1. Most Stories on Medium receive very little reader engagement.
<img align="center" src="img/res1.png" height=400>
<br>

## 2. Stories are shorter in length. (2-3 Minutes)
<img align="center" src="img/res2.png" height=400>

<br>

## 3. Most authors only wrote one story, and a quarter were published in a publication.
<img align="center" src="img/res4.png" height=400><img align="center" src="img/res3.png" height=400>

<br>

## 4. The top 1% of stories received more than two thousand claps.
<img align="center" src="img/res8.png" height=400>

<br>

## 5. Authors can compare their stories to the top 1% of stories in their writing-topic.
<img align="center" src="img/res7.png" height=400>

<br>

## 6. The most-clapped stories on freeCodeCamp far outrank other, larger, publications.
<img align="center" src="img/res6.png" height=400>

<br>

## 7. [Here](Medium_Author_Leaderboard.ipynb) are the top 100 most-clapped data-science writers on Medium of the last year. 
<img align="center" src="img/res9.PNG" height=400>