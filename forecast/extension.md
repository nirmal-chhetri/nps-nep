# Secondary forecast display

## Chart model

The current `experimental` forecast averages logistic and boosted class probabilities using 65 inputs. The original 38-input 50/50 blend is recomputed as `previous` on the same dates. The primary calibrated procedure and the 3, 5 and 10-session cost studies use their original inputs. The saved record for each earlier forecast retains its own model version.

The additional 27 signals cover prices relative to volume-weighted averages, signed volume, Chaikin money flow, changes in volume and true range, stochastic position, drawdown, price level, recent extremes, gaps, candle position and market-relative moves. Standardized surprises compare the current observation with the prior 19, clipped to four standard deviations. A zero spread gives zero surprise. A flat stochastic range uses its midpoint. The relative close uses reported daily turnover divided by quantity. The separate 20-session VWAP uses volume-weighted typical prices.

We compared the earlier blend with a 14-signal extension and the 27-signal extension on the same 100 historical target dates. The larger extension had the lowest mean Brier loss and highest accuracy. This selection used the reported test dates, so its comparison is exploratory. Each fold still uses only earlier resolved outcomes. The comparison uses paired daily differences and 10-session circular blocks. See `report.chart_gain` for descriptive intervals. A positive gain means higher accuracy or lower probability loss.

## Earlier display

The fixed procedure selected zero weight on the individual models over the 40 calibration dates. Its forecasts therefore equal the frequency control. This result is retained in the primary `predictions` field. After that selection became apparent, a secondary export of the already specified equal-weight company logistic and boosted probabilities was added so readers can separately inspect an individual estimate. This corresponds to the original calibration grid's coefficient of one. The decision to report its own scores is post hoc. It has no new fitting stage, uses no test outcomes to train predictions before those outcomes were observable, and cannot convert the main comparison into a successful one. It is labeled `experimental`. Multiple comparison adjustments have not been made. A later prospective study would be needed to confirm its results.

The original primary predictions for the 16 December snapshot, serialized by Python's `json.dumps(predictions, sort_keys=True)`, have SHA-256 digest `05e5714c6e7d00a9e637b6bd1466311d147050ed7eac60f99cc539dd671bb6e7`.
