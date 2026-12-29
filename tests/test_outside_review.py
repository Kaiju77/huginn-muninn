"""The must-fix faults from the outside review of 29 December 2026 (PLAN item 18). Invented numbers only."""

import contextlib
import io
import json
import re
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from unittest.mock import patch

from scripts import backtest, build_site, check_outputs, check_run, daily_report
from src.huginn_muninn import calibration, goal, my_plan, predictions, savings, scorecard, tax
from src.huginn_muninn.study import (
    Close, Event, format_result, overlap_groups, run_study, summarize, wilson_interval)

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 6, 20)


def nok(amount):
    return f'{round(amount)} kr'


def rates(values):
    month, rows = '1991-01', []
    for rate in values:
        rows.append(savings.Month(month, rate, 0.001))
        month = savings.next_month(month)
    return tuple(rows)


class StopAgeTest(unittest.TestCase):
    def load(self, **values):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'goal.json'
            path.write_text(json.dumps(values), encoding='utf-8')
            return goal.load(path, TODAY)

    def test_the_choice_is_kept_as_the_years_pass(self):
        for years, reason in ((0, None), (1, 'less than 3 years ahead'), (3, 'no saving period left')):
            born = date(TODAY.year - years, 1, 1).isoformat()
            values = self.load(age=41, age_on=born, stop_age=44, until_age=87)
            self.assertEqual((values['age'], values['stop_age']), (41 + years, 44))
            said = goal.not_covered(values['age'], 44, 87)
            self.assertEqual(said is None, reason is None)
            if reason:
                self.assertIn(reason, said)
                self.assertIn('stop working at 44, and that choice is kept', said)

    def test_too_far_ahead_or_past_the_last_age(self):
        self.assertEqual(self.load(age=30, stop_age=60)['stop_age'], 60)
        self.assertIn('more than 20 years ahead', goal.not_covered(30, 60, 87))
        self.assertIn('until 71', goal.not_covered(60, 72, 71))

    def test_it_says_so_exactly_when_the_plan_refuses(self):
        series = rates([0.002] * 300)
        for stop in range(42, 75):
            given = goal.DEFAULTS | {'age': 45, 'saved': 1000, 'workplace': 1000, 'until_age': 71}
            try:
                goal.plan(series, given, stop)
                refused = False
            except ValueError:
                refused = True
            self.assertEqual(goal.not_covered(45, stop, 71) is not None, refused, stop)

    def test_a_new_job_after_the_stop_never_gets_a_negative_month(self):
        values = self.load(age=60, stop_age=58, new_job={'from': '2027-01', 'monthly': 100})
        self.assertEqual((values['stop_age'], values['new_job']['months']), (58, 0))


class ProvisionalTest(unittest.TestCase):
    series = rates([0.004] * 300)

    def card(self, **changes):
        given = goal.DEFAULTS | {'age': 50, 'stop_age': 62, 'monthly': 1000, 'wanted': 100, 'until_age': 87,
                                 'state_pension': {67: 5000}, 'saved': 100000, 'workplace': 100000} | changes
        track = my_plan.tracks(self.series, given, given['stop_age'])[0]
        return my_plan.summary_card(track, given, given['stop_age'], nok)

    def test_the_status_itself_says_provisional(self):
        card = self.card()
        self.assertIn('</i>On track, provisional</span><span>This counts the state pension for working until 67, '
                      'not 62.', card)
        self.assertLess(card.index('provisional'), card.index('hm-sum'))
        self.assertIn('Not yet, provisional', self.card(wanted=900000))

    def test_not_when_the_estimate_is_for_the_stop_itself(self):
        self.assertNotIn('provisional', self.card(state_pension={62: 4000, 67: 5000}))
        self.assertNotIn('provisional', self.card(stop_age=67))
        self.assertNotIn('provisional', self.card(state_pension={}))


