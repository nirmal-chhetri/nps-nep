# Which stock prediction results transfer to NEPSE?

Evidence review for the [NEPSE Desk study](README.md) · 23 December 2026

## Scope and method

I searched for empirical work on Nepalese equities and the NEPSE index, then selected international studies that explain how to test technical patterns, rank stocks, control repeated searches or measure economic value. The question was whether information available at one close improves a defined forecast beyond a feasible baseline. A separate question was whether any improvement survives the delay to a possible entry and subsequent costs.

The search covered Nepal Rastra Bank (NRB), Nepal Journals Online, journal publishers, university and working-paper repositories, SSRN, arXiv and the public software repository linked by Malla et al. Queries combined NEPSE or Nepal Stock Exchange with terms including walk-forward, log returns, forecast, random walk, volatility regime, LSTM, sentiment, technical trading, return prediction, transaction costs and momentum. International queries covered technical analysis, data snooping, stock-level out-of-sample prediction and learning to rank. OpenAlex was unavailable because its local credentials helper was missing.

The 13 Nepal studies below cover econometrics, price forecasts, directional forecasts, foreign information and portfolio tests. Six international studies inform the design. I retained named works with an identifiable market, target and result. I excluded product claims, untraceable scores, duplicates and examples without an interpretable target. This is a targeted review with one code and data audit. It has no exhaustive screening count, formal registration or pooled effect size. Studies share time periods, forecast different quantities and use different standards of validation.

**Evidence labels** indicate what I checked. *Audit* includes saved numeric outputs and code. *Text* includes relevant paper sections or tables, sometimes through indexed publisher excerpts. *Abstract* means the conclusion is limited to the accessible summary. Only the Malla study received a computational audit. A result described as reported below is the authors' finding.

## Thirteen studies of Nepal

### Market behavior and simple models

