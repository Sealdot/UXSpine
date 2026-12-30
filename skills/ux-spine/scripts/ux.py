"""UXSpine batch checks and offline reports. Python 3.9+."""
import argparse
import json
import os
import re
import sys
from collections import Counter
from html import escape
from pathlib import Path

STATES = ['已证实', '待核', '已排除', '设计提议']
ACTIONS = ['建议先做', '排期', '暂缓', '接受现状', '待复验', '复验通过']
FIELDS = {
    'objects': 'name owner create find manage resume result links',
    'evidence': 'version kind at fact',
    'raw': 'method at text',
    'issues': 'title object trigger effect test state action reason',
    'checks': 'issue version env steps expected actual control result'
}
LABELS = dict(name='对象', owner='管理归属', create='创建', find='任意找回', manage='完整管理', resume='继续',
              result='结果', links='其他入口', trigger='触发', effect='影响', test='验收', reason='理由与反证',
              env='前提与环境', steps='步骤', expected='预期', actual='实得', control='对照与限制', version='版本')

def require(ok, path):
    if not ok:
        raise ValueError(path)

def keys(pairs):
    out = {}
    for k,v in pairs:
        require(k not in out, '重复字段 '+k)
        out[k] = v
    return out

def strings(row, fields, at):
    require(isinstance(row,dict), at+' 应为对象')
    for key in fields.split():
        require(isinstance(row.get(key),str) and row[key].strip(), at+'.'+key+' 应为非空文本')

