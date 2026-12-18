"""Read-only planning checks and per-card worktree change detection."""
import hashlib
import json
from pathlib import Path
import re
import sys


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def plan():
    codes = [f'T{i:02}' for i in range(1, 28)] + ['N01']
    for parent in ("T10", "T11"):
        codes.insert(codes.index(parent)+1, parent+"B")
    index = re.findall(r'\|\[([TN]\d\dB?) .*?\]\(tasks/(.*?)\.md\)\|(.*?)\|',
                       Path('TASKS.md').read_text())
    rows = [r.split('|') for r in Path('PROGRESS.md').read_text().splitlines()
            if re.match(r'^\|[TN]\d', r)]
    require([r[1] for r in rows] == codes and len(index) == len(codes), '索引或进度行缺失')
    require(sorted(p.stem for p in Path('tasks').glob('*.md')) == sorted(codes), '卡片不一致')
    cards = {}
    for i, code in enumerate(codes):
        dep = 'T14' if code == 'N01' else codes[i-1] if i else '无'
        require(index[i] == (code, code, dep), code + ' 索引依赖错误')
        card = Path('tasks', code + '.md').read_text()
        require(f'前置：{dep}\n' in card and card.startswith('# '+code+' '), code+' 卡片错误')
        require(all(s in card for s in ("## 接口与执行顺序", "## 必测情形", "## 验收")), code+" 卡片缺少实施或测试说明")
        files = next((s[3:].split() for s in card.splitlines() if s.startswith('允许：')), [])
        require(len(files) >= 2 and f'tests/test_{code.lower()}.py' in files, code+' 范围缺失')
        row = rows[i]
        require(len(row) == 7 and row[2] in ('待办','进行中','通过','受阻','待审'), code+' 状态错误')
        if row[2] in ('进行中','待审','通过'):
            require(dep == '无' or cards[dep][1] == '通过', code+' 前置未通过')
        if row[2] == '通过':
            require(all(s.strip() not in ('','—') for s in row[3:5]), code+' 缺少证据')
            if code in ('T10B','T11B','T14','T21','T25'):
                require(row[5].strip() not in ('','—'), code+' 缺少评审结论')
        cards[code] = dep, row[2], files
    return cards


def snapshot(code):
    result = {}
    for p in Path('.').rglob('*'):
        if p.parts[0] in ('.git','build') or '__pycache__' in p.parts:
            continue
        if p.is_symlink():
            data = str(p.readlink()).encode()
        elif p.is_file():
            data = p.read_bytes()
            if str(p) == 'PROGRESS.md':
                data = b''.join(r for r in data.splitlines(True)
                                if not r.startswith(f'|{code}|'.encode()))
        else:
            continue
        result[str(p)] = [p.lstat().st_mode, hashlib.sha256(data).hexdigest()]
    return result


def main(args):
    cards = plan()
    if args == ['check']:
        print(f'{len(cards)} cards OK')
        return
    require(len(args) == 3 and args[0] in ('begin','end') and args[1] in cards,
            'guard.py check 或 guard.py begin/end T01 /tmp/.../state.json')
    mode, code, name = args
    dep, _, files = cards[code]
    require(dep == '无' or cards[dep][1] == '通过', '前置未通过 '+dep)
    path = Path(name)
    require(Path.cwd() not in path.resolve().parents, '快照应在仓库外')
    now = snapshot(code)
    if mode == 'begin':
        with path.open('x') as out:
            json.dump([str(Path.cwd()), code, files, now], out)
        print('快照已记录', code)
        return
    root, target, allowed, old = json.loads(path.read_text())
    require((root, target) == (str(Path.cwd()), code), '快照不匹配')
    diff = {k for k in old.keys() | now.keys() if old.get(k) != now.get(k)}
    extra = diff.difference(allowed)
    require(not extra, '越界修改 '+', '.join(sorted(extra)))
    print('范围检查通过', sorted(diff))


if __name__ == '__main__':
    main(sys.argv[1:])
