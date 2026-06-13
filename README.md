# 🍽️ Restaurant Recommendation System

A rule-based recommendation engine that suggests restaurants based on user preferences.
built on a **cleaned** Zomato dataset.

## How it works

The inference engine checks each restaurant against your preferences one rule at a time: cuisine match 
rating threshold
online ordering
table booking
area
budget

Restaurants that pass every rule are returned, sorted by rating along with an explanation of *why* each one matched.

## Data used

The raw Zomato dataset is cleaned in `Data Preprocessing/clean_zomato_data.ipynb` for an efficient result fetching.

## Run it

```bash
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000`.

## Technology

Flask · pandas · JS/HTML/CSS

## What did I learn?

Building the filter logic was a good first step toward understanding rule-based reasoning.

## Future?

The next iteration moves this logic into CLIPS, where rules become declarative facts and an inference engine handles matching rather than hand coded if/else chains.
