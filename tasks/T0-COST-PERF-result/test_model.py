import unittest
from dataclasses import replace
from model import Params, solve, elasticity

class ModelTests(unittest.TestCase):
    def test_unit_inversion(self):
        r=solve(Params()); self.assertAlmostEqual(r['L_pass_per_cent']*r['cents_per_pass'],1)
    def test_quality_linear_at_fixed_throughput(self):
        a=solve(Params()); b=solve(replace(Params(),G=.4))
        self.assertAlmostEqual(b['L_pass_per_cent']/a['L_pass_per_cent'],.5)
    def test_no_memory_is_infeasible(self):
        self.assertIsNone(solve(replace(Params(),M=10)))
    def test_slow_bandwidth_is_infeasible(self):
        self.assertIsNone(solve(replace(Params(),B=10)))
    def test_invalid_probability(self):
        with self.assertRaises(ValueError): solve(replace(Params(),G=1.1))
    def test_bandwidth_non_decreasing(self):
        a=solve(Params()); b=solve(replace(Params(),B=6000))
        self.assertGreaterEqual(b['L_pass_per_cent'],a['L_pass_per_cent'])
    def test_18_variables(self):
        self.assertEqual(len(elasticity(Params())),18)
    def test_selected_n_fits_and_rate(self):
        p=Params(); a=solve(p)
        mem=p.W+2+(1-p.x-.01)*p.C*p.K/1e9+a['n']*(p.x+.01)*p.C*p.K/1e9
        self.assertLessEqual(mem,p.M);self.assertGreaterEqual(a['decode_tok_s'],20)

if __name__=='__main__': unittest.main()
