# Validation report

The kit’s public dev pack awarded **100/100 points**. Both the final fit and nested leave-one-snapshot-out (LOSO) validation passed 12/12 practice weeks at 0.4 and 11/12 at 0.6. The final fit used all 12 weeks. Feature design also used this public set, so the hidden weeks remain the independent test.

## Practice evidence

The reference outcomes confirm 68 breakouts among 2,325 eligible games in 3,608 records. At most 53 of those breakouts can fit in the 12 shortlists. Each row below covers three weeks. Drift is the slope of log daily visits, expressed in hundredths per day. The raw column fits platform-wide daily totals. The established column takes the median slope of games at least 70 days old.

| Week kind | Breakouts / eligible | Rate | Raw drift range | Established drift range |
|---|---:|---:|---:|---:|
| Empty | 0 / 600 | 0% | −0.34 to +0.34 | −2.23 to −1.92 |
| Quiet | 7 / 598 | 1.17% | +1.75 to +2.45 | −0.94 to −0.52 |
| Normal | 16 / 527 | 3.04% | +1.74 to +4.02 | +0.05 to +0.39 |
| Viral | 45 / 600 | 7.50% | +3.69 to +6.91 | +2.58 to +2.78 |

The following single-feature rankings always take ten eligible games per week, breaking ties by id. Drift is constant within each week and serves as a week-level predictor.

| Ranking signal | Breakouts caught | Mean score |
|---|---:|---:|
| Lifetime visits, equivalently smallest gap to 100k | 5 | 0.0460 |
| Last-day visits | 11 | 0.0639 |
| Latest three active days’ mean | 6 | 0.0354 |
| That mean divided by visits needed | 5 | 0.0322 |
| That mean divided by full 14-day mean | 8 | 0.0883 |
| Youngest release | 8 | 0.0883 |
| Favorites per visit | 6 | 0.0450 |
| Session minutes | 4 | 0.0308 |
| Log slope, recency weights with four-day half-life | 7 | 0.0728 |
| Median three-day log slope | 24 | 0.2066 |
| Shrunk full-history log slope | 14 | 0.1177 |
| Mean active-day visits divided by peak | 7 | 0.0819 |

The median three-day slope checks whether growth persists across multiple overlapping intervals. The last-day and lifetime baselines each passed 1/12 at 0.2 and 0/12 at 0.4 or 0.6.

## Forecast and fit

**Game histories.** Remove pre-release zeros and regress `log(1 + daily visits)` on day. With centered time sum of squares S, shrink the slope by S/(S+3) and estimate the start and end levels around the mean. Scatter about the original line measures spike severity. The demand feature subtracts `log((100000 − visits) / 30)` from the estimated log end level. Favorites share and session minutes enter as normalized average quality and as their difference. Separate fits handle 1–4 and 5–14 observed days. Missing ids or visit totals and histories with no positive visits produce no candidate. Names, creators and dates never enter the model.

**Week probability.** Combine established drift with the lower empirical 95th percentile of shrunk slopes among eligible 10–60-day-old games with at least ten observations and log scatter ≤0.25. The fitted centers (drift, upper growth) in empty, quiet, normal and viral order are (−0.02074, 0.04266), (−0.00727, 0.09846), (0.00235, 0.14647) and (0.02655, 0.21995). Equal class priors and pooled within-kind standard deviations (0.001680, 0.011376) give weights proportional to exp(−squared standardized distance / 2). For sparse snapshots the fallback drift is 0 and upper growth is 0.15. In the public data, the three-per-kind constraint resolves the four-breakout week as normal.

**Game probability.** The regression target asks whether the observed next-month gain covers the remaining visits needed. The full fit also queries that same realized gain at seven multiples of the required gain, exp(s) for s from −1.5 to 1.5 in steps of 0.5. Only the demand feature and label change. Each query receives weight exp(−|s|). L-BFGS minimizes summed logistic loss plus half the squared non-intercept coefficients. This uses outcomes from near misses as well as breakouts. At inference s is zero. The sigmoid estimate times the probability of a nonempty week gives each eligible game’s ranking probability.

The shipped coefficients, including intercepts, follow the feature order in `probability()` in [main.py](main.py).

| Fit | Coefficients |
|---|---|
| Launch | −0.24859, 1.56687, 1.45532, 1.67766, −0.69316, −1.16721, 1.30486, −0.53754, −0.16526, −1.11103 |
| Longer history | −0.67676, 1.89622, 1.40290, 0.85703, 0.19449, −0.90238, 0.92237, 0.82236, −2.24928, −3.62163, −0.22749, 1.64306, −0.98204, 0.29099, −0.58603 |

