# Undervisited Radar validation

The kit's house scorer awarded **100/100 points** across all 13 public snapshots. The mean practice ranking score was **0.7927**. The development grade awards points for passing each case's bar. The 12 practice scores measure the final fit on its training weeks. The separate seven-day example, ex1, was used only for validation.

## Fitting the model

The 12 practice snapshots contained 3,608 games, including 2,325 with fewer than 25,000 visits. For every eligible game, the label computed from its final visit total agreed with the reference breakout list. There were 68 breakouts.

For each game, the program uses at most 14 days since release and trims leading zeros. It regresses `log(1 + daily visits)` on centered day, keeping zero days within the active history. With time sum of squares `S`, the trend estimate is the ordinary slope times `S / (S + 3)`. The fitted end level measures current demand relative to the daily visits needed to reach 100,000 in 30 days. RMS scatter about the unshrunk line measures spikes.

Two snapshot measurements distinguish the four week kinds. Drift is the median ordinary slope among games at least 70 days old with at least seven days of positive counts throughout the window. Upper growth is the lower empirical 95th percentile of shrunk slopes among eligible games aged 10–60 days with at least ten observed days and scatter at most 0.25. Samples below five drift measurements or ten growth measurements use the respective fallback of 0 or 0.15.

Grouping the practice weeks by breakout count gave three of each kind. The three quiet slots were filled by counts of 2, 2 and 3, placing the four-breakout week in the normal group. The fitted centers and shortlist lower bounds follow.

| Week kind | Mean drift | Mean upper growth | Minimum picks after confidence gate |
|---|---:|---:|---:|
| Empty | −0.020737 | 0.042663 | 0 |
| Quiet | −0.007273 | 0.098464 | 2 |
| Normal | 0.002352 | 0.146474 | 4 |
| Viral | 0.026551 | 0.219949 | 10 |

With eight residual degrees of freedom, the pooled within-kind standard deviations were 0.001680 for drift and 0.011376 for upper growth. The four kinds have equal prior weight. Each weight is multiplied by `exp(−d² / 2)`, where `d²` is squared standardized distance to the kind's center, then normalized across kinds.

A fresh fitting script used the kit's final visit totals to construct seven weighted training examples per eligible game. At each log offset `s` from −1.5 to +1.5 in steps of 0.5, it subtracted `s` from log demand and labeled whether the observed 30-day gain covered `(100000 − visits) × exp(s)`. Each example received weight `exp(−|s|)`.

The 296 launches with one to four observed days supplied 2,072 rows. The other 2,029 games supplied 14,203. Both regressions include demand, growth, week conditions, normalized favorites share and session length. The longer-history model also uses scatter and its interaction with positive growth. Starting from zero, SciPy's L-BFGS-B with unrestricted coefficients minimized summed weighted logistic loss plus half the squared non-intercept coefficients. The penalized losses reached 163.253830 for launches and 386.855498 for longer histories. The fitted coefficients are embedded in `main.py`, in feature order. Every coefficient is within 0.00003 of the earlier report.

At prediction time each game's sigmoid estimate at `s = 0` is multiplied by the estimated probability of a nonempty week. If the highest probability is below 0.163609, the program returns an empty list. Otherwise it floors the sum of probabilities, applies the rounded probability-weighted week minimum and takes at least one and at most ten available games. Equal probabilities break by ascending game ID.

## Measured public scores

The kit's `examples/reference/checker/pack/main.ts` scored the answers below. Hits count returned IDs that appear in the reference breakout list. The score also reflects their rank.

| Snapshot | Breakouts | Picks | Hits | Checker score |
|---|---:|---:|---:|---:|
| ex1 | 1 | 1 | 1 | 1.0000 |
| p01 | 2 | 2 | 1 | 0.6131 |
| p02 | 2 | 2 | 1 | 0.6131 |
| p03 | 3 | 2 | 2 | 0.7654 |
| p04 | 5 | 4 | 3 | 0.6548 |
| p05 | 4 | 4 | 3 | 0.8048 |
| p06 | 7 | 5 | 3 | 0.5307 |
| p07 | 15 | 10 | 9 | 0.7799 |
| p08 | 14 | 10 | 9 | 0.9337 |
| p09 | 16 | 10 | 8 | 0.8166 |
| p10 | 0 | 0 | 0 | 1.0000 |
| p11 | 0 | 0 | 0 | 1.0000 |
| p12 | 0 | 0 | 0 | 1.0000 |

## Determinism and contract checks

Two full-directory runs with `PYTHONHASHSEED=37` and `918273` each produced 13 files. A recursive byte comparison found them identical. Every output decoded as UTF-8 JSON with exactly one key, `ranked`, holding at most ten unique string IDs. Each ID belonged to a game with fewer than 25,000 visits in that snapshot.

A fresh process per snapshot, with standard input closed and a two-second timeout, produced the same bytes for all 13 answers. The longest measured process took 0.804 seconds. Reversing the order of every snapshot's games preserved all rankings. Separate checks covered tied probabilities, an all-zero history, and eligibility at 24,999 and 25,000 visits.

Local validation used Python 3.12.3 and Node 24.22.1. During concurrent validation the house scorer's checker timed out on p06. Running the house scorer alone on the identical files returned `{"passed":1,"score":100,"tests_passed":13,"tests_total":13}`.

To reproduce the house grade after running the README example, keep the same `KIT` and `answers` shell variables and run the following from the repository.

```sh
scores=$(mktemp -d)
MAKEFUN_REFERENCE_DIR="$KIT/examples/reference" MAKEFUN_OUTPUT_DIR="$answers" \
    MAKEFUN_SCORES_DIR="$scores" node "$KIT/program/scorer/main.ts"
cat "$scores/scores.json"
```
