# Undervisited Radar

A Python forecaster for make.fun’s simulated Roblox snapshots. It ranks games below 25,000 visits by their estimated chance of reaching 100,000 within 30 days.

The model fits a line to each game’s log daily visits and shrinks noisy slopes from short histories. Two logistic regressions combine the remaining visits needed, sustained growth, spike size, favorites share and session length. Platform drift and the growth rates of a week’s fastest smooth growers help identify empty weeks. Summing the game probabilities gives the expected breakout count used to size the shortlist.

| Practice result, 12 snapshots | Mean score | Pass at 0.2 | Pass at 0.4 | Pass at 0.6 |
|---|---:|---:|---:|---:|
| Leave one snapshot out, including policy selection | 0.7752 | 12 | 12 | 11 |
| Final model, kit checker | 0.7927 | 12 | 12 | 11 |

All three empty weeks received empty lists. The seven-day example received exactly `{"ranked":["g114"]}`. The local dev grade was **100/100** across 13 cases. Last-day and lifetime-visit top tens both passed 0/12 at 0.4.

## Run and grade

Run `python3 main.py` with Python 3.13 and an existing writable `/output` directory. The entry reads `/input/<id>.in` and writes `/output/<id>.out` as UTF-8 JSON. It uses only the standard library. For local directories, set `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR`.

Run the grader from the downloaded kit directory.

```sh
node cli/makefun.mjs grade-local --kit . --bot ../repo --driver docker
```

The [validation report](report.md) gives the direct-checker command, fitted parameters and scores for every snapshot.