**Shortlist.** Return an empty list when the largest probability is below **0.163609**. Otherwise sum the probabilities and round down. The lower bound is the rounded probability-weighted minimum for each week kind (0, 2, 4, 10), with at least one pick after the confidence gate. Appending a pick below a known breakout count cannot dilute the score. Cap the list at ten and break probability ties by ascending id.

**Selection.** Each outer fold trained on 11 snapshots. Inner folds held out one of those 11 to choose among direct labels and two outcome-augmentation ranges (±0.8 and ±1.5), with bounded and unbounded trend/quality interactions for the augmented fits. Inner predictions also set the empty threshold halfway between the largest empty-week and smallest active-week top probability. The size grid blended the probability sum with the expected week-kind midpoint at weights 0, 0.25, 0.5, 0.75 and 1, using floor or nearest-integer rounding. Selection maximized passes across all three bars, then mean score, then lower Brier loss. The final all-practice selection chose bounded trends, wide augmentation, zero midpoint weight and floor. Ex1 took no part in fitting or selection.

## Scores

The kit checker scored both columns. Picks and hits describe the shipped program.

| Snapshot | Breakouts | Picks | Hits | LOSO | Shipped |
|---|---:|---:|---:|---:|---:|
| ex1 | 1 | 1 | 1 | — | 1.0000 |
| p01 | 2 | 2 | 1 | 0.6131 | 0.6131 |
| p02 | 2 | 2 | 1 | 0.6131 | 0.6131 |
| p03 | 3 | 2 | 2 | 0.7654 | 0.7654 |
| p04 | 5 | 4 | 3 | 0.6548 | 0.6548 |
| p05 | 4 | 4 | 3 | 0.6992 | 0.8048 |
| p06 | 7 | 5 | 3 | 0.5187 | 0.5307 |
| p07 | 15 | 10 | 9 | 0.7163 | 0.7799 |
| p08 | 14 | 10 | 9 | 0.9266 | 0.9337 |
| p09 | 16 | 10 | 8 | 0.7952 | 0.8166 |
| p10 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| p11 | 0 | 0 | 0 | 1.0000 | 1.0000 |
| p12 | 0 | 0 | 0 | 1.0000 | 1.0000 |

Mean practice score was **0.7752 LOSO** and **0.7927 shipped**. At bars 0.2 / 0.4 / 0.6 both passed **9 / 9 / 8** of nine breakout weeks, plus three empty weeks at score 1. On p06, three of the seven breakouts appeared in the five picks. The kit also describes games whose rise begins after observation. Across held-out weeks the mean per-week Brier loss was 0.01591, versus 0.02858 for the training folds’ eligible-game base rates.

## Reproduce the grade

For competition I/O, run `python3 main.py` with one file at `/input/<id>.in` and a writable `/output`. The program writes `/output/<id>.out`. The target runtime is Python 3.13. Run the Docker grade from the kit directory.

```sh
node cli/makefun.mjs grade-local --kit . --bot ../repo --driver docker
```

Here the CLI verified 52 files, then stopped at `git init: spawnSync git EPERM`. The VM also lacked the Docker executable. The direct grade used Python 3.12.3 and Node 24.22.1, with a fresh interpreter per case. Run the following from the kit to reproduce the direct grade.

```sh
set -eu
bot=$(cd ../repo && pwd)
work=$(mktemp -d)
mkdir "$work/input" "$work/output"
for input in examples/input/*.in; do
    file=${input##*/}
    id=${file%.in}
    cp "$input" "$work/input/$file"
    MAKEFUN_INPUT_DIR="$work/input" MAKEFUN_OUTPUT_DIR="$work/output" \
        timeout 2s python3 "$bot/main.py" </dev/null
    node examples/reference/checker/pack/main.ts "$input" \
        "examples/reference/$id.out" "$work/output/$id.out"
    rm "$work/input/$file"
done
MAKEFUN_REFERENCE_DIR="$PWD/examples/reference" MAKEFUN_OUTPUT_DIR="$work/output" \
    MAKEFUN_SCORES_DIR="$work/scores" node program/scorer/main.ts
cat "$work/scores/scores.json"
```

Two complete runs with different hash seeds produced 13 byte-identical answers. Each parsed as UTF-8 JSON, held at most ten distinct eligible ids and passed the checker. Reversing input order preserved all 13 answers. A clean copy containing only `main.py` and input/output directories reproduced the whole set with the default absolute paths mapped to those two directories by a local filesystem test adapter. Separate checks covered missing fields, zero histories, release padding, tied scores, the 25,000 boundary and a renamed seven-day example.

On the final regrade, wall time across 26 fresh Python processes, including startup and file I/O, was 57 ms median and 64 ms maximum. A separate 340-game case (p01 extended by three records) took 58 ms median and 79 ms maximum over ten starts. The house scorer awarded 13/13 passes and 100/100 points on the direct outputs.
