"""Sentences of the My goal page (review round 31)."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

from src.huginn_muninn import savings

ROOT = Path(__file__).resolve().parent.parent


def series(rates):
    month, rows = '1991-01', []
    for rate in rates:
        rows.append(savings.Month(month, rate, 0.001))
        month = savings.next_month(month)
    return tuple(rows)


@unittest.skipUnless(AppTest, 'Streamlit is not installed')
class GoalPageTest(unittest.TestCase):
    def page(self, rates, goal_json='{"age": 30, "stop_age": 33, "monthly": 1000}'):
        from src.huginn_muninn import savings_data
        loaded = savings_data.Loaded(series(rates), '1991-01', '1995-01', (), None)
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'goal.json').write_text(goal_json, encoding='utf-8')
            env = {'HM_HOLDINGS_PATH': str(Path(folder) / 'holdings.csv'), 'HM_HOSTED': '0',
                   'HM_GOAL_PATH': str(Path(folder) / 'goal.json')}
            with mock.patch.dict(os.environ, env), \
                    mock.patch.object(savings_data, 'load', return_value=loaded):
                import streamlit
                streamlit.cache_data.clear()
                app = AppTest.from_file(str(ROOT / 'app/streamlit_app.py'), default_timeout=60).run()
                app.sidebar.radio[0].set_value('My goal').run()
                streamlit.cache_data.clear()
        self.assertFalse(app.exception)
        text = ' '.join(item.value for item in app.markdown)
        self.assertIn('History holds', text)  # the whole page was drawn
        return text

    def test_a_fall_just_under_20_percent_is_not_called_20(self):
        text = self.page([0.001] * 47 + [-0.196])
        self.assertIn('19% below their top', text)
        self.assertIn('no fall of 20% or more', text)

    def test_no_claim_that_less_in_shares_gave_less(self):
        text = self.page([0.01] * 20 + [-0.4] + [0.01] * 27)
        self.assertIn('Less in shares has meant a smaller fall.', text)
        self.assertNotIn('smaller result', text)

    def test_nothing_about_fewer_shares_when_there_are_none(self):
        text = self.page([0.01] * 48, '{"age": 30, "stop_age": 33, "monthly": 1000, "share": 0}')
        self.assertNotIn('Less in shares', text)


if __name__ == '__main__':
    unittest.main()
