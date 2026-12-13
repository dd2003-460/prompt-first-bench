import csv
import math
import unittest
from dataclasses import replace
from pathlib import Path
from model import Params, solve
from scenario_analysis import make_rows
import gold_provenance

class ScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows=make_rows()
    def test_full_matrix_and_mandatory_v100(self):
        self.assertEqual(len(self.rows),72)
        self.assertEqual(len([x for x in self.rows if x['candidate']=='V100x4_PCIe_W4_K16']),9)
    def test_v100_nonquantized_cannot_fit_64k_under_stated_budget(self):
        row=next(x for x in self.rows if x['S']==64000 and x['h']==.9 and x['candidate']=='V100x4_PCIe_FP16_K16')
        self.assertEqual(row['status'],'infeasible under assumptions')
    def test_lead_case_p_under_our_phase_definition(self):
        row=next(x for x in self.rows if x['S']==64000 and x['h']==.9 and x['candidate']=='V100x4_PCIe_W4_K16')
        self.assertEqual(row['phase'],'P')
        self.assertGreater(float(row['decode_s']),20)
    def test_cache_elasticity_alternative_parameterization(self):
        p=Params()
        f=lambda h:solve(replace(p,x=.99-h))['L_pass_per_cent']
        e=math.log(f(.901)/f(.899))/math.log(.901/.899)
        self.assertAlmostEqual(e,5.73781737,places=5)
    def test_gold_coverage(self):
        import json
        nodes=json.loads(gold_provenance.TREE.read_text())['nodes']
        self.assertEqual(len(nodes),56)
        self.assertEqual({n['id'] for n in nodes},set(gold_provenance.D))
if __name__=='__main__': unittest.main()
