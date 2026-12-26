"""Offline checks for timing, scoring, selection and reproducibility."""
from importlib.util import find_spec
import json
import unittest

import numpy as np
import pandas as pd

from forecast.research import index_audit as ix, share_audit as shares


class Timing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prices = 100 * np.exp(np.random.default_rng(10).normal(size=140).cumsum() * .015)
        cls.close = pd.Series(prices, index=pd.date_range('2000-01-01', periods=len(prices)))

    def test_target_and_later_prices_do_not_change_features(self):
        x, y = ix.features(self.close)
        altered = self.close.copy()
        altered.iloc[120:] *= np.linspace(1.2, 1.5, 20)
        z, w = ix.features(altered)
        t = self.close.index[120]
        pd.testing.assert_frame_equal(x.loc[:t], z.loc[:t])
        self.assertNotEqual(y[t], w[t])

    @unittest.skipUnless(find_spec('xgboost'), 'Install the optional research dependency for model tests')
    def test_target_and_later_prices_do_not_change_prediction(self):
        x, y = ix.features(self.close)
        altered = self.close.copy()
        altered.iloc[120:] *= np.linspace(1.2, 1.5, 20)
        z, w = ix.features(altered)
        t = self.close.index[120]
        params = dict(n_estimators=5, max_depth=2, random_state=42)
        before = ix.forecast(x, y, x.index.get_loc(t), params)
        after = ix.forecast(z, w, z.index.get_loc(t), params)
        pd.testing.assert_series_equal(before.loc[t], after.loc[t])
        # Later labels alone cannot affect any forecast in this 20-session block.
        pd.testing.assert_frame_equal(before, ix.forecast(x, w, x.index.get_loc(t), params))

    def test_direct_formulas(self):
        x, y = ix.features(self.close)
        r = np.diff(np.log(self.close.to_numpy()))
        self.assertAlmostEqual(y.iloc[-1], r[-1])
        np.testing.assert_allclose(x[ix.LAGS].iloc[-1], r[-21:-1][::-1])
        self.assertAlmostEqual(x.vol_20.iloc[-1], r[-21:-1].std(ddof=1))
        self.assertAlmostEqual(x.mean_10.iloc[-1], r[-11:-1].mean())
        leaked = r[-10:].mean()
        self.assertAlmostEqual(10 * leaked - x[ix.LAGS[:9]].iloc[-1].sum(), r[-1])
        self.assertNotAlmostEqual(leaked, x.mean_10.iloc[-1])

    def test_sign_and_change_in_forecast_are_different(self):
        y = np.array([.01, .02, -.03])
        p = np.array([.025, .005, -.005])
        self.assertTrue(ix.hit(y, p).all())
        self.assertEqual(ix.hit(y[1:], np.diff(p)).sum(), 1)

    def test_no_reordering_or_duplicate_dates(self):
        with self.assertRaises(ValueError):
            ix.features(self.close.iloc[::-1])
        with self.assertRaises(ValueError):
            ix.features(pd.concat([self.close, self.close.tail(1)]))

    def test_bootstrap_preserves_constant_differences(self):
        self.assertEqual(ix.intervals(pd.DataFrame({'pair': [1.] * 17}), [5]),
                         {'5': {'pair': [1., 1.]}})


class StockRanks(unittest.TestCase):
    def test_rank_before_missing_outcome(self):
        f = shares.assign_groups(np.arange(21))
        self.assertEqual((f == 'top').sum(), 3)
        self.assertEqual((f[:-1] == 'top').sum(), 2)
        self.assertEqual((f == 'bottom').sum(), 3)
        self.assertEqual(shares.assign_groups(np.zeros(21)).tolist(), f.tolist())

    def test_stored_class_totals_and_component_identity(self):
        result = json.loads((ix.HERE/'share_audit.json').read_bytes())
        report = json.loads((ix.HERE.parent/'out.json').read_bytes())['report']
        matrix = np.array(result['actual_by_predicted'])
        self.assertEqual(matrix.sum(axis=1).tolist(), report['classes'])
        self.assertEqual(matrix.sum(), result['all']['scored'])
        for key in ('top', 'bottom', 'all'):
            row = result[key]
            self.assertAlmostEqual(row['total'], row['overnight'] + row['session'])
            self.assertLessEqual(row['scored'], row['issued'])
        self.assertAlmostEqual(result['all']['correct'], report['models']['experimental']['accuracy'], places=6)


if __name__ == '__main__':
    unittest.main()
