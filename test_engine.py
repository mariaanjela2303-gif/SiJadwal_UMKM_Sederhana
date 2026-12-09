import csv
import copy
import unittest
from pathlib import Path
from engine import schedule, pert, validate

class EngineTests(unittest.TestCase):
    def setUp(self):
        with (Path(__file__).parent/'data/aktivitas.csv').open(encoding='utf-8-sig') as f:
            self.rows = list(csv.DictReader(f))

    def test_baseline(self):
        s = schedule(self.rows)
        self.assertEqual(s['duration'], 24)
        self.assertEqual(s['paths'], [list('ABCDEFGLMNO')])
        self.assertEqual(next(r['slack'] for r in s['table'] if r['id']=='I'), 2)

    def test_pert(self):
        # Hitungan manual jalur A-B-C-D-E-F-G-L-M-N-O:
        # sum TE = 25; varians = ((b-a)/6)^2 dijumlahkan = 17/18; target T = 26
        import math
        p = pert(self.rows, 26)
        st = p['path_stats'][0]
        self.assertAlmostEqual(p['schedule']['duration'], 25)
        self.assertAlmostEqual(st['varians'], 17/18)
        self.assertAlmostEqual(st['standar_deviasi'], math.sqrt(17/18))
        z = (26 - 25) / math.sqrt(17/18)
        self.assertAlmostEqual(st['Z'], z)
        self.assertAlmostEqual(st['probabilitas'], .5*(1+math.erf(z/math.sqrt(2))))
        self.assertAlmostEqual(st['probabilitas'], 0.8483, places=3)

    def test_scenarios(self):
        for i, duration, expected in [('I',6,25),('G',7,26),('G',1,22)]:
            rows = copy.deepcopy(self.rows)
            next(r for r in rows if r['id']==i)['durasi_cpm'] = duration
            self.assertEqual(schedule(rows)['duration'], expected)

    def test_multiple_starts_ends_and_paths(self):
        rows = [dict(id=i,nama=i,predecessor='',durasi_cpm=2,a=2,m=2,b=2) for i in 'AB']
        s = schedule(rows)
        self.assertEqual(s['paths'], [['A'],['B']])
        self.assertEqual(len(pert(rows, 2)['path_stats']), 2)

    def test_backward_short_terminal(self):
        rows = [dict(id=i,nama=i,predecessor='',durasi_cpm=d,a=d,m=d,b=d) for i,d in [('A',2),('B',5)]]
        self.assertEqual(schedule(rows)['table'][0]['slack'], 3)

    def test_invalid(self):
        cases = []
        for key,value in [('durasi_cpm',-1),('a',99),('m',float('nan')),('b',float('inf')),('predecessor','ZZ'),('predecessor','A'),('id','')]:
            rows = copy.deepcopy(self.rows);rows[0][key]=value;cases.append(rows)
        rows = copy.deepcopy(self.rows);rows[0]['predecessor']='O';cases.append(rows)
        rows = copy.deepcopy(self.rows);rows[1]['id']='A';cases.append(rows)
        cases.append([])
        for rows in cases:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError): validate(rows)

    def test_zero_variance(self):
        rows = [dict(id='A',nama='A',predecessor='',durasi_cpm=2,a=2,m=2,b=2)]
        self.assertEqual(pert(rows,2)['path_stats'][0]['probabilitas'],1)
        self.assertEqual(pert(rows,1)['path_stats'][0]['probabilitas'],0)

    def test_order_independent(self):
        self.assertEqual(schedule(list(reversed(self.rows)))['duration'],24)

    def test_schedule_constraints(self):
        for field in ['durasi_cpm','te']:
            s = schedule(self.rows,field);t={r['id']:r for r in s['table']}
            for i,r in t.items():
                self.assertGreaterEqual(r['slack'],-1e-8)
                self.assertAlmostEqual(r['EF']-r['ES'],r['durasi'])
                self.assertAlmostEqual(r['LF']-r['LS'],r['durasi'])
                for p in s['pred'][i]:self.assertGreaterEqual(r['ES']+1e-8,t[p]['EF'])

if __name__ == '__main__':
    unittest.main(verbosity=2)
