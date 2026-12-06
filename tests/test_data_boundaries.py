import tempfile
import unittest
from pathlib import Path
from obelisco.twin import load_study
from obelisco.bayes import load_optimization
from obelisco.predictive import load_evaluation
from obelisco.portfolio import load_portfolio
from obelisco.rewards import load_rewards
from obelisco.engine import load_config
from obelisco.optimizer import rank
from obelisco.research import read_trials
from obelisco.validation import csv_rows

class DataBoundaryTests(unittest.TestCase):
    def test_all_json_loaders_reject_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json"
            p.write_text('{"schema":1,"schema":1}')
            for loader in (load_study,load_optimization,load_evaluation,load_portfolio,load_rewards,load_config):
                with self.subTest(loader=loader.__name__), self.assertRaisesRegex(ValueError,"duplicada"):
                    loader(p)

    def test_csv_headers_and_row_shape(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.csv"
            for body in ("a,a\n1,2\n","a,b\n1\n","a,b\n1,2,3\n","a,b\n\"unterminated"):
                p.write_text(body)
                with self.subTest(body=body), self.assertRaises(ValueError):
                    list(csv_rows(p,("a","b")))

    def test_csv_limits(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data.csv"
            p.write_text("a,b\n1,2\n3,4\n")
            with self.assertRaises(ValueError):
                list(csv_rows(p,("a","b"),max_rows=1))
            with self.assertRaises(ValueError):
                list(csv_rows(p,("a","b"),max_bytes=2))

    def test_rank_nonfinite_derived(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"rank.csv"
            p.write_text("threads,hashrate_hs,incremental_watts\n1,1e300,1e-300\n")
            with self.assertRaises(ValueError):
                rank(p)

    def test_research_extra_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"research.csv"
            p.write_text("block,threads,seconds,hashes,wall_joules,peak_temp_c,status,source\n1,1,120,100,100,50,ok,synthetic,unexpected\n")
            with self.assertRaises(ValueError):
                read_trials(p)
