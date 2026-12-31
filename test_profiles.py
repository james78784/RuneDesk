import unittest,tempfile
from pathlib import Path
import profiles as p

class Profiles(unittest.TestCase):
 def test_profiles(self):
    old=p.ROOT
    self.addCleanup(setattr,p,'ROOT',old)
    with tempfile.TemporaryDirectory() as d:
        p.ROOT=Path(d)
        for kind in (p.BASIC,p.FLOW):
            for name in ('探險','T15'):
                p.write(p.target(kind,name),dict(version=1,kind=kind,data={'test':name}))
        f=p.target(p.FLOW,'探險')
        with self.assertRaises(ValueError):p.read(f,p.BASIC)
        p.write(f,dict(version=1,kind=p.FLOW,data={'test':'更新'}))
        self.assertEqual(p.read(f,p.FLOW)['test'],'更新')
        f.unlink()
        self.assertEqual(p.read(p.target(p.BASIC,'探險'),p.BASIC)['test'],'探險')
        self.assertTrue(p.target(p.FLOW,'T15').exists())
        for n in ['../a','CON','A?','']:
            with self.assertRaises(ValueError):p.target(p.FLOW,n)
