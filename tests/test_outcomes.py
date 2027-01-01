import argparse
from datetime import date, timedelta
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/ux-spine/scripts'))
import outcomes as o


class Outcomes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        p = patch.object(o, 'ROOT', self.path/'ledger')
        p.start()
        self.addCleanup(p.stop)
        self.today = date.today()

    def event(self,state='review',source='review',project='secret1',**kw):
        fields = dict(task='secretTask', issue=None if state=='review' else 'secretIssue',
                      proof='secretProof'+state, stage='delivery', topic='visual', state=state,
                      source=source, version='0.4', cohort='live', measure=None, control=False,
                      comparable=False)
        fields.update(kw)
        return o.record(self.path/project, argparse.Namespace(**fields))

    def test_scope_replay_history_and_zero(self):
        self.assertEqual(self.event(),'recorded')
        self.assertEqual(self.event(),'duplicate')
        self.event(project='secret2', cohort='history')
        result = o.plan(self.today)
        self.assertEqual(result['live']['reviewed_tasks'],1)
        self.assertEqual(result['live']['changed_issues'],0)
        self.assertEqual(result['retrospective']['reviews'],1)
        self.assertEqual(len(list(o.ROOT.glob('*/events.db'))),2)
        for f in o.ROOT.glob('*/events.db'):
            self.assertNotIn(b'secret',f.read_bytes())
        self.assertNotIn('secret',str(result))
        self.assertEqual(o.plan(self.today-timedelta(days=1))['live']['reviews'],0)

    def test_proof_and_state(self):
        self.event()
        self.event('found')
        with self.assertRaises(ValueError):
            self.event('verified','test',control=True)
        self.event('fixed','change')
        with self.assertRaises(ValueError):
            self.event('verified','test')
        with self.assertRaises(ValueError):
            self.event('verified','test',proof='secretProoffixed',control=True)
        self.event('verified','render',control=True)
        self.assertEqual(o.plan(self.today)['live']['effects'],{'unknown':1})
        self.event('regressed','feedback')
        self.assertEqual(o.plan(self.today)['live']['open_all'],{'regressed':1})
        self.assertIn('退化',o.plan(self.today)['priorities'][0])

    def test_user_data(self):
        self.event()
        self.event('missed','test')
        self.event('fixed','change')
        self.event('verified','render',control=True)
        measure = ['failure','2021-01-01','2021-01-02','2021-01-03','2021-01-04',2,4,2,8]
        with self.assertRaises(ValueError):
            self.event('impact','analytics',measure=measure)
        self.event('impact','analytics',measure=measure,comparable=True)
        self.assertEqual(o.plan(self.today)['live']['effects'],{'better':1})
        for index, val in [(3,'2021-01-02'),(4,'2021-01-06'),(6,0),(5,5),(7,-1)]:
            invalid=measure.copy()
            invalid[index]=val
            with self.assertRaises(ValueError):
                o.measure(invalid,self.today)

    def test_no_cross_scope_or_invented_evidence(self):
        self.event()
        with self.assertRaises(ValueError):
            self.event('found', project='another')
        with self.assertRaises(ValueError):
            self.event('missed',source='review')
        with self.assertRaises(ValueError):
            self.event('found',cohort='history')
        with self.assertRaises(ValueError):
            self.event('found',proof=' ')

    def test_known_task_current_project_only(self):
        self.event()
        self.event('found')
        self.event('fixed','change')
        for project,task in [('secret1','another'),('other','secretTask')]:
            self.assertFalse(o.status(self.path/project,task)['stages'])
        self.assertEqual(o.status(self.path/'secret1','secretTask','secretIssue'),
                         dict(stages=['delivery'],latest={'fixed':1}))
        self.assertFalse(o.status(self.path/'secret1','secretTask','other')['latest'])
        self.assertEqual(o.plan(self.today)['live']['application'],
                         dict(review_findings=1,accepted_or_implemented=1,implemented=1))

    def test_no_writes_on_empty_plan(self):
        self.assertFalse(o.plan(self.today)['live']['reviews'])
        self.assertFalse(o.ROOT.exists())
