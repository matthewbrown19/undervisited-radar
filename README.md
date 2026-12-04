# Undervisited Radar

This make.fun entry ranks simulated Roblox games with fewer than 25,000 visits by their chance of reaching 100,000 visits within 30 days. Each snapshot gets up to ten picks, most likely first.

## Run

With the competition directories mounted, run `python3 main.py` from this repository. The program reads each `/input/<id>.in` and writes one UTF-8 JSON object to `/output/<id>.out`. It uses only the Python standard library (Python 3.12 or later).

To run the public pack locally, set `KIT` to the unpacked kit directory and run the following from this repository.

```sh
KIT=../u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4-kit
answers=$(mktemp -d)
MAKEFUN_INPUT_DIR="$KIT/examples/input" MAKEFUN_OUTPUT_DIR="$answers" python3 main.py
cat "$answers/ex1.out"
```

The example produces `{"ranked":["g114"]}`. An empty shortlist is encoded as `{"ranked":[]}`.

## How it chooses games

The forecaster fits a line to each game's log daily visits. Short histories get stronger slope shrinkage. Scatter around the line helps distinguish sustained growth from a one-day spike. The median slope of established games and the upper growth rate of younger games indicate whether the week is empty, quiet, normal or viral.

Two logistic regressions cover launches with one to four observed days and games with longer histories. They combine growth, the distance to 100,000 visits, favorites and session length. At prediction time each estimate is multiplied by the probability of a nonempty week. If the best candidate scores below 0.163609, the list is empty. Otherwise the probability sum and the inferred week's minimum determine its length. Equal probabilities are ordered by ascending game ID.

The coefficients are embedded in the program. The fitting procedure, checker scores and byte-for-byte validation are in the [validation report](report.md).
