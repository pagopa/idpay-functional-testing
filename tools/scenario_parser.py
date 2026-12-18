"""Generate the MkDocs site that lists the Gherkin scenarios of every test project.

Run from the repository root (see .github/workflows/doc-page.yaml):

    python3 tools/scenario_parser.py \
        --page-name "PARI Functional Testing" --repo-name idpay-functional-testing \
        --source "BDD tests=be/bdd/features" --source "UX/UI tests=ux-ui/features" \
        --guide "BDD tests=RDB guide=be/docs/rdb.md" \
        --report "BDD tests=UAT=<GitHub Pages URL>/bdd/" \
        --out .docs-build
    mkdocs build -f .docs-build/mkdocs.yml

--source LABEL=DIR: one section of the site per test project, linked from the home page; each
top-level folder of DIR is a component (functionality), each feature file a page.
--guide SECTION=TITLE=PATH: a Markdown guide shown in the section with that label.
--report SECTION=TITLE=URL: an Allure report (e.g. one per environment) of the section with that label.
"""
import argparse
import os
import re
import shutil

import yaml
from behave.model import Scenario
from behave.model import ScenarioOutline
from behave.parser import Parser

CLI = argparse.ArgumentParser(description=__doc__.splitlines()[0])
CLI.add_argument('--exclude-tags', nargs='*', type=str, default=['skip', 'need_fix', 'ignore'])
CLI.add_argument('--page-name', nargs=1, required=True)
CLI.add_argument('--repo-name', nargs=1, required=True)
CLI.add_argument('--source', action='append', required=True, help='LABEL=DIR')
CLI.add_argument('--guide', action='append', default=[], help='SECTION=TITLE=PATH of a Markdown guide')
CLI.add_argument('--report', action='append', default=[], help='SECTION=TITLE=URL of an Allure report')
CLI.add_argument('--out', default='.docs-build', help='output folder (mkdocs.yml and docs/)')
args = CLI.parse_args()

excluded_tags = set(args.exclude_tags)
docs_dir = os.path.join(args.out, 'docs')
shutil.rmtree(args.out, ignore_errors=True)
os.makedirs(docs_dir)
parser = Parser()


def slug(value):
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')


def parse_feature(path):
    with open(path, encoding='utf-8') as f:
        feature = parser.parse(f.read(), filename=path)
    scenarios = []
    for element in feature:
        if isinstance(element, (ScenarioOutline, Scenario)):
            tags = set(element.tags) | set(feature.tags)
            if not excluded_tags.intersection(tags):
                scenarios.append(element.name)
    return feature.name, scenarios


guides = {}
for guide in args.guide:
    section_label, title, path = guide.split('=', 2)
    guides.setdefault(section_label, []).append((title, path))
reports = {}
for report in args.report:
    section_label, title, url = report.split('=', 2)
    reports.setdefault(section_label, []).append((title, url))

all_scenarios = []
index_lines = [f'# {args.page_name[0]}\n']
nav_sections = []

for source in args.source:
    label, root = source.split('=', 1)
    section = slug(label)
    section_lines = [f'# {label}\n', '## Scenarios\n']
    components_nav = []
    section_count = 0
    for component in sorted(os.listdir(root)):
        component_root = os.path.join(root, component)
        if not os.path.isdir(component_root) or component in ('steps', '__pycache__'):
            continue
        component_page = f'{section}/{component}.md'
        lines = [f'# {label}: {component}\n']
        for current, _, files in sorted(os.walk(component_root)):
            for file in sorted(f for f in files if f.endswith('.feature')):
                path = os.path.join(current, file)
                title, scenarios = parse_feature(path)
                if not scenarios:
                    continue
                # Keyed by relative path, so files with the same name do not collide.
                relative = os.path.splitext(os.path.relpath(path, component_root))[0].replace(os.sep, '/')
                feature_page = f'{section}/{component}/{relative}.md'
                os.makedirs(os.path.dirname(os.path.join(docs_dir, feature_page)), exist_ok=True)
                with open(os.path.join(docs_dir, feature_page), 'w', encoding='utf-8') as page:
                    page.write(f'# {title}\n\n`{path}`\n\n## Scenarios\n\n')
                    page.writelines(f'* {name}\n' for name in scenarios)
                lines.append(f'## [{title}]({component}/{relative}.md)\n')
                all_scenarios.extend(scenarios)
                section_count += len(scenarios)
        if len(lines) == 1:
            continue
        with open(os.path.join(docs_dir, component_page), 'w', encoding='utf-8') as page:
            page.write('\n'.join(lines))
        section_lines.append(f'- [{component}]({component}.md)')
        components_nav.append({component: component_page})

    os.makedirs(os.path.join(docs_dir, section), exist_ok=True)
    section_nav = [{'Overview': f'{section}/index.md'}, {'Scenarios': components_nav}]
    if label in guides:
        section_lines.append('\n## Guides\n')
        guides_nav = []
        for title, path in guides.pop(label):
            page = f'{section}/{os.path.basename(path)}'
            shutil.copy(path, os.path.join(docs_dir, page))
            section_lines.append(f'- [{title}]({os.path.basename(path)})')
            guides_nav.append({title: page})
        section_nav.append({'Guides': guides_nav})
    if label in reports:
        section_lines.append('\n## Allure reports\n')
        reports_nav = []
        for title, url in reports.pop(label):
            section_lines.append(f'- [{title}]({url})')
            reports_nav.append({title: url})
        section_nav.append({'Allure reports': reports_nav})
    with open(os.path.join(docs_dir, section, 'index.md'), 'w', encoding='utf-8') as page:
        page.write('\n'.join(section_lines) + '\n')
    index_lines.append(f'## [{label}]({section}/index.md)\n\n{section_count} scenarios\n')
    nav_sections.append({label: section_nav})

if guides:
    CLI.error(f'--guide for unknown sections: {", ".join(guides)}')
if reports:
    CLI.error(f'--report for unknown sections: {", ".join(reports)}')

with open(os.path.join(docs_dir, 'index.md'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(index_lines))
with open(os.path.join(docs_dir, 'all_scenarios.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(sorted(all_scenarios)))

mkdocs_config = {
    'site_name': args.page_name[0],
    'site_url': f'https://pagopa.github.io/{args.repo_name[0]}',
    'repo_name': f'pagopa/{args.repo_name[0]}',
    'repo_url': f'https://github.com/pagopa/{args.repo_name[0]}',
    'site_author': 'PagoPA',
    'use_directory_urls': True,
    'docs_dir': 'docs',
    'nav': [{'Home': 'index.md'}, *nav_sections],
    'theme': {'name': 'material', 'font': {'text': 'Roboto', 'code': 'Roboto Mono'}},
}
with open(os.path.join(args.out, 'mkdocs.yml'), 'w', encoding='utf-8') as f:
    yaml.dump(mkdocs_config, f, sort_keys=False)
print(f'{len(all_scenarios)} scenarios written to {docs_dir}')