1. **[Dangol, 2016, NRB Economic Review](https://www.nrb.org.np/contents/uploads/2019/12/5-1.pdf)** · Text. Variance-ratio tests cover the broad market and nine sector indices from mid-July 2000 to mid-July 2010, with a correction for trading effects. The broad index and development banks were consistent with a daily random walk. Weekly tests rejected it. Evidence depends on the sampling interval. A rejection supplies neither an operational signal nor an after-cost return.

2. **[Gaire, 2017, NRB Economic Review](https://www.nrb.org.np/contents/uploads/2019/12/vol29_4-1.pdf)** · Text. Daily index observations from the 2012–15 period support the author's ARIMA and EGARCH specifications using serial dependence and conditional variance diagnostics. The relevant lesson is to separate the forecast of the mean from the forecast of volatility. The fit statistics give no comparable percentage of correct next-day directions.

3. **[Saurav Karki, 2026, NRB Economic Review](https://www.nrb.org.np/contents/uploads/2026/04/vol-37_art2.pdf)** · Text. Daily index data from July 1995 to February 2025 suggest changing predictability and two volatility states, with stronger indications of efficiency in 2021–25. The author estimates average durations near 15 trading days in the calmer state and nine in the higher-volatility state. A regime model for live use must infer today's state from past data alone. Retrospectively smoothed regimes can include future shocks.

### Neural networks and the price-level problem

4. **[Saud and Shakya, 2020, Procedia Computer Science](https://doi.org/10.1016/j.procs.2020.03.419)** · Abstract. Vanilla recurrent networks, LSTM and GRU were compared across lookback periods for two commercial banks. This motivates testing window length inside the training period. Two selected banks provide limited evidence for banks as a group or for other sectors.

5. **[Shahi et al., 2020, Mathematics](https://www.mdpi.com/2227-7390/8/9/1441)** · Text. The authors combine market features with news for Agricultural Development Bank, with prices from March 2011 to November 2019. The study reports better price forecasts from adding sentiment, including gains for GRU. The target, the single issuer and the news source limit extrapolation. A useful replication would compare a last-close forecast and a price-only network against the same network with timestamped news.

6. **[Pokhrel et al., 2022, Machine Learning with Applications](https://doi.org/10.1016/j.mlwa.2022.100385)** · Abstract. The authors compare LSTM, GRU and CNN on the next index closing level, with 16 predictors spanning market, technical, macroeconomic and text information. LSTM leads their comparison of RMSE, percentage error and correlation. A small percentage error in the index level can coexist with a wrong direction. In the [independent audit](index_audit.json), simply copying yesterday's close already yields a price R² of 0.9938 on the later study's dates.

### News and next-day direction

7. **[Dahal, Gupta and Pokhrel, 2024, Econometrics](https://www.mdpi.com/2225-1146/12/2/16)** · Text, especially Tables 8 and 9. The sample covers 2019–23. Of 1,135 observations, 227 were used for testing. On TextBlob features, random forest reports 66.96% accuracy, sensitivity 34.69%, specificity 91.47% and AUC 0.6772. Averaging the two recalls gives **63.08% balanced accuracy**. Almost two-thirds of actual rises were missed. Logistic regression and XGBoost each report 66.52%, about one fewer correct test date. With VADER the best reported accuracy is 55.72% for the neural network. The text representation deserves at least as much scrutiny as the classifier. I could not verify historical first-publication times or an untouched second test window.

8. **[Dahal, 2026, IgMin Research](https://www.igminresearch.com/articles/html/igmin344)** · Text, Tables 3 and 6 and the discussion. For 1,837 observations in 2017–24, the sequential test set contains 368 observations from May 2023 through December 2024. The author reports 54.07% average accuracy for the best VADER LSTM configuration, using ten time steps. Several recurrent architectures gave similar results. The paper discusses turning-point language and numerical news that generic sentiment tools misread. A selected sequence length and repeated neural-network seeds still use one test history. The 2024 and 2026 studies differ in sample, models and preparation, so their gap cannot isolate the effect of time or architecture.

### Tree models and additional data

9. **[Malla et al., 2026, arXiv preprint](https://arxiv.org/abs/2601.08896)** · Audit. The paper compares expanding and rolling XGBoost with linear, time-series and neural alternatives. The published expanding 20-lag files reproduce the headline 65.15%. The [code and holdout audit](README.md#why-the-published-score-changes) shows that the supplied rolling inputs contain the realized target. The Ridge code uses a different feature set. This comparison cannot establish that boosted trees outperform all the other architectures. Our corrected analysis covers a specified XGBoost configuration and transparent baselines. It does not rerun every network in the paper.

10. **[Preksha Shrestha, 2026, SSRN working paper](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7571618)** · Abstract. The paper compares domestic history with information derived from 27 foreign markets. The authors' reported Diebold–Mariano tests find no significant improvement over domestic inputs across the foreign specifications, with all p-values above 0.13. This gives low priority to a large basket of foreign closes. A future test should use the last foreign quote available at the Nepal decision time, including holiday differences.

11. **[Rajesh Basnet, 2026, undergraduate study on SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7044738)** · Abstract. The study reports walk-forward comparisons of linear regression, random forest, XGBoost and LightGBM, including liquid banks and hydropower shares during 2015–25. Its best reported index configuration reached 51.4% directional accuracy with out-of-sample R² of −0.045. The reported simulation deteriorated sharply with costs. This is exploratory evidence, with limited sector coverage and no independent replication here.

### Trading rules and stock selection

12. **[Arun Krishna Lama, 2023, The Journal of Economic Concerns](https://www.nepjol.info/index.php/tjec/article/download/62313/47071/183468)** · Text. The paper tests moving average, RSI and MACD rules separately and together on 75 shares and a longer index history. The return tables use different windows. After trading costs the rules did not consistently beat buy and hold. This is a useful warning about using a fixed RSI or crossover threshold as a standalone trade. A continuous indicator may still help a probability model when assessed on the same dates as its control.

13. **[Dipendra Karki, Rewan Kumar Dahal and coauthors, 2026, Cogent Economics & Finance](https://www.tandfonline.com/doi/full/10.1080/23322039.2026.2738319)** · Text. The authors study 329 value-weighted portfolios during 2014–25, choosing one winner in each of nine sectors each quarter. They report a stronger premium around a six-month holding period, weaker long-horizon evidence and an average gross annual market-adjusted return of 15.6%. Their cost sensitivities use assumed annual burdens. Portfolio overlap and the ability to fill selected winners require separate tests. A quarterly cross-sectional portfolio premium can coexist with little ability to predict tomorrow's index direction.

## Six international studies and what to borrow

| Study | Finding and implication for NEPSE |
|---|---|
| [Lo, Mamaysky and Wang, 2000](https://www.nber.org/papers/w7613) · Abstract | Automated pattern recognition on US equities found different return distributions conditional on some patterns. Fix a mathematical definition, confirmation date and forecast horizon before scoring any chart pattern. |
| [Sullivan, Timmermann and White, 1999](https://onlinelibrary.wiley.com/doi/10.1111/0022-1082.00163) · Text | A broad search across trading rules changes the inference for the best rule. Their follow-up period challenged earlier results. Keep every attempted variant in a research log and reserve a final period. |
| [Bajgrowicz and Scaillet, 2012](https://www.sciencedirect.com/science/article/pii/S0304405X1200116X) · Abstract | Historical technical-rule performance was vulnerable to even small costs. Measure turnover and apply the actual cost model at the chosen position size. |
| [Fischer and Krauss, 2018](https://doi.org/10.1016/j.ejor.2017.11.054) · Abstract | LSTM outperformed several classifiers in their historical S&P 500 experiment. From 2010, performance after costs fluctuated around zero. Always show subperiods and preserve a later evaluation. |
| [Gu, Kelly and Xiu, 2020](https://academic.oup.com/rfs/article/33/5/2223/5758276) · Text | Nonlinear models improved monthly stock return forecasts, with reported stock-level out-of-sample R² around 0.33%–0.40% for trees and networks. Nonlinear interactions merit testing with strong linear baselines. Those fractions are explained squared-error improvements, unrelated to hit rates. |
| [Poh et al., 2020, preprint](https://arxiv.org/abs/2012.07149) · Abstract | Their cross-sectional momentum study trains models on relative ordering. The corresponding NEPSE experiment would compare a ranker to simple reversal, sector momentum and the existing probability spread on identical issuers and origin dates. |

## What would change the conclusion?

The most informative evidence would be prospective stock ranks and signed forecasts recorded before the next session, including untradeable and unresolved names. A large, independent improvement after the opening gap and all costs would be more persuasive than a higher percentage on an already studied window. Chronological validation alone cannot fix a present-day directory, a late filing assigned to its accounting period, an indicator that uses the target close or a parameter chosen after reviewing test scores.
