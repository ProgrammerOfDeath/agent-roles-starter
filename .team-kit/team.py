"""Offline Claude Code team planner. Use only in a trusted, quiet checkout."""
import argparse
import copy
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HOME = Path(__file__).resolve().parent
REG = '.team-kit/registry.json'
SEEDS = ('CLAUDE.md','TEAM.md','memory/index.md','decisions/index.md',
         'knowledge/index.md','handoffs/feature.md')
ADMIN = ('team-bootstrap', 'skill-factory')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n'


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read(path):
    return path.read_bytes().decode()


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), 'duplicate JSON key')
    return dict(pairs)


def load(path):
    return json.loads(read(path), object_pairs_hook=unique)


def keys(obj, fields):
    require(type(obj) is dict and set(obj) == set(fields.split()), 'expected exactly: ' + fields)


def line(s):
    require(isinstance(s, str) and 0 < len(s.strip()) <= 750 and s.isprintable()
            and not any(x in s for x in ('!', '`', '${', '<', '>', '---', '@')),
            'use plain single-line text without commands, markup or imports')


def lines(items):
    require(type(items) is list and items, 'expected nonempty list')
    for s in items:
        line(s)


def slug(s):
    require(isinstance(s, str) and len(s) <= 64 and re.fullmatch('[a-z][a-z0-9]*(-[a-z0-9]+)*', s)
            and s not in (*ADMIN, 'director', 'general-purpose', 'explore', 'plan', 'claude', 'anthropic')
            and not s.startswith(('claude-', 'anthropic-')), 'invalid or reserved name')


def names(items):
    lines(items)
    for x in items:
        slug(x)
    require(len(items) == len(set(items)), 'duplicate assignment')


def version(d):
    require(type(d['version']) is int and d['version'] > 0, 'positive integer version required')


def validate(team, catalog, skills):
    keys(team, 'goal runtime stack language existing autonomy approvals roles tools')
    for k in set(team) - {'roles', 'tools'}:
        line(team[k])
    require(team['runtime'] == 'Claude Code' and team['autonomy'] == 'propose changes only',
            'only proposal mode on Claude Code supported')
    names(team['roles'])
    require(set(team['roles']) == set(team['tools']), 'specify tools for each role')
    keys(catalog, 'version roles')
    version(catalog)
    for name, spec in catalog['roles'].items():
        slug(name)
        keys(spec, 'purpose inputs outputs boundary sources')
        for k in ('purpose', 'inputs', 'outputs', 'boundary'):
            line(spec[k])
        lines(spec['sources'])
    for name in team['roles']:
        require(name in catalog['roles'], 'unknown role: ' + name)
        tools = team['tools'][name]
        lines(tools)
        require('Read' in tools and set(tools) <= {'Read','Glob','Grep'}
                and len(set(tools)) == len(tools), 'unsupported tool request')
    for n, spec in skills.items():
        keys(spec, 'name version roles trigger need alternatives steps example failure tests sources change')
        slug(n)
        require(spec['name'] == n and n not in catalog['roles'], 'ambiguous skill')
        version(spec)
        names(spec['roles'])
        require(set(spec['roles']) <= set(team['roles']), 'unknown recipient')
        for k in ('steps','tests','sources'):
            lines(spec[k])
        require(len(spec['tests']) >= 2, 'include positive and negative tests')
        for k in ('trigger','need','alternatives','example','failure','change'):
            line(spec[k])


def front(meta):
    return '---\n' + ''.join(k + ': ' + json.dumps(v, ensure_ascii=False) + '\n'
                               for k,v in meta.items()) + '---\n\n'


def render(state):
    if not state:
        return {}
    keys(state, 'team catalog skills history')
    team, cat, skills = state['team'], state['catalog'], state['skills']
    validate(team, cat, skills)
    files = {}
    for name in team['roles']:
        r = cat['roles'][name]
        assigned = sorted(n for n, s in skills.items() if name in s['roles'])
        require(len(assigned) <= 32, 'too many preloads')
        meta = dict(name=name, description=r['purpose'], tools=', '.join(team['tools'][name]))
        if assigned:
            meta['skills'] = assigned
        files[f'.claude/agents/{name}.md'] = front(meta) + (
            f"# {name}\n\n{r['purpose']}\n\nProject: {team['goal']}\nStack: {team['stack']}\n"
            f"Response language: {team['language']}\nInputs: {r['inputs']}\nReturn: {r['outputs']}\n"
            f"Boundary: {r['boundary']}\nProposal only. Return to the director. No delegation.\n"
            f"Basis: {', '.join(r['sources'])}\n")
    for name, spec in skills.items():
        text = front(dict(name=name, description=spec['trigger'], **{'user-invocable': False}))
        text += f"# {name} v{spec['version']}\n\nUse when: {spec['trigger']}\n\n"
        text += '\n'.join(f'{i}. {s}' for i,s in enumerate(spec['steps'],1))
        text += f"\n\nExample: {spec['example']}\n\nFailure: {spec['failure']}\n"
        for k in ('tests','sources'):
            text += '\n## ' + k.title() + '\n\n' + ''.join('- ' + s + '\n' for s in spec[k])
        files[f'.claude/skills/{name}/SKILL.md'] = text
    files[REG] = dump(state)
    return files


