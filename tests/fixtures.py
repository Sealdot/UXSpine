"""Virtual records only. Keep real material outside the distributable."""
import json
from pathlib import Path

def write(root, m, r, raw):
    root = Path(root)
    (root/'raw').mkdir(parents=True, exist_ok=False)
    for path, doc in [('manifest.json', m), ('review.json', r), ('raw/entries.json', raw)]:
        (root/path).write_text(json.dumps(doc, ensure_ascii=False, indent=2)+'\n', encoding='utf8')

def fixture():
    m = dict(batch='trial-1', product='折页工作室', platform='桌面演示', version='v1', date='2026-12-30',
             mode='交付', independent=0, task='从历史选中一项，修改后继续原项目', done='目标与项目编号一致，副本可区分',
             limits='虚构样例，仅演示记录格式。未测多设备。', next='先补跨设备复验，再决定是否开放同步。')
    evidence = [dict(id='E1', version='v1', kind='图像', at='图 1 · 确认窗', fact='窗口只有正文与保存按钮'),
                dict(id='E2', version='v1', kind='运行', at='用例 2 · 离线夹具', fact='列表展开可选旧项，两个同名项目修改后各自保存')]
    objects = [dict(id='O1',name='稿件',owner='项目 · 稿件 ID', create='工作室新建', find='历史展开全部',
                    manage='项目资料库', resume='历史选中继续', result='项目内查版本', links='最近项与历史使用同一 ID',evidence=['E2'])]
    raw = [dict(id='F'+str(i),method=method,text=t,at='示例第'+str(i)+'行') for i,(method,t) in enumerate([
        ('任务','同名稿的提交窗没有项目名'),('归属','同名正文下缺少区分目标的线索'),('视觉','提交窗缺少保存去向层级'),
        ('逻辑','多设备同时修改可能覆盖'),('归属','只能继续最近项'),('设计','在资料库增加只读版本预览')],1)]
    issues = []
    def add(number, title, sources, evidence, state, action, why, trigger, effect, test, high=False):
        issues.append(dict(id='I'+str(number),title=title,raw=['F'+str(i) for i in sources],object='O1',evidence=evidence,
                           state=state,action=action,reason=why,trigger=trigger,effect=effect,test=test,high=high))
    add(1,'同名稿难核对目标',[1,2],['E1','E2'],'已证实','建议先做','两次写入均正确，仅提交前缺线索','不同项目同文','看不到所属项目','提交前显示项目与稿件编号')
    add(2,'保存去向的视觉层级',[3],['E1'],'待核','排期','目前仅有静态图','打开确认窗','难快速扫读','比较长标题与小窗口')
    add(3,'并发覆盖风险',[4],['E2'],'待核','待复验','单机不能证明并发结果','两设备离线修改','可能需重做','断线重连核对两个版本',True)
    add(4,'只能继续最近项',[5],['E2'],'已排除','接受现状','展开全部可选旧项','历史列表','担心旧项不可达','展开后选择第四项')
    add(5,'版本预览',[6],['E2'],'设计提议','暂缓','优先明确提交目标','浏览历史','减少打开次数的假设','预览不改变当前稿')
    return m,dict(evidence=evidence,objects=objects,issues=issues,checks=[],top=['I1','I3']),raw

if __name__ == '__main__':
    write(Path(__file__).resolve().parents[1]/'examples/studio',*fixture())