class PaidInTest(unittest.TestCase):
    series = rates([0.004] * 300)
    given = goal.DEFAULTS | {'age': 50, 'stop_age': 67, 'monthly': 1000, 'wanted': 20000, 'until_age': 87,
                             'state_pension': {67: 20000}, 'saved': 500000, 'workplace': 100000}

    def test_gain_share_with_and_without_the_paid_in_amount(self):
        old = tax.gain_share(900000, 500000, [100] * 12, 10)
        self.assertEqual(tax.gain_share(900000, 500000, [100] * 12, 10, 500000), old)
        self.assertGreater(tax.gain_share(900000, 500000, [100] * 12, 10, 300000), old)
        self.assertAlmostEqual(tax.gain_share(1000, 1000, [], 0, 600), 0.4)

    def test_less_is_left_when_part_of_it_is_gain(self):
        plan = goal.plan(self.series, self.given, 67)
        whole = my_plan.in_hand(plan, self.given, 67, 87)
        self.assertEqual(my_plan.in_hand(plan, self.given | {'paid_in': 500000}, 67, 87), whole)
        part = my_plan.in_hand(plan, self.given | {'paid_in': 300000}, 67, 87)
        self.assertGreater(part.tax, whole.tax)
        self.assertLess(part.least, whole.least)

    def test_the_page_says_what_is_counted(self):
        def card(given):
            return my_plan.summary_card(my_plan.tracks(self.series, given, 67)[0], given, 67, nok)
        self.assertIn('counts all of the 500000 kr you have saved yourself today as paid in, with no gain yet',
                      card(self.given))
        self.assertIn('counts 300000 kr as paid in for the 500000 kr', card(self.given | {'paid_in': 300000}))
        self.assertNotIn('as paid in', card(self.given | {'saved': 0}))

    def test_it_is_read_from_the_file_only_when_it_makes_sense(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'goal.json'
            for value, kept in ((250000, 250000), (0, 0), (-1, None), ('5', None), (None, None)):
                path.write_text(json.dumps({'paid_in': value}), encoding='utf-8')
                self.assertEqual(goal.load(path, TODAY).get('paid_in'), kept, value)
            path.write_text('{}', encoding='utf-8')
            self.assertEqual(goal.load(path, TODAY), goal.DEFAULTS)


def daily(count, start=date(2015, 1, 1)):
    return [Close(start + timedelta(days=i), 100 + (i * 7 % 13)) for i in range(count)]


class OverlapTest(unittest.TestCase):
    def test_groups_chain_and_touching_windows_do_not_overlap(self):
        self.assertEqual(overlap_groups([(20, 25), (0, 5), (5, 10), (9, 14), (13, 18)]), [[1], [2, 3, 4], [0]])
        self.assertEqual(overlap_groups([]), [])
        self.assertEqual(overlap_groups([(0, 9), (1, 2), (8, 12)]), [[0, 1, 2]])  # a short one inside a long one

    def test_the_interval_uses_the_groups_and_the_share_every_event(self):
        changes = [0.1, 0.1, -0.1, 0.1] * 5
        pairs = [(i // 2 * 10, i // 2 * 10 + 5) for i in range(20)]
        s = summarize(changes, windows=pairs)
        self.assertEqual((s.n, s.rises, s.groups, s.share), (20, 15, 10, 0.75))
        self.assertEqual((s.ci_low, s.ci_high), wilson_interval(7.5, 10))
        alone = summarize(changes, windows=[(i * 10, i * 10 + 5) for i in range(20)])
        self.assertEqual(alone[:-1], summarize(changes)[:-1])  # no overlap: exactly as before
        with self.assertRaises(ValueError):
            summarize(changes, windows=pairs[:-1])

    def test_a_study_of_one_crowded_month_is_too_few(self):
        closes = daily(400)
        crowded = [Event(f'e{i}', closes[100 + i].on) for i in range(12)]
        spread = [Event(f'e{i}', closes[20 * i].on) for i in range(12)]
        [few] = run_study(crowded, closes, horizons=(20,))
        self.assertEqual((few.events.n, few.events.groups, few.events.share), (12, 1, None))
        self.assertIn('n=12 in 1 separate period,', format_result(few))
        [enough] = run_study(spread, closes, horizons=(20,))
        self.assertEqual((enough.events.groups, enough.events.too_few), (12, False))
        self.assertNotIn('separate', format_result(enough))

    def preds(self, gap):
        return [calibration.Prediction(str(i), 5, 9, 0.7, 0.5, i % 4 < 2, 0.1,
                                       (i // 2 * 20 + i % 2 * gap, i // 2 * 20 + i % 2 * gap + 5)) for i in range(40)]

    def test_the_bootstrap_draws_whole_groups(self):
        alone, paired = self.preds(10), self.preds(2)
        bare = [p._replace(window=None) for p in alone]
        self.assertEqual(calibration.bootstrap_diff(alone), calibration.bootstrap_diff(bare))
        # Also when they arrive in another order (review round 41).
        self.assertEqual(calibration.bootstrap_diff(alone[::-1]), calibration.bootstrap_diff(bare[::-1]))
        self.assertEqual((len(calibration.separate(alone)), len(calibration.separate(paired))), (40, 20))
        diff, low, high = calibration.bootstrap_diff(paired)
        same, narrow_low, narrow_high = calibration.bootstrap_diff(alone)
        self.assertEqual(diff, same)
        self.assertGreater(high - low, narrow_high - narrow_low)

    def test_the_scorecard_judges_and_corrects_by_groups(self):
        crowded = [p._replace(window=(0, 5)) for p in self.preds(10)]
        cell = scorecard.comparison(crowded, 0.95)
        self.assertEqual((cell['n'], cell['groups'], cell['status']), (40, 1, 'too few'))
        self.assertEqual(scorecard.confidence_for([self.preds(10), self.preds(2), crowded]), 1 - 0.05 / 2)

    def test_the_walk_forward_carries_its_windows(self):
        closes = daily(700)
        events = [Event(f'e{i}', closes[30 * i].on) for i in range(20)]
        for pred in calibration.walk_forward(events, closes, 60):
            self.assertEqual((pred.window[1] - pred.window[0]).days, 60)

    def test_round_41_eight_overlapping_outcomes_are_not_eight_examples(self):
        closes = daily(700)
        crowded = [Event(f'e{i}', closes[i].on) for i in range(10)] + [Event('late', closes[300].on)]
        self.assertEqual(calibration.walk_forward(crowded, closes, 20), [])
        spread = [Event(f'e{i}', closes[20 * i].on) for i in range(10)] + [Event('late', closes[300].on)]
        self.assertEqual(calibration.walk_forward(spread, closes, 20)[-1].n, 10)

    def test_round_41_the_backtest_page_does_not_judge_one_group(self):
        crowded = [p._replace(window=(0, 5)) for p in self.preds(10)]
        with patch.object(backtest, 'walk_forward', return_value=crowded):
            text = backtest.build()
        self.assertIn('| 40 (1 separate) |', text)
        self.assertIn('too few to compare', text)
        self.assertIn('there are 0 comparisons', text)

    def test_an_older_prediction_log_still_loads(self):
        columns = predictions.COLUMNS
        self.assertEqual(columns[-1], 'groups')
        self.assertEqual(predictions.from_csv(','.join(columns[:-1]) + '\n'), [])
        self.assertEqual(predictions.from_csv(','.join(columns) + '\n'), [])


class RunCheckTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in ('reports', 'data/prices'):
            (self.root / name).mkdir(parents=True)
        day = TODAY.isoformat()
        for name in ('latest', day):
            self.write(f'reports/{name}.md', f'# Daily market brief, {day}\n\nNot advice.\n')
        self.write('reports/scorecard.md', f'# Scorecard\n\nGenerated {day}.\n')
        self.write('reports/prediction-log.md', f'# Prediction log, {day}\n')
        self.write('reports/ceo-exit.md', f'# Exits\n\nGenerated {day}; prices to {day}.\n')
        self.write('data/radar.json', json.dumps({'date': day, 'categories': []}))
        for asset in ('brent', 'wti', 'henry_hub', 'usd_nok'):
            self.prices(asset, 3)

    def write(self, name, text):
        (self.root / name).write_text(text, encoding='utf-8')

    def prices(self, asset, age):
        self.write(f'data/prices/{asset}.csv', f'date,value\n{TODAY - timedelta(days=age)},50\n')

    def run_check(self, failed=()):
        return check_run.run(TODAY, failed, '77', self.root)

    def test_a_whole_run_has_no_label(self):
        self.assertEqual(self.run_check(), (None, []))
        self.assertNotIn('Partial', (self.root / 'reports/latest.md').read_text(encoding='utf-8'))
        self.assertFalse(check_run.may_publish('77', self.root))  # failed later on: not published as whole

    def test_no_commit_without_todays_brief(self):
        self.write('reports/latest.md', '# Daily market brief, 2026-06-19\n')
        self.assertIn('latest.md', self.run_check()[0])
        self.assertFalse((self.root / check_run.STATUS).exists())

    def test_each_old_output_is_named(self):
        for name, text, said in (('reports/scorecard.md', '# Scorecard\n\nGenerated 2026-06-19.\n', 'scorecard'),
                                 ('reports/prediction-log.md', '# Prediction log, 2026-06-18\n', 'Live log'),
                                 ('reports/ceo-exit.md', '# Exits\n', 'CEO exits'),
                                 ('data/radar.json', '{"date": "2026-06-19"}', 'radar'),
                                 ('data/radar.json', '[', 'radar')):
            before = (self.root / name).read_text(encoding='utf-8')
            self.write(name, text)
            stop, found = self.run_check()
            self.assertIsNone(stop)
            self.assertEqual(len(found), 1, found)
            self.assertIn(said, found[0])
            self.write(name, before)

    def test_round_41_old_share_prices_in_a_new_report_are_named(self):
        self.write('reports/ceo-exit.md', f'# Exits\n\nGenerated {TODAY}; prices to {TODAY - timedelta(days=30)}.\n')
        self.assertIn('share prices behind the CEO exits page stop on 2026-05-21', self.run_check()[1][0])

    def test_round_41_an_approval_keeps_the_label_and_hides_the_old_verdict(self):
        status = {'date': '2026-06-20', 'run_id': '1-1', 'problems': [check_run.FAILED['scorecard']]}
        for given, scores in ((['--keep-status'], 'no-scorecard-today'), ([], 'scorecard.json')):
            with patch.object(check_run, 'load_status', return_value=status), \
                    patch.object(daily_report, 'REPORTS', self.root / 'reports'), \
                    patch.object(daily_report, 'write_radar_data') as radar, \
                    patch.object(daily_report, 'build', return_value='# Daily market brief, 2026-06-20\n') as made, \
                    contextlib.redirect_stdout(io.StringIO()):
                daily_report.main(['--today', '2026-06-20', *given])
            for call in (made, radar):
                self.assertEqual(call.call_args.kwargs['scorecard_path'].name, scores)
            text = (self.root / 'reports/latest.md').read_text(encoding='utf-8')
            self.assertEqual(check_run.LABEL in text, bool(given))

    def test_all_prices_equally_old_is_still_old(self):
        for asset, age in (('brent', 15), ('wti', 15), ('henry_hub', 15), ('usd_nok', 8)):
            self.prices(asset, age)
        self.assertEqual(len(self.run_check()[1]), 4)
        for asset, age in (('brent', 14), ('wti', 14), ('henry_hub', 14), ('usd_nok', 7)):
            self.prices(asset, age)
        self.assertEqual(self.run_check()[1], [])

    def test_the_label_is_written_once_and_removed_by_a_whole_run(self):
        for _ in range(2):
            self.run_check(['scorecard', 'prices'])
        text = (self.root / 'reports/latest.md').read_text(encoding='utf-8')
        self.assertEqual(text.count(check_run.LABEL), 1)
        self.assertTrue(text.startswith(f'# Daily market brief, {TODAY}\n\n{check_run.LABEL} At least one price'))
        self.assertTrue(check_run.may_publish('77', self.root))
        self.assertFalse(check_run.may_publish('78', self.root))
        self.assertFalse(check_run.may_publish('', self.root))
        self.run_check()
        self.assertNotIn(check_run.LABEL, (self.root / 'reports/latest.md').read_text(encoding='utf-8'))

    def test_the_site_shows_the_label_on_every_page_once(self):
        self.run_check(['scorecard'])
        out = self.root / 'site'
        build_site.build(out, self.root / 'reports', self.root / 'none.json', self.root)
        self.assertIn('Partial update 2026-06-20. The scorecard could not be rebuilt',
                      (out / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('Partial update', (out / '_layouts/calibration.html').read_text(encoding='utf-8'))
        self.assertNotIn('Partial update', (out / '_layouts/brief.html').read_text(encoding='utf-8'))
        self.assertIn('Partial update', (out / 'brief.md').read_text(encoding='utf-8'))
        self.run_check()
        build_site.build(out, self.root / 'reports', self.root / 'none.json', self.root)
        self.assertNotIn('Partial update', (out / 'index.html').read_text(encoding='utf-8'))

    def test_the_wider_check_measures_share_prices_against_today(self):
        text = (ROOT / 'scripts/check_outputs.py').read_text(encoding='utf-8')
        self.assertNotIn('newest', text)
        ends = re.findall(r'\(prices to (\d{4}-\d\d-\d\d)\)', (ROOT / 'reports/tech-shock.md').read_text(encoding='utf-8'))
        last = date.fromisoformat(max(ends))
        for days, old in ((0, False), (60, True)):
            now = datetime(last.year, last.month, last.day, tzinfo=timezone.utc) + timedelta(days=days)
            self.assertEqual(any('stops long before' in line for line in check_outputs.check(now)), old, days)


class WorkflowTest(unittest.TestCase):
    text = (ROOT / '.github/workflows/fetch-prices.yml').read_text(encoding='utf-8')
    pages = (ROOT / '.github/workflows/pages.yml').read_text(encoding='utf-8')

    def test_the_brief_is_written_after_the_scorecard_and_checked_before_the_commit(self):
        order = [self.text.index(part) for part in (
            'python scripts/scorecard.py --today "$RUN_DATE"', 'python scripts/daily_report.py',
            'python scripts/prediction_log.py', 'python scripts/check_run.py --today', 'git commit')]
        self.assertEqual(order, sorted(order))
        self.assertEqual(self.text.count('python scripts/daily_report.py'), 1)  # no earlier brief on an old scorecard
        self.assertLess(self.text.index('rm -f reports/latest.md "reports/$RUN_DATE.md" data/radar.json'), order[0])
        check = next(line for line in self.text.splitlines() if 'check_run.py --today' in line)
        self.assertNotIn('||', check)

    def test_one_failed_source_does_not_stop_the_rest(self):
        for name in ('Fetch prices', 'Fetch stock prices', 'Fetch headlines', 'Fetch SEC'):
            step = self.text.split(f'- name: {name}')[1].split('- name:')[0]
            self.assertIn('continue-on-error: true', step, name)

    def test_the_site_is_gated_after_a_failed_run(self):
        self.assertIn('--publish-after "$RUN_ID"', self.pages)
        self.assertIn("workflow_run.conclusion != 'success'", self.pages)
        build = self.pages.split('\n  build:')[1]
        self.assertIn('ref: ${{ needs.gate.outputs.commit }}', build)
        self.assertIn('workflow_run.run_attempt', self.pages)
        self.assertIn("needs: gate\n    if: needs.gate.outputs.publish == 'true'", build.replace('\r', ''))

    def test_a_failed_scorecard_leaves_no_old_verdict(self):
        self.assertIsNone(daily_report.load_track_record(daily_report.REPORTS / 'no-scorecard-today'))
        self.assertIn('track=(--no-track-record)', self.text)


if __name__ == '__main__':
    unittest.main()
