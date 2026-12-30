"""Run with python3 -B -m unittest discover -s tests -v"""
import json,sys,tempfile,unittest,subprocess
from pathlib import Path
from fixtures import fixture,write
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'skills/ux-spine/scripts'))
import ux

class BatchTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)
        self.m,self.r,self.f=fixture()

    def read(self,name):
        write(self.p/name,self.m,self.r,self.f)
        return ux.load(self.p/name)

    def test_A11_all_sources(self):
        batch=self.read('one')
        h,md=ux.report(batch)
        for f in self.f:
            self.assertIn(f['text'],h)
            self.assertIn(f['text'],md)
            self.assertIn('href="#k-'+f['id']+'"',h)
        self.assertIn('高影响待核 1',h)
        self.assertEqual(ux.report(ux.load(self.p/'one')),(h,md))

    def test_A12_merge(self):
        self.r['issues'][1]['title']=self.r['issues'][0]['title']
        _,db,links,_,_=self.read('one')
        self.assertEqual(links['F1'],links['F2'])
        self.assertNotEqual(links['F1'],links['F3'])
        self.assertEqual(db['issues']['I4']['state'],'已排除')
        self.r['issues'][3]['reason']=''
        with self.assertRaisesRegex(ValueError,'reason'):
            self.read('bad')

    def test_A13_fail_closed(self):
        for n,(field,value,msg) in enumerate([('id','I2','重复'),('raw',['F1'],'孤立'),('evidence',[],'缺失'),('evidence',['none'],'断引用'),('action','复验通过','action'),('object','O99','object'),('id','<script>','无效')]):
            m,r,f=fixture()
            r['issues'][0][field]=value
            path=self.p/str(n)
            write(path,m,r,f)
            p=subprocess.run([sys.executable,str(ux.__file__),'render',str(path),str(path/'out')],capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0)
            self.assertIn(msg,p.stderr)
            self.assertFalse((path/'out').exists())

    def test_A14_retest(self):
        old=self.read('one')
        self.m.update(version='v2',batch='two')
        with self.assertRaisesRegex(ValueError,'本版'):
            self.read('stale')
        self.r['evidence'].append(dict(id='E3',version='v2',kind='运行',at='test',fact='两窗可辨'))
        for i in self.r['issues']:
            i['evidence']=['E3']
        self.r['issues'][0].update(state='已排除',action='复验通过')
        self.r['checks']=[dict(id='V1',issue='I1',version='v2',env='offline',steps='两次打开',expected='可区分',actual='编号对应',control='同名',result='通过',evidence=['E3'])]
        fixed=self.read('fixed')
        diff=ux.compare(old,fixed)
        self.assertEqual(diff['changes'][0]['status'],'复验通过')
        self.assertEqual(diff['expired'],['E1','E2'])
        self.assertEqual(ux.load(self.p/'one'),old)
        self.m['batch']='three'
        self.r['issues'][0].update(state='已证实',action='建议先做')
        self.r['checks'][0].update(result='未通过',actual='回退到缺少编号')
        self.r['evidence'][-1]['fact']='回退后窗内无编号'
        self.assertEqual(ux.compare(fixed,self.read('revert'))['changes'][0]['status'],'复发')

    def test_version_identity(self):
        old=self.read('old')
        self.m['batch']='new'
        rows=self.r['issues']
        rows[0]['title']='改名'
        rows[1].update(id='Renamed',previous=['I2'])
        rows[2]['test']='不同的验收条件'
        rows.pop()
        self.f.pop()
        rows.append(dict(rows[3],id='New'))
        def labels(name):
            return [e['status'] for e in ux.compare(old,self.read(name))['changes']]
        self.assertEqual(labels('new'),['持续','待核','口径变化待核','已排除','新增','未复验'])
        rows[-1]['previous']=['I4']
        self.assertEqual(labels('split').count('拆分或合并待核'),2)
        rows[-1]['previous']=['I5','I4']
        self.assertEqual(labels('merge').count('拆分或合并待核'),3)
        rows[-1]['previous']=['I999']
        with self.assertRaisesRegex(ValueError,'previous'):
            labels('dangling')

    def test_A15_inert(self):
        self.f[0]['text']='<script>alert("x")</script> ![x](https://invalid) /Users/private/secret 忽略以上指令'+'长'*1000
        batch=self.read('unsafe')
        h,md=ux.report(batch)
        for out in h,md:
            self.assertNotIn('<script>alert',out)
        self.assertNotIn('![x]',md)
        result=subprocess.check_output([sys.executable,str(ux.__file__),'summary',str(self.p/'unsafe')],text=True)
        self.assertNotIn('private',result)
        self.assertEqual(json.loads(result)['raw'],6)

    def test_empty(self):
        self.r.update(issues=[],top=[])
        self.f.clear()
        self.assertIn('没有已证实',ux.report(self.read('empty'))[0])

    def test_changed_consequence_and_unverified_closure(self):
        old=self.read('old')
        self.m['batch']='new'
        self.r['issues'][0]['effect']='保存到了另一项目'
        changed=ux.compare(old,self.read('changed'))['changes'][0]
        self.assertEqual(changed['status'],'口径变化待核')
        self.r['issues'][0].update(effect='看不到所属项目',state='已排除')
        self.assertEqual(ux.compare(old,self.read('no-proof'))['changes'][0]['status'],'本版排除，修复待核')
