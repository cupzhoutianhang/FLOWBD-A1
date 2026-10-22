import copy
import sys
import tempfile
import unittest
from pathlib import Path

PAPER=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PAPER))
from scripts.metrics import compute_metrics, read_csv, validate_data, paired_metrics, verify_manifest
from plan_cases import make_cases

class ReproductionTests(unittest.TestCase):
    def setUp(self):
        d=PAPER/'data'
        self.data=[read_csv(d/n) for n in ['task_outcomes_v4.csv','paired_outputs_v4.csv','batch_rounds_v4.csv','battery_response_v4.csv']]

    def test_published_metrics(self):
        result=compute_metrics(PAPER/'data')
        self.assertEqual(result['completion']['Agent']['valid'],433)
        self.assertAlmostEqual(result['completion']['Agent']['final_valid_pct'],90.2083333333)
        self.assertAlmostEqual(result['paired_voltage']['mean_absolute_relative_difference_pct'],.2033330746)
        self.assertAlmostEqual(result['paired_pressure']['mean_absolute_relative_difference_pct'],.4661441218)
        self.assertEqual(result['batch_final_invalid'],320)
        self.assertEqual(result['separate_error_count'],93)
        self.assertEqual(result['response']['n'],375)
        self.assertAlmostEqual(result['gui_agent_break_even_tasks'],18.5714285714)
        self.assertEqual(result['human_time_at_96_tasks_min']['Agent'],1188)

    def test_source_hashes(self):
        verify_manifest(PAPER)

    def test_reject_duplicate_pair(self):
        data=copy.deepcopy(self.data);data[1].append(data[1][0])
        with self.assertRaisesRegex(ValueError,'case_id'):
            validate_data(*data)

    def test_reject_incomplete_grid(self):
        data=copy.deepcopy(self.data);data[3].pop()
        with self.assertRaisesRegex(ValueError,'incomplete'):
            validate_data(*data)

    def test_reject_power_unit_error(self):
        data=copy.deepcopy(self.data);data[3][0]['single_loop_hydraulic_W']='1000'
        with self.assertRaisesRegex(ValueError,'Hydraulic'):
            validate_data(*data)

    def test_reject_zero_reference(self):
        with self.assertRaisesRegex(ValueError,'zero'):
            paired_metrics([{'reference_voltage_V':'0','agent_voltage_V':'1'}]*2,'voltage_V')

    def test_planner_is_pending_and_uses_units(self):
        cases=make_cases({'parameters':{'W_ch':{'values':[1.4],'unit':'mm'},'U':{'values':[10,25,40],'unit':'mL/min'}}})
        self.assertEqual(len(cases),3)
        self.assertEqual(cases[1]['U'],'25[mL/min]')
        self.assertTrue(all(r['status']=='pending' for r in cases))

if __name__=='__main__':
    unittest.main()
