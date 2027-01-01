"""Package only the self-contained Skill, then test the unpacked copy."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,zipfile

root=Path(__file__).resolve().parents[1]
skill=root/'skills/ux-spine'
out=root/'.local/UXSpine-v0.4.0-candidate.zip'
allowed=['SKILL.md','agents/openai.yaml','scripts/ux.py','references/format.md',
         'references/visual.md','scripts/ink.py','references/outcomes.md','scripts/outcomes.py']

def package():
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name in allowed+['LICENSE']:
            data=((root if name=='LICENSE' else skill)/name).read_text(encoding='utf8')
            if any(t in data for t in ('/Users/','/home/','.local/','codex://','node_modules','BEGIN PRIVATE KEY')):
                raise ValueError(name)
            info=zipfile.ZipInfo('ux-spine/'+name)
            info.external_attr=0o100644 << 16
            z.writestr(info,data.encode('utf8'),compress_type=zipfile.ZIP_DEFLATED)
    with TemporaryDirectory() as tmp, zipfile.ZipFile(out) as z:
        z.extractall(tmp)
        dist=Path(tmp)/'ux-spine'
        assert 'references/visual.md' in (dist/'SKILL.md').read_text()
        assert 'scripts/ink.py' in (dist/'references/visual.md').read_text()
        subprocess.check_output([sys.executable,'-I','ux-spine/scripts/ink.py','--help'],cwd=tmp)
        assert 'references/outcomes.md' in (dist/'SKILL.md').read_text()
        subprocess.check_output([sys.executable,'-I','ux-spine/scripts/outcomes.py','--help'],cwd=tmp)
        def run(*args):
            b=subprocess.check_output([sys.executable,'-I','ux-spine/scripts/ux.py',*args],cwd=tmp)
            return json.loads(b.decode())
        old=root/'examples/studio'
        new=root/'examples/studio-v2'
        assert run('check',old)['raw']==6
        assert run('render',old,'reports')['generated']==2
        for ext in ('md','html'):
            name='report.'+ext
            assert (Path(tmp)/'reports'/name).read_bytes()==(old/'output'/name).read_bytes()
        assert run('summary',new)['issues']==3
        assert run('compare',old,new)==json.loads((new/'compare.json').read_text())
        print('Unpacked check, render, summary, compare OK',z.namelist())

if __name__=='__main__':
    package()
