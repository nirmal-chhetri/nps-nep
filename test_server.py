from unittest import TestCase
from unittest.mock import patch
import serve,json
class ServerTests(TestCase):
    def test_decline_older(self):
        with patch.dict(serve.state,rev='X',end='2026-12-16',error=False),patch.object(serve.market,'read',return_value=b'{"sha":"new"}'),patch.object(serve.market,'getfiles',return_value=[]),patch.object(serve.market,'snapshot',return_value={'end':'2026-12-15'}),patch.object(serve,'build') as build:
            serve.update()
            build.assert_not_called()
            self.assertTrue(serve.state['error'])
    def test_reject_incomplete(self):
        with patch.object(serve,'last_quotes',None),patch.object(serve.market,'read',return_value=b'[]'):
            with self.assertRaises(ValueError):serve.read_quotes()
    def test_no_change(self):
        with patch.dict(serve.state,error=False),patch.object(serve.market,'read',return_value=json.dumps(serve.state|{'sha':serve.state['rev']}).encode()),patch.object(serve,'build') as build:
            serve.update()
            build.assert_not_called()
            self.assertFalse(serve.state['error'])
    def test_skip_identical_panel_with_later_quote(self):
        unchanged=json.loads(serve.snap.read_bytes())
        unchanged['audit']['matched']=0
        unchanged['firms']['ADBL']['quote']=[330,'2026-12-17T11:32:08']
        with patch.dict(serve.state,error=False),patch.object(serve.market,'read',return_value=b'{"sha":"new"}'),patch.object(serve.market,'getfiles',return_value=[]),patch.object(serve.market,'snapshot',return_value=unchanged),patch.object(serve,'build') as build:
            serve.update()
            build.assert_not_called()
            self.assertFalse(serve.state['error'])

    def test_training_failure_rolls_back(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            snap=Path(folder)/'market.json'
            model=Path(folder)/'out.json'
            snap.write_bytes(b'first');model.write_bytes(b'saved')
            (Path(folder)/'v6context.json').write_bytes(b'context')
            data={'end':'2099-01-01','audit':{'matched':277,'quoted':278}}
            def fail(*args,**kw):
                model.write_bytes(b'partial')
                raise RuntimeError('Simulated training interruption')
            with patch.dict(serve.state,error=False),patch.object(serve,'snap',snap),patch.object(serve,'forecast',model),patch.object(serve.market,'read',return_value=b'{"sha":"new"}'),patch.object(serve.market,'getfiles',return_value=[]),patch.object(serve.market,'snapshot',return_value=data),patch.object(serve.market,'save',side_effect=lambda _:snap.write_bytes(b'changed')),patch.object(serve.subprocess,'run',side_effect=fail),patch.object(serve,'build') as build:
                serve.update()
                build.assert_not_called()
                self.assertTrue(serve.state['error'])
                self.assertEqual(snap.read_bytes(),b'first')
                self.assertEqual(model.read_bytes(),b'saved')
