import json
import unittest

from forecast import adviser


class AdviserTables(unittest.TestCase):
    def test_reproduces_frozen_scenarios(self):
        vintage = json.loads((adviser.HERE / 'vintage.json').read_bytes())
        reference = json.loads((adviser.HERE / 'long.json').read_bytes())
        model = adviser.bundle(vintage)
        self.assertEqual(model['through'], reference['asof'])
        self.assertEqual(model['archive_sha256'], reference['archive_sha256'])
        self.assertEqual(model['group'].keys(), reference['predictions'].keys())
        for symbol, group in model['group'].items():
            for h in adviser.HORIZONS:
                row = model['tables'][str(h)][group]
                expected = reference['predictions'][symbol][str(h)]
                self.assertLessEqual(row['last_exit'], model['through'])
                self.assertEqual(len(row['returns']), 51)
                for key in ('returns', 'days', 'n', 'pooled'):
                    self.assertEqual(row[key], expected[key], (symbol, h, key))

    def test_current_eligibility(self):
        tape = json.loads((adviser.HERE.parent / 'desk/market.json').read_bytes())
        charts = json.loads((adviser.HERE / 'out.json').read_bytes())
        model = adviser.bundle(tape)
        self.assertEqual(model['asof'], tape['end'])
        self.assertEqual(model['group'].keys(), charts['experimental'][tape['end']].keys())

    def test_excludes_future_history(self):
        with self.assertRaises(ValueError):
            adviser.bundle({'end': '2020-01-01'})
