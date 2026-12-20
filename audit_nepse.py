#!/usr/bin/env python3
"""Independent, read-only checks on two published NEPSE market-index studies.

Python 3.9+, standard library only. No models are fitted or run.
    python audit_nepse.py
        Read four SHA-256-pinned GitHub files into memory over HTTPS.
    python audit_nepse.py --data-dir ./data
        Offline. Supply src, lag20, pred and metrics, or their upstream filenames.
        The directory can also be a checkout of the pinned repository.
    python audit_nepse.py --table-only
        Offline. Enumerate counts from the published Dahal et al. numbers only.
    python audit_nepse.py --manifest
        Print all input URLs, filename aliases and SHA-256 checksums.

The source file is read as text only. No downloaded code is executed. The paper
figures are transcribed below. Optionally pass --malla-pdf and --dahal-html to
check exact article snapshots. HTML presentation or arXiv revisions can change
the snapshot checksums, independently of any change in the statistics.
"""

import argparse
import csv
import hashlib
import io
import math
from pathlib import Path
import statistics
from urllib.request import urlopen


COMMIT = "ea1c4add9d15ced071ee112f7f0d8f27eb2972ab"
BASE = f"https://raw.githubusercontent.com/sahajrajmalla/nepse-xgboost-forecasting/{COMMIT}/"
RESULTS = "results/nepse_xgboost_final/"
FILES = {
    "src": ("src/nepse_xgboost.py",
            "0a6c46244deb664db187e1d35f2b2ecfa8e3e5cfd1f69133f8295d8641343104"),
    "lag20": (RESULTS + "processed/nepse_processed_lag_20.csv",
              "1929f98d9a477ae82e0e92858842200455c91d20280c10826204bc3ea0691508"),
    "pred": (RESULTS + "predictions/forecast_expanding_lag20.csv",
             "6a7b8cd402c9b303819090b88bcd1050fb4e2167e1d1196c4fc386579e68c488"),
    "metrics": (RESULTS + "tables/performance_metrics_expanding_lag20.csv",
                "984153929f378d08003d9e76149e27e948eb3c0be96de518a2473f2e88d13b92"),
}
PAPERS = {
    "malla_pdf": ("https://arxiv.org/pdf/2601.08896",
                  "14814ab5c3419fe722894879823c6118093d1bcf2dd77baa4c06625e4e99c065"),
    "dahal_html": ("https://www.mdpi.com/2225-1146/12/2/16",
                   "23c6cd22fd2e90aa865918c29343dffe336d4e0a6d3aaa2af778405f548bc4be"),
}
# Malla et al. arXiv:2601.08896v1, Table 1, XGBoost expanding 20 lags.
# RMSE, MAE, R-squared, directional accuracy as a percentage.
TABLE1 = (0.013450, 0.009814, 0.2063, 65.15)
# Dahal, Gupta & Pokhrel, Econometrics 12(2), 16 (2024), sections 5.3, 5.5.
# Table 8 TextBlob sensitivity, specificity, accuracy, AUC in that order.
N_TEST = 227
TABLE8 = {"LR": ("0.2857", "0.9535", "0.6652", "0.6682"),
          "RF": ("0.3469", "0.9147", "0.6696", "0.6772")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_hash(label, raw, expected):
    digest = hashlib.sha256(raw).hexdigest()
    require(digest == expected,
            f"{label} SHA-256 mismatch: expected {expected}, observed {digest}")
    print(f"SHA-256 verified  {label}  {digest}")


def read_materials(directory):
    data = {}
    for alias, (relative, expected) in FILES.items():
        if directory is None:
            with urlopen(BASE + relative, timeout=40) as response:
                raw = response.read()
        else:
            names = (alias, Path(relative).name, relative)
            path = next((directory / s for s in names if (directory / s).is_file()), None)
            require(path is not None, f"Missing {alias} in {directory}. See --manifest.")
            raw = path.read_bytes()
        check_hash(alias, raw, expected)
        text = raw.decode("utf-8-sig")
        data[alias] = text if alias == "src" else list(csv.DictReader(io.StringIO(text)))
    return data


def sign(number):
    return (number > 0) - (number < 0)


def signs(values):
    return [sign(x) for x in values]


def changes(values):
    return [later - earlier for earlier, later in zip(values, values[1:])]


def matches(label, left, right):
    require(len(left) == len(right) > 0, f"{label} alignment failure")
    count = sum(a == b for a, b in zip(left, right))
    print(f"{label}   {count:,}/{len(left):,} = {count / len(left):.4%}")
    return count / len(left)


def errors(actual, predicted):
    delta = [a - p for a, p in zip(actual, predicted)]
    mse = statistics.mean(d*d for d in delta)
    return math.sqrt(mse), statistics.mean(map(abs, delta)), 1 - mse/statistics.pvariance(actual)


def check_malla(data):
    print("\nMalla et al. (2026), arXiv:2601.08896v1, expanding window with 20 lags")
    print("https://arxiv.org/abs/2601.08896v1")
    print("https://github.com/sahajrajmalla/nepse-xgboost-forecasting/tree/" + COMMIT)
    processed, forecast = data["lag20"], data["pred"]
    metrics, = data["metrics"]
    source = data["src"]
    require("np.sign(actual[1:]) == np.sign(np.diff(predicted))" in source,
            "Source statistic changed")
    require('df["mean_10"] = df["Log_Return"].rolling(10).mean()' in source
            and 'target = "Log_Return"' in source
            and 'feature_columns = [col for col in df.columns if col not in ["f_date", "close", "Log_Return"]]' in source
            and "X_test = test.iloc[[i]][feature_columns]" in source,
            "Source input or target alignment changed")
    cut = int(0.8 * len(processed))
    require(len(processed) - cut == len(forecast), "Split length differs")
    require(all(x["f_date"] < y["f_date"] for x, y in zip(processed, processed[1:])),
            "Processed rows are not strictly ordered")
    require(all((x["f_date"], x["close"], x["Log_Return"]) ==
                (y["Date"], y["Actual_Close"], y["Actual_Log_Return"])
                for x, y in zip(processed[cut:], forecast)), "Test rows do not match")
    print(f"Processed rows {len(processed):,}  {processed[0]['f_date']} to {processed[-1]['f_date']}")
    print(f"Test rows {len(forecast):,}  {forecast[0]['Date']} to {forecast[-1]['Date']}")
    print("Section 5 describes the test as approximately mid-2022 to November 2025.")
    print("The processed file loses initial lags. Its start is not the raw series start.")
    a = [float(x["Actual_Log_Return"]) for x in forecast]
    b = [float(x["Predicted_Log_Return"]) for x in forecast]
    c = [float(x["Actual_Close"]) for x in forecast]
    p = [float(x["Predicted_Close"]) for x in forecast]
    prior = [float(processed[cut-1]["close"])] + c[:-1]
    observed = signs(a)
    require(observed == signs([x-y for x, y in zip(c, prior)]), "Return/level mismatch")
    print("\nDirection definitions, with zero treated as a separate sign")
    direct = matches("Section 4.4  actual vs predicted return signs", observed, signs(b))
    common = matches("Same definition, first test row omitted", observed[1:], signs(b[1:]))
    repo = matches("Source line 106  actual return vs change in predicted return",
                   observed[1:], signs(changes(b)))
    disagreements = sum(x != y for x, y in zip(signs(b[1:]), signs(changes(b))))
    print(f"Classifications differing on common rows   {disagreements:,}/{len(a)-1:,}")
    print(f"Direct minus source, same rows   {100*(common-repo):+.4f} percentage points")
    print(f"Direct on all rows minus printed Table 1   {100*direct-TABLE1[3]:+.4f} percentage points")
    price_direct = matches("Actual and predicted levels vs same previous actual close",
                           observed, signs([x-y for x, y in zip(p, prior)]))
    level = matches("Source line 106  actual level vs change in predicted level",
                    signs(c[1:]), signs(changes(p)))
    require(direct == price_direct and all(x > 0 for x in c), "Unexpected price signs")
    print("All actual levels are positive. The source price score just counts rising predicted levels.")
    print(f"Table 3 prints 65.15% for levels. The repository price score is {level:.2%}.")
    print("\nRepository metric checks, rounded to the stored precision")
    for name, actual, predicted, direction in [("Log_Return", a, b, repo), ("Price", c, p, level)]:
        values = errors(actual, predicted) + (direction*100,)
        keys = ("RMSE", "MAE", "R²", "Directional Accuracy (%)")
        rounded = tuple(round(v, d) for v, d in zip(values, (6, 6, 4, 2)))
        require(rounded == tuple(float(metrics[name + "_" + k]) for k in keys),
                f"{name} does not reproduce stored metrics")
        if name == "Log_Return":
            require(rounded == TABLE1, "Returned statistics differ from Table 1")
        print(f"{name}   RMSE {values[0]:.6f}   MAE {values[1]:.6f}   "
              f"R² {values[2]:.4f}   repository direction {direction:.2%}")

    print("\nTiming check on the test rows, absolute tolerance 1e-12")
    returns = [float(row["Log_Return"]) for row in processed]
    tests = range(cut, len(processed))
    for name, width, statistic in [("mean_10", 10, statistics.mean),
                                   ("vol_5", 5, statistics.stdev),
                                   ("vol_20", 20, statistics.stdev),
                                   ("std_20", 20, statistics.stdev)]:
        counts = []
        for shift in (1, 0):
            counts.append(sum(abs(float(processed[t][name]) -
                                  statistic(returns[t-width+shift:t+shift])) <= 1e-12
                              for t in tests))
        print(f"{name}   ending on target {counts[0]:,}/{len(tests):,}   "
              f"ending before target {counts[1]:,}/{len(tests):,}")
    residual = max(abs(10*float(row["mean_10"]) -
                       math.fsum(float(row[f"lag_{i}"]) for i in range(1, 10)) -
                       float(row["Log_Return"])) for row in processed[cut:])
    print(f"Max |10 × mean_10 − sum(lag_1 through lag_9) − target|   {residual:.3g}")
    print("The inputs contain the realized target. Rescoring cannot establish advance accuracy.")


def rounds_to(numerator, denominator, printed):
    # Exact nonnegative integer arithmetic, nearest four decimals, half up.
    return (2*10000*numerator + denominator)//(2*denominator) == int(printed.replace(".", ""))


def possible_counts(sensitivity, specificity, accuracy):
    for pos in range(1, N_TEST):
        neg = N_TEST - pos
        for tp in range(pos + 1):
            if not rounds_to(tp, pos, sensitivity):
                continue
            for tn in range(neg + 1):
                if rounds_to(tn, neg, specificity) and rounds_to(tp + tn, N_TEST, accuracy):
                    yield tp, pos-tp, tn, neg-tn


def check_dahal():
    print("\nDahal, Gupta & Pokhrel (2024), Econometrics 12(2), 16, Table 8, TextBlob")
    print("https://doi.org/10.3390/econometrics12020016")
    print("Sections 5.2–5.3 give Jan 2019 to Dec 2023 and 908 train / 227 test cases.")
    print("A sentence following Eq. 7 instead says end of 2024. Exact test dates are unclear.")
    print("Eq. 7 defines positive as a higher index close, negative as all other cases.")
    print("Assume a single unweighted 227-case test and rounding to four decimal places.")
    populations = set()
    for name, (sens, spec, acc, auc) in TABLE8.items():
        solutions = list(possible_counts(sens, spec, acc))
        require(len(solutions) == 1, f"Expected a unique solution for {name}, got {solutions}")
        tp, fn, tn, fp = solutions[0]
        pos, neg = tp+fn, tn+fp
        populations.add((pos, neg))
        balanced = (tp/pos + tn/neg)/2
        print(f"{name}   Table 8 sensitivity {sens}   specificity {spec}   "
              f"accuracy {acc}   AUC {auc}")
        print(f"     Unique integer solution   TP {tp}, FN {fn}, TN {tn}, FP {fp}")
        print(f"     Accuracy {tp+tn}/{N_TEST} = {(tp+tn)/N_TEST:.4%}   "
              f"balanced accuracy = {balanced:.4%}")
    require(len(populations) == 1, "Model rows imply different case totals")
    pos, neg = populations.pop()
    print(f"Implied test cases   {pos} rises   {neg} non-rises")
    print(f"Descriptive majority share   {neg}/{N_TEST} = {neg/N_TEST:.4%}")
    print("Balanced accuracy averages the two class recalls with equal weight.")
    print("The rows differ by one correct case. The paired errors are unknown.")
    print("Inferred counts do not recover dates, ranking scores, AUC or calibration.")
    print("Both studies concern the aggregate NEPSE index. No individual share is evaluated.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, help="Offline directory of the four source files")
    parser.add_argument("--table-only", action="store_true", help="Reconstruct only Table 8 offline")
    parser.add_argument("--manifest", action="store_true", help="Print aliases, hashes and URLs only")
    parser.add_argument("--malla-pdf", type=Path, help="Verify optional article PDF snapshot")
    parser.add_argument("--dahal-html", type=Path, help="Verify optional publisher HTML snapshot")
    args = parser.parse_args()
    if args.manifest:
        for alias, (path, digest) in FILES.items():
            print(alias, digest, BASE + path)
        for alias, (url, digest) in PAPERS.items():
            print(alias, digest, url)
        return
    for alias, (_, expected) in PAPERS.items():
        path = getattr(args, alias)
        if path is not None:
            check_hash(alias, path.read_bytes(), expected)
    if not args.table_only:
        check_malla(read_materials(args.data_dir))
    check_dahal()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        raise SystemExit(f"Audit stopped: {exc}") from exc
