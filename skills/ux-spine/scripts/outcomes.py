"""Local evidence ledger. No source scanning, analytics requests or model calls."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3

ROOT = Path.home() / '.ux-spine'
STATES = {
    'review': {'review'},
    'found': {'review', 'test', 'render', 'feedback'},
    'missed': {'test', 'render', 'feedback'},
    'adopted': {'decision', 'change'},
    'declined': {'decision'},
    'false': {'test', 'render', 'decision'},
    'fixed': {'change'},
    'verified': {'test', 'render'},
    'regressed': {'test', 'render', 'feedback'},
    'impact': {'analytics', 'study'}
}
TOPICS = ('visual', 'flow', 'ownership', 'recovery', 'access', 'other')


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(value):
    return sha256(value.encode()).hexdigest()


def private_dir(path):
    check(not path.is_symlink(), 'unsafe directory')
    path.mkdir(mode=0o700, exist_ok=True)
    check(path.is_dir() and path.stat().st_mode & 0o077 == 0, 'require private directory')


def measure(values, day):
    if not values:
        return None
    metric, start, end, after, finish, n, total, m, count = values
    check(metric in ('completion', 'failure', 'retry', 'abandon'), 'unknown rate')
    a,b,c,d = map(date.fromisoformat, (start, end, after, finish))
    check(a <= b < c <= d <= day and b-a == d-c, 'need two equal non-overlapping windows')
    n,total,m,count = map(int, (n,total,m,count))
    check(0 <= n <= total and 0 <= m <= count and min(total,count)>0, 'invalid denominators')
    return dict(metric=metric, windows=[start,end,after,finish], before=[n,total], after=[m,count])


def record(project, args):
    day = date.today()
    state = args.state
    check(args.source in STATES[state], 'incompatible evidence')
    check((state == 'review') == (args.issue is None), 'issue required except for review')
    check(bool(args.measure) == (state == 'impact'), 'impact requires measurement')
    check(all(s.strip() for s in (args.task, args.proof, args.issue or 'review')), 'empty ID')
    check(args.issue != '', 'empty issue')
    measurement = measure(args.measure, day)
    private_dir(ROOT)
    scope = digest(str(project.resolve()))
    directory = ROOT / scope
    private_dir(directory)
    db = directory/'events.db'
    check(not db.is_symlink(), 'unsafe ledger')
    task = digest(scope + '/' + args.task)
    issue = digest(task + '/' + args.issue) if args.issue else ''
    event = dict(task=task, issue=issue, stage=args.stage, topic=args.topic,
                 state=state, source=args.source, proof=digest(task + '/' + args.proof),
                 cohort=args.cohort, version=args.version, measurement=measurement)
    data = json.dumps(event, sort_keys=True)
    dbh = sqlite3.connect(db)
    try:
        with dbh:
            dbh.execute('BEGIN IMMEDIATE')
            dbh.execute('CREATE TABLE IF NOT EXISTS events(day TEXT, data TEXT UNIQUE)')
            if dbh.execute('SELECT 1 FROM events WHERE data=?', (data,)).fetchone():
                return 'duplicate'
            rows = [json.loads(row[0]) for row in dbh.execute('SELECT data FROM events ORDER BY rowid')]
            history = [r for r in rows if r['task']==task]
            check(all(r['cohort']==args.cohort for r in history), 'cannot change cohort')
            if state == 'review':
                check(not any(r['stage']==args.stage and not r['issue'] for r in history),
                      'already reviewed this stage')
            else:
                check(any(not r['issue'] and r['stage']==args.stage for r in history),
                      'record stage review first')
                prior = [r for r in history if r['issue']==issue]
                check(all(r['topic']==args.topic for r in prior), 'topic mismatch')
                previous = prior[-1]['state'] if prior else None
                transitions = {
                    None: ('found','missed'),
                    'found': ('adopted','declined','false','fixed'),
                    'missed': ('adopted','declined','false','fixed'),
                    'adopted': ('fixed','declined','false'),
                    'declined': ('adopted','false'),
                    'false': ('found',),
                    'fixed': ('verified','regressed','false'),
                    'verified': ('impact','regressed'),
                    'impact': ('impact','regressed'),
                    'regressed': ('fixed','false')
                }
                check(state in transitions[previous], 'invalid transition')
                if state == 'verified':
                    check(args.control and event['proof'] != prior[-1]['proof'],
                          'need independent retest and control')
                if state == 'impact':
                    check(args.comparable, 'confirm matching populations and definitions')
            dbh.execute('INSERT INTO events VALUES(?,?)', (day.isoformat(),data))
            return 'recorded'
    finally:
        dbh.close()


def status(project, task_id, issue_id=None):
    """Look up a known task locally, without revealing IDs or unrelated projects."""
    scope = digest(str(project.resolve()))
    task = digest(scope + '/' + task_id)
    issue = digest(task + '/' + issue_id) if issue_id else None
    db = ROOT/scope/'events.db'
    result = dict(stages=[], latest={})
    if not db.exists():
        return result
    private_dir(ROOT)
    private_dir(db.parent)
    check(not db.is_symlink(), 'unsafe ledger')
    con = sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)
    try:
        states = {}
        for data, in con.execute('SELECT data FROM events ORDER BY rowid'):
            row = json.loads(data)
            if row['task'] != task:
                continue
            if not row['issue']:
                result['stages'].append(row['stage'])
            elif not issue or row['issue'] == issue:
                states[row['issue']] = row['state']
        result['latest'] = dict(Counter(states.values()))
        return result
    finally:
        con.close()


def aggregate(events, start, end):
    reviews, tasks, issues, changed = set(), set(), defaultdict(list), set()
    transitions, versions = Counter(), Counter()
    for day, row in events:
        if day > end:
            continue
        recent = day >= start
        if row['issue']:
            issues[row['issue']].append(row)
            if recent:
                changed.add(row['issue'])
        elif recent:
            reviews.add((row['task'], row['stage']))
            tasks.add(row['task'])
            versions[row['version']] += 1
        if recent:
            transitions[row['state']] += 1
    status, backlog, effects, risks = Counter(), Counter(), Counter(), Counter()
    application = Counter()
    for key, history in issues.items():
        current = history[-1]
        state = current['state']
        if state in ('fixed','adopted','regressed','found','missed'):
            backlog[state] += 1
        if key not in changed:
            continue
        status[state] += 1
        if history[0]['state']=='found':
            application['review_findings'] += 1
            seen = {record['state'] for record in history}
            if seen & {'adopted','fixed'}:
                application['accepted_or_implemented'] += 1
            if 'fixed' in seen:
                application['implemented'] += 1
            if state in ('verified','impact'):
                application['still_verified'] += 1
        if state in ('regressed','false') or history[0]['state']=='missed':
            risks[current['topic']] += 1
        if state == 'impact':
            value = current['measurement']
            x,n = value['before']
            y,m = value['after']
            diff = (y*n-x*m) * (1 if value['metric']=='completion' else -1)
            effects['better' if diff>0 else 'worse' if diff<0 else 'same'] += 1
        elif state == 'verified':
            effects['unknown'] += 1
    return dict(reviewed_tasks=len(tasks), reviews=len(reviews), versions=dict(versions),
                transitions=dict(transitions), changed_issues=len(changed), latest=dict(status),
                open_all=dict(backlog), application=dict(application), effects=dict(effects), risk_topics=dict(risks))


def plan(end):
    check(end <= date.today(), 'future date')
    start = end-timedelta(days=6)
    events = defaultdict(list)
    if ROOT.exists():
        private_dir(ROOT)
        for db in sorted(ROOT.glob('*/events.db')):
            check(not db.is_symlink() and not db.parent.is_symlink(), 'unsafe ledger')
            con = sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)
            try:
                for day, data in con.execute('SELECT day,data FROM events ORDER BY rowid'):
                    row = json.loads(data)
                    events[row['cohort']].append((date.fromisoformat(day),row))
            finally:
                con.close()
    live = aggregate(events['live'], start, end)
    backlog, weekly, impact = map(live.get, ('open_all','transitions','effects'))
    steps = []
    if backlog.get('regressed') or impact.get('worse'):
        steps.append('优先复现退化，确认原路径恢复且正常对照通过。复核指标口径与人群。')
    if weekly.get('missed') or weekly.get('false'):
        steps.append('为漏检或误报最多的类别各补一正一反样本，保留旧版同题结果。')
    if backlog.get('fixed') or backlog.get('adopted'):
        steps.append('复验已改或已采纳项，逐项核对原路径、对照和相邻边界。')
    if impact.get('unknown'):
        steps.append('向已有授权的汇总数据核对同口径前后窗口，没有数据保持未知。')
    if not live['reviews']:
        steps.append('本周没有新审阅记录。下个真实变更检查触发和零发现记录。')
    if backlog.get('found') or backlog.get('missed'):
        steps.append('核对未决发现和反例，记录明确的采纳、暂缓或排除依据。')
    if not steps:
        steps.append('保持规则，复跑固定回归。新规则用未见样本比较后再启用。')
    return dict(start=str(start), end=str(end), live=live,
                retrospective=aggregate(events['history'],start,end), priorities=steps[:3])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('record')
    for field in ('task','proof'):
        p.add_argument('--'+field, required=True)
    for field, choices in [('stage',('design','delivery','followup')), ('topic',TOPICS),
                           ('state',list(STATES)), ('source',sorted(set.union(*STATES.values())))]:
        p.add_argument('--'+field, choices=choices, required=True)
    p.add_argument('--issue')
    p.add_argument('--version', choices=['0.3','0.4'], default='0.4')
    p.add_argument('--cohort', choices=['live','history'], default='live')
    p.add_argument('--control', action='store_true')
    p.add_argument('--comparable', action='store_true')
    p.add_argument('--measure', nargs=9)
    lookup = sub.add_parser('status')
    lookup.add_argument('--task', required=True)
    lookup.add_argument('--issue')
    q = sub.add_parser('plan')
    q.add_argument('--end', type=date.fromisoformat, default=date.today()-timedelta(days=1))
    args = parser.parse_args()
    os.umask(0o077)
    try:
        if args.command=='plan':
            result = plan(args.end)
        elif args.command=='status':
            result = status(Path.cwd(),args.task,args.issue)
        else:
            result = record(Path.cwd(),args)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
