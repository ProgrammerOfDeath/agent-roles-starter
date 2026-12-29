"""Exercise the installed copy and the narrow generated YAML dialect."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import re

KIT = Path(__file__).resolve().parents[1]


def metadata(file):
    start, header, body = file.read_text().split('---\n',2)
    assert not start and body.strip()
    meta = {}
    for row in header.strip().splitlines():
        key, value = row.split(': ',1)
        assert key not in meta
        meta[key] = json.loads(value) if value.startswith(('"','[','true','false')) else value
    return meta


class Scope(unittest.TestCase):
    def test_install_and_preload(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            def run(cmd, spec=None, reject=False):
                cli = (KIT if cmd=='install' else root)/'.team-kit/team.py'
                args = [sys.executable,'-B',str(cli),'--root',str(root),cmd]
                if spec:
                    args.append(str(spec))
                p = subprocess.run(args,capture_output=True,text=True)
                if reject:
                    self.assertNotEqual(p.returncode,0)
                    return
                self.assertEqual(p.returncode,0,p.stderr)
                if 'NO CHANGES' not in p.stdout.splitlines():
                    token = re.search(r'^PLAN ([0-9a-f]{64})$',p.stdout,re.M)[1]
                    subprocess.run(args+['--approve',token],capture_output=True,check=True)
                self.assertIn('NO CHANGES',subprocess.check_output(args,text=True).splitlines())
            run('install')
            for n in ['team-bootstrap','skill-factory']:
                m=metadata(root/'.claude/skills'/n/'SKILL.md')
                self.assertEqual(m['name'],n)
                self.assertTrue(m['disable-model-invocation'])
            team=root/'.team-kit/team.json'
            run('setup',team)
            spec=root/'.team-kit/skill.json'
            run('factory',spec)
            run('setup',team)
            reg=json.loads((root/'.team-kit/registry.json').read_text())
            for name in reg['team']['roles']:
                a=metadata(root/'.claude/agents'/(name+'.md'))
                self.assertEqual(a['name'],name)
                self.assertEqual(a['tools'],'Read')
                self.assertEqual(a.get('skills',[]),['blank-title-check'] if name=='qa-tester' else [])
                for slug in a.get('skills',[]):
                    m=metadata(root/'.claude/skills'/slug/'SKILL.md')
                    self.assertEqual(m['name'],slug)
                    self.assertFalse(m['user-invocable'])
                    self.assertEqual(set(m),{'name','description','user-invocable'})
            for p in root.rglob('*.md'):
                for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                    self.assertTrue((p.parent/link).is_file(),link)
            obj=json.loads(spec.read_text())
            for bad in [dict(name='../bad'),dict(version=4),dict(version=2,model='guess'),
                        dict(version=2,trigger='Run !`untrusted`'),dict(version=2,**{'allowed-tools':'Bash'}),
                        dict(version=2,roles=['qa-tester','qa-tester'])]:
                f=root/'invalid.json'
                f.write_text(json.dumps({**obj,**bad}))
                run('factory',f,True)
            # The manager refuses to silently repair a broken assignment.
            (root/'.claude/skills/blank-title-check/SKILL.md').unlink()
            run('setup',team,True)

    def test_existing_knowledge(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for rel in ['CLAUDE.md','memory/index.md','decisions/index.md']:
                p=root/rel
                p.parent.mkdir(exist_ok=True)
                p.write_text('Keep this owner note')
            args=[sys.executable,'-B',str(KIT/'.team-kit/team.py'),'--root',d,'setup',str(KIT/'.team-kit/team.json')]
            token=subprocess.check_output(args,text=True).split('PLAN ')[-1].strip()
            subprocess.run(args+['--approve',token],check=True,capture_output=True)
            for rel in ['CLAUDE.md','memory/index.md','decisions/index.md']:
                self.assertEqual((root/rel).read_text(),'Keep this owner note')

    def test_catalog_and_upgrade(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            team=json.loads((KIT/'.team-kit/team.json').read_text())
            cat=json.loads((KIT/'.team-kit/catalog.json').read_text())
            cat['version']=2
            cat['roles']['accessibility-reviewer']=dict(
                purpose='Check keyboard access.',inputs='Approved keyboard scenarios',
                outputs='Focus order and missing evidence',boundary='Report only.',
                sources=['Fictional project keyboard contract v1'])
            team['roles']=list(cat['roles'])
            team['tools']={n:['Read'] for n in team['roles']}
            def plan(data):
                (root/'custom.json').write_text(json.dumps(data))
                (root/'proposal.json').write_text(json.dumps(team))
                args=[sys.executable,'-B',str(KIT/'.team-kit/team.py'),'--root',d,'setup',
                      str(root/'proposal.json'),'--catalog',str(root/'custom.json')]
                return args, subprocess.run(args,text=True,capture_output=True)
            args,p=plan(cat)
            self.assertEqual(p.returncode,0,p.stderr)
            subprocess.run(args+['--approve',p.stdout.split('PLAN ')[-1].strip()],capture_output=True,check=True)
            self.assertEqual(len(list((root/'.claude/agents').glob('*.md'))),10)
            cat['roles']['accessibility-reviewer']['purpose']='Check keyboard and focus.'
            self.assertNotEqual(plan(cat)[1].returncode,0)
            cat['version']=3
            self.assertEqual(plan(cat)[1].returncode,0)
            team['tools']['developer'].append('Grep')
            self.assertNotEqual(plan(cat)[1].returncode,0)

    def test_assignment_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def apply(action,path):
                args=[sys.executable,'-B',str(KIT/'.team-kit/team.py'),'--root',d,action,str(path)]
                plan=subprocess.check_output(args,text=True)
                approval=plan.split('PLAN ')[-1].strip()
                subprocess.run(args+['--approve',approval],capture_output=True,check=True)
            apply('setup',KIT/'.team-kit/team.json')
            apply('factory',KIT/'.team-kit/skill.json')
            updated=json.loads((KIT/'.team-kit/skill.json').read_text())
            updated.update(version=2,roles=['test-writer'],change='Test explicit reassignment.')
            path=root/'v2.json'
            path.write_text(json.dumps(updated))
            apply('factory',path)
            agents=root/'.claude/agents'
            self.assertNotIn('skills',metadata(agents/'qa-tester.md'))
            self.assertEqual(metadata(agents/'test-writer.md')['skills'],['blank-title-check'])
            reg=json.loads((root/'.team-kit/registry.json').read_text())
            self.assertEqual([v['version'] for v in reg['history']],[1,2])
