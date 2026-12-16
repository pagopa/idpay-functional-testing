"""Check that be/requirements.txt matches the [packages] of be/Pipfile (same names and versions).

    python3 tools/check_requirements.py

Runs on pull requests (.github/workflows/checks.yaml). After changing the Pipfile,
copy the [packages] entries into requirements.txt as name==version.
"""
import sys
import tomllib
from pathlib import Path

BE = Path(__file__).resolve().parents[1] / 'be'


def normalize(name):
    return name.lower().replace('_', '-')


pipfile = tomllib.loads((BE / 'Pipfile').read_text(encoding='utf-8'))
expected = {normalize(name): str(spec).strip() for name, spec in pipfile.get('packages', {}).items()}
actual = {}
for line in (BE / 'requirements.txt').read_text(encoding='utf-8').splitlines():
    line = line.split('#', 1)[0].strip()
    if line:
        name, _, version = line.partition('==')
        actual[normalize(name)] = f'=={version}' if version else '*'

if expected != actual:
    print('be/requirements.txt does not match the [packages] of be/Pipfile:')
    for name in sorted(expected.keys() | actual.keys()):
        if expected.get(name) != actual.get(name):
            print(f'  {name}: Pipfile {expected.get(name, "-")}, requirements.txt {actual.get(name, "-")}')
    sys.exit(1)
print(f'be/requirements.txt matches be/Pipfile ({len(expected)} packages)')