def valid_id(s):
    return isinstance(s,str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',s)

def refs(row, key, target, at, optional=False):
    values = row.get(key)
    require(isinstance(values,list) and (values or optional), at+'.'+key+' 引用缺失')
    for value in values:
        require(valid_id(value) and value in target, f'{at}.{key} 断引用 {value}')
    require(len(values)==len(set(values)), at+'.'+key+' 重复引用')
    return values

def load(root):
    def read(file):
        p = root/file
        require(p.resolve()==root.resolve()/file, file+' 不允许链接')
        return json.loads(p.read_text(encoding='utf8'),object_pairs_hook=keys)
    m,r = read('manifest.json'),read('review.json')
    strings(m,'batch product platform version date mode task done limits next','manifest')
    require(valid_id(m['batch']), 'manifest.batch')
    require(m['mode'] in ['设计','交付'],'manifest.mode')
    require(type(m.get('independent')) is int and m['independent']>=0,'manifest.independent')
    require(isinstance(r,dict),'review')
    r['raw'] = read('raw/entries.json')
    db,seen = {},set()
    for table, fields in FIELDS.items():
        db[table] = {}
        rows=r.get(table)
        require(isinstance(rows,list),table+' 应为数组')
        if table in ['objects','evidence']:
            require(rows,table+' 不能为空')
        for n,row in enumerate(rows):
            strings(row,'id '+fields,f'{table}[{n}]')
            key=row['id']
            require(valid_id(key) and key not in seen,table+' 无效或重复 ID '+key)
            seen.add(key)
            db[table][key]=row
    ev,issues=db['evidence'],db['issues']
    for key,e in ev.items():
        require(e['kind'] in ['需求','图像','源码','运行','反馈','材料'],key+'.kind')
    for key,obj in db['objects'].items():
        refs(obj,'evidence',ev,key)
    latest={}
    for key,v in db['checks'].items():
        require(v['issue'] in issues,key+'.issue')
        require(v['result'] in ['通过','未通过','待核'],key+'.result')
        items=[ev[i] for i in refs(v,'evidence',ev,key)]
        require(all(e['version']==v['version'] for e in items),key+'.evidence 版本冲突')
        if v['result']!='待核':
            require(any(e['kind']=='运行' for e in items),key+'.result 需要同版运行证据')
        if v['version']==m['version']:
            latest[v['issue']]=v
    dest={key:[] for key in db['raw']}
    for key,i in issues.items():
        require(i['object'] in db['objects'],key+'.object')
        for f in refs(i,'raw',dest,key):
            dest[f].append(key)
        items=[ev[j] for j in refs(i,'evidence',ev,key) if ev[j]['version']==m['version']]
        require(i['state'] in STATES and type(i.get('high')) is bool,key+'.state/high')
        require(i['action'] in ACTIONS,key+'.action')
        if i['state'] in ['已证实','已排除']:
            require(any(e['kind']!='需求' for e in items),key+'.evidence 缺本版事实')
        check=latest.get(key,{})
        if i['action']=='复验通过':
            require(check.get('result')=='通过' and i['state']=='已排除',key+'.action 需要本版通过且已排除')
            require(any(j in i['evidence'] and ev[j]['kind']=='运行' for j in check['evidence']),
                    key+'.evidence 需引用本次通过的运行证据')
        if check.get('result')=='未通过':
            require(i['state']!='已排除',key+'.state 与复验冲突')
        if 'previous' in i:
            ids=i['previous']
            require(isinstance(ids,list) and ids and all(map(valid_id,ids)) and len(ids)==len(set(ids)),key+'.previous')
    for f,links in dest.items():
        require(links,'孤立原稿 '+f)
    top=refs(r,'top',issues,'review',optional=not issues)
    require(len(top)<=3,'review.top 最多 3 项')
    return m,db,dest,latest,top

def compare(old,new):
    a,prev,_,_,_=old
    b,cur,_,_,_=new
    require(all(a[k]==b[k] for k in ('product','platform')) and a['batch']!=b['batch'],'批次相同或产品/端不符')
    before=prev['issues']
    used=Counter()
    lines=[]
    for key,i in cur['issues'].items():
        sources=i.get('previous',[key] if key in before else [])
        require(key not in before or key in sources,key+'.previous 不得重用其他编号')
        for source in sources:
            require(source in before,key+'.previous 无前版问题 '+source)
            used[source]+=1
        for source in sources or [None]:
            prior=before.get(source)
            if not prior:
                label='新增'
            elif any(prior[field]!=i[field] for field in ('object','test','trigger','effect')):
                label='口径变化待核'
            elif i['action']=='复验通过':
                label='复验通过'
            elif i['state']=='待核':
                label='待核'
            elif i['state']=='已证实':
                if prior['action']=='复验通过':
                    label='复发'
                elif prior['state']=='已证实':
                    label='持续'
                else:
                    label='本版证实'
            elif i['state']=='已排除' and prior['state']=='已证实':
                label='本版排除，修复待核'
            else:
                label=i['state']
            lines.append(dict(old=source,current=key,status=label))
    for key in before:
        if key not in used:
            lines.append(dict(old=key,current=None,status='未复验'))
    for row in lines:
        if used[row['old']]>1 or len(cur['issues'].get(row['current'],{}).get('previous',[]))>1:
            row['status']='拆分或合并待核'
    return dict(batches=[a['batch'],b['batch']],changes=lines,
                expired=[k for k,e in prev['evidence'].items() if e['version']!=b['version']])

def report(batch):
    m,d,dest,latest,top=batch
    issues=d['issues']
    counts=Counter(i['state'] for i in issues.values())
    risks=[k for k,i in issues.items() if i['state']=='待核' and i['high']]
    h,md=[],[]
    def clean(value):
        return escape(str(value),quote=True)
    def literal(value):
        return ''.join('&#'+str(ord(c))+';' if c in r'\`*_{}[]()#+.!|<>~&:-@$' else c for c in str(value).replace('\n',' '))
    def line(s,level=0):
        tag='h'+str(level) if level else 'p'
        h.append('<'+tag+'>'+clean(s)+'</'+tag+'>')
        md.append(('#'*level+' ' if level else '')+literal(s))
    def links(title,ids):
        if ids:
            h.append('<p>'+title+'　'+' '.join('<a href="#k-'+k+'">'+k+'</a>' for k in ids)+'</p>')
            md.append(title+'　'+' '.join(ids))
    def heading(key,title):
        h.append('<h3 id="k-'+key+'">'+key+' · '+clean(title)+'</h3>')
        md.append('### '+key+' · '+literal(title))
    def fields(row,names):
        for f in names.split():
            line(LABELS[f]+'　'+row[f])
    line('UXSpine   /   '+m['batch']+'   ·   '+m['date'])
    line(m['product']+' · '+m['mode']+'审阅',1)
    line(m['platform']+' / '+m['version']+'　'+('独立回稿 '+str(m['independent']) if m['independent'] else '单次分项自审 · 独立回稿 0'))
    line('任务　'+m['task']+'　完成条件　'+m['done'])
    line('范围限制　'+m['limits'])
    line('　·　'.join(f'{s} {counts[s]}' for s in STATES)+f'　·　原稿 {len(dest)} / {len(dest)}')
    if not counts['已证实']:
        line('本批次没有已证实问题。')
    h.append('<section>')
    line('建议下一步',2)
    line(m['next'])
    for k in top:
        i=issues[k]
        links(i['state'],[k])
        line(i['title']+' · '+i['reason'])
    line('高影响待核 '+str(len(risks)))
    links('优先补测',risks)
    h.append('</section>')
    line('产品分工',2)
    for k,o in d['objects'].items():
        heading(k,o['name'])
        fields(o,'owner create find manage resume result links')
        links('证据',o['evidence'])
    line('问题与复验',2)
    h.append('<div class="tools"><input type="search" aria-label="搜索问题" placeholder="搜索问题、证据或原稿"><select aria-label="筛选状态"><option value="">全部状态</option>'+''.join('<option>'+s+'</option>' for s in STATES)+'</select><span role="status"></span></div>')
    for k,i in issues.items():
        h.append('<article data-state="'+i['state']+'">')
        heading(k,i['title'])
        line(i['state']+' · '+i['action']+(' · 高影响' if i['high'] else ''))
        fields(i,'trigger effect test reason')
        links('对象',[i['object']])
        links('原稿',i['raw'])
        links('证据',i['evidence'])
        if i.get('previous'):
            line('前版编号　'+' '.join(i['previous']))
        for t,v in d['checks'].items():
            if v['issue']==k:
                heading(t,'复验 · '+v['result'])
                fields(v,'version env steps expected actual control')
                links('复验证据',v['evidence'])
        h.append('<details><summary>展开来源与反证</summary>')
        for f in i['raw']:
            h.append('<p>'+f+'　'+clean(d['raw'][f]['text'])+'</p>')
        for e in i['evidence']:
            h.append('<p>'+e+'　'+clean(d['evidence'][e]['fact'])+'</p>')
        h.append('</details></article>')
    line('原稿去向',2)
    for f,x in d['raw'].items():
        heading(f,x['method']+' · '+x['at'])
        line(x['text'])
        links('去向',dest[f])
    line('证据索引',2)
    for k,e in d['evidence'].items():
        heading(k,e['kind']+' · '+e['version']+' · '+e['at'])
        line(('旧版证据，需重核　' if e['version']!=m['version'] else '')+e['fact'])
    return HEAD+'\n'.join(h)+TAIL, '\n\n'.join(md)+'\n'

HEAD = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>UXSpine · 产品审阅</title>
<style>
*{box-sizing:border-box}body{background:#f6f7f3;color:#1e3234;max-width:850px;margin:0 auto;padding:4vw 5vw 80px;overflow-wrap:anywhere;font:16px/1.65 system-ui}
p{margin:.45em 0}body>p:first-child,h2,a,summary{color:#146455}h1{font-size:clamp(25px,4vw,38px);line-height:1.25}
h2{margin:1.7em 0 .6em;font-size:21px}h3{margin:1.2em 0 .6em;font-size:18px;scroll-margin-top:1em}section h2,article>h3:first-child{margin-top:0}
section,article{margin:16px 0;background:white;padding:clamp(14px,3vw,26px);border-radius:15px;border:1px solid #dce1d7}
section{background:#e2efe5}article[data-state=待核]{border-left:4px solid #c78a48}
a{padding:3px 5px}summary{cursor:pointer}details{padding-top:12px;border-top:1px solid #eee}
.tools{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
input,select{min-width:0;max-width:100%;border:1px solid #adbab6;border-radius:8px;font:inherit;padding:7px;background:white;color:inherit}
input{flex:1 1 220px}:target{background:#ffe798}
</style><body>"""
TAIL = """<script>
const q=document.querySelector('input'),s=document.querySelector('select'),rows=[...document.querySelectorAll('article')];
function filter(){
 let n=0;
 for(const r of rows){
 r.hidden=!!((s.value&&r.dataset.state!==s.value)||!r.textContent.toLowerCase().includes(q.value.toLowerCase().trim()));
 if(!r.hidden)n++}
 document.querySelector('[role=status]').textContent=n+' / '+rows.length+' 项'
}
q.oninput=s.onchange=filter;filter()
document.addEventListener('click',e=>{if(e.target.closest('a')){q.value=s.value='';filter()}})
</script></body></html>"""

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='cmd',required=True)
    for name in ['check','render','compare','summary']:
        p=commands.add_parser(name)
        p.add_argument('batch',type=Path)
        if name=='compare':
            p.add_argument('new',type=Path)
        if name=='render':
            p.add_argument('output',type=Path)
    args=parser.parse_args()
    os.umask(0o077)
    batch=load(args.batch)
    if args.cmd=='compare':
        result=compare(batch,load(args.new))
    elif args.cmd=='render':
        html,md=report(batch)
        args.output.mkdir(parents=True,exist_ok=False)
        for name,body in [('report.html',html),('report.md',md)]:
            (args.output/name).write_text(body, encoding='utf8')
        result={'generated':2}
    else:
        issues=batch[1]['issues']
        result={'raw':len(batch[2]),'issues':len(issues),'states':dict(Counter(i['state'] for i in issues.values()))}
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError) as err:
        sys.exit('校验或写入失败 · '+str(err))