def path_at(root, rel):
    p = root
    for part in Path(rel).parts:
        p = p / part
        require(not p.is_symlink() and p.resolve().is_relative_to(root), 'unsafe path: ' + rel)
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('action', choices=['install','setup','factory'])
    parser.add_argument('spec', nargs='?', type=Path)
    parser.add_argument('--catalog', type=Path)
    parser.add_argument('--approve')
    args = parser.parse_args()
    require(args.root.is_dir() and not args.root.is_symlink(), 'use an existing real directory')
    root = args.root.resolve()
    require(not args.catalog or args.action == 'setup', 'catalog only for setup')
    require(bool(args.spec) == (args.action != 'install'), 'setup/factory require a JSON file')
    changes = {}
    if args.action == 'factory':
        for n in ADMIN:
            require(not path_at(root,'.claude/agents/'+n+'.md').exists(), 'management name collision')

    def stage(rel, body, previous=None):
        path = path_at(root, rel)
        current = read(path) if path.exists() else None
        require(current == previous or (previous is None and current == body and args.action == 'install'),
                'conflict: ' + rel)
        if current != body:
            changes[rel] = (current, body)

    if args.action == 'install':
        for f in ['team.py','team.json','skill.json','catalog.json']:
            stage('.team-kit/' + f, read(HOME / f))
        for rel in SEEDS:
            stage('.team-kit/templates/' + rel, read(HOME / 'templates' / rel))
        for n in ADMIN:
            rel = '.claude/skills/' + n + '/SKILL.md'
            folder = path_at(root, rel).parent
            if folder.exists():
                require({f.name for f in folder.iterdir()} == {'SKILL.md'}, 'existing management skill folder')
            stage(rel, read(HOME.parent / rel))
    else:
        reg = path_at(root, REG)
        old = load(reg) if reg.exists() else {}
        require(not reg.exists() or bool(old), 'invalid registry')
        before = render(old)
        state = copy.deepcopy(old) or dict(history=[], skills={})
        spec = load(args.spec)
        if args.action == 'setup':
            cat = load(args.catalog) if args.catalog else old.get('catalog') or load(HOME / 'catalog.json')
            if old:
                require(set(old['team']['roles']) <= set(spec['roles']), 'role removal requires manual migration')
                for name, tools in old['team']['tools'].items():
                    require(set(spec['tools'][name]) <= set(tools), 'tool expansion blocked')
                if cat != old['catalog']:
                    require(cat['version'] > old['catalog']['version'], 'bump catalog version')
            state.update(team=spec,catalog=cat)
            for rel in SEEDS:
                if not path_at(root,rel).exists():
                    stage(rel,read(HOME / 'templates' / rel))
                else:
                    print('PRESERVE', rel)
        else:
            require(old, 'run setup first')
            name = spec['name']
            slug(name)
            previous = state['skills'].get(name)
            if previous != spec:
                require(spec['version'] == (previous['version'] if previous else 0) + 1,
                        'expected next skill version')
                state['skills'][name] = spec
                state['history'].append({k:spec[k] for k in
                    ('name','version','roles','change','need','alternatives','tests','sources')})
        after = render(state)
        for n in state['skills']:
            folder = path_at(root,'.claude/skills/' + n)
            if n not in old.get('skills',{}) and folder.exists():
                raise ValueError('existing skill directory: ' + n)
            if folder.exists():
                require({f.name for f in folder.iterdir()} == {'SKILL.md'}, 'unexpected skill resources')
        for rel, body in after.items():
            stage(rel,body,before.get(rel))
    if not changes:
        print('NO CHANGES')
        return
    for rel,(a,b) in sorted(changes.items()):
        print(''.join(difflib.unified_diff((a or '').splitlines(True),b.splitlines(True),
                                           'old/'+rel,'new/'+rel)))
    token = sha(dump([str(root),args.action,changes]))
    print('PLAN', token)
    if args.approve is None:
        return
    require(args.approve == token, 'approval mismatch, review new diff')
    written = []
    try:
        for rel in sorted(changes,key=lambda x:x==REG):
            previous, body = changes[rel]
            path = path_at(root, rel)
            path.parent.mkdir(exist_ok=True, parents=True)
            if previous is None:
                with path.open('xb') as f:
                    f.write(body.encode())
            else:
                with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
                    f.write(body.encode())
                try:
                    require(read(path_at(root,rel)) == previous, 'concurrent change')
                    os.replace(f.name,path)
                finally:
                    Path(f.name).unlink(missing_ok=True)
            written.append(rel)
    except BaseException:
        for rel in reversed(written):
            path = path_at(root,rel)
            previous, body = changes[rel]
            if read(path) != body:
                print('MANUAL RECOVERY:',rel,file=sys.stderr)
                continue
            if previous is None:
                path.unlink()
            else:
                path.write_bytes(previous.encode())
        raise
    print('APPLIED', len(changes))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        sys.exit('STOP: ' + str(exc))
