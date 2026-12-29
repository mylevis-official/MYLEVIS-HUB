"""Stage and verify MyLevis Hub Skill files before advertising a release."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / 'skills' / 'mylevis-hub'
OSS = 'https://oss-ai-market.oss-cn-shenzhen.aliyuncs.com/mylevis-prod/mcp-hub/'
VERSION = r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}'
INDEX = 'references/agent-help.json'
SOURCE = ROOT / 'data' / 'agent-help.json'
MAX_BYTES = 128 * 1024
WORKBUDDY = ROOT / 'connectors' / 'workbuddy'


def skill_version(text):
    frontmatter = text.split('---', 2)[1] if text.startswith('---\n') else ''
    match = re.search(rf'^  version: "({VERSION})"$', frontmatter, re.MULTILINE)
    if not match:
        raise ValueError('SKILL.md needs a metadata.version with a stable x.y.z version')
    return match.group(1)


def release_paths(version):
    return (
        f'skills/{version}/mylevis-hub.zip',
        'skills/mylevis-hub.zip',
        'guide.md',
    )


def render_guide(source, version, digest):
    source, count_version = re.subn(rf'本指南与 Skill {VERSION} 配套', f'本指南与 Skill {version} 配套', source)
    source, count_url = re.subn(
        rf'\[Skill {VERSION} ZIP\]\({re.escape(OSS)}skills/{VERSION}/mylevis-hub\.zip\)',
        f'[Skill {version} ZIP]({OSS}skills/{version}/mylevis-hub.zip)',
        source,
    )
    source, count_hash = re.subn(r'(?m)^[0-9a-f]{64}$', digest, source)
    if (count_version, count_url, count_hash) != (1, 1, 1):
        raise ValueError('The official guide must contain one release version, one pinned ZIP and one SHA-256')
    return source


def write_zip(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, 'w') as archive:
        for name, content in files.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content, compress_type=ZIP_DEFLATED)


def tool_parts(group):
    records = []
    size = 4  # "[\n" and "]\n"
    for tool in group:
        record = json.dumps(tool, ensure_ascii=False, indent=2).encode()
        if len(record) + 5 > MAX_BYTES:
            raise ValueError(f"Tool exceeds 128 KiB: {tool['id']}")
        if records and size + len(record) + 2 > MAX_BYTES:
            yield records
            records, size = [], 4
        size += len(record) + (2 if records else 1)
        records.append((tool['id'], record))
    if records:
        yield records


def split_index():
    feed = json.loads(SOURCE.read_bytes())
    sections = feed.get('sections') if isinstance(feed, dict) else None
    if not isinstance(sections, list) or not all(isinstance(s, dict) and isinstance(s.get('id'), str) for s in sections):
        raise ValueError('agent-help.json needs a list of sections with string IDs')
    tools = [s for s in sections if s['id'].startswith('mcp:')]
    if not tools or any(not isinstance(s.get('inputSchema'), dict) for s in tools):
        raise ValueError('agent-help.json needs MCP tools with inputSchema for every tool')
    by_service = {}
    entries = {}
    for tool in tools:
        key = tool['id']
        match = re.fullmatch(r'mcp:([a-z0-9][a-z0-9_-]*?)__[a-zA-Z0-9_.-]+', key)
        if not match or key in entries:
            raise ValueError(f'Invalid or duplicate MCP tool ID: {key}')
        entries[key] = {'id': key, 'title': tool.get('title', '')}
        by_service.setdefault(match[1], []).append(tool)

    files = {}
    for service, group in by_service.items():
        for part, records in enumerate(tool_parts(group), 1):
            name = f'tools/{service}-{part:02d}.json'
            first = 2
            for key, record in records:
                last = first + record.count(b'\n')
                entries[key].update(file=name, lines=[first, last])
                first = last + 1
            files['references/' + name] = b'[\n' + b',\n'.join(data for _, data in records) + b'\n]\n'

    # A single search hit carries the tool ID, title, file and inclusive line range.
    def compact(value):
        return json.dumps(value, ensure_ascii=False, separators=(',', ':'))

    header = [compact(k) + ':' + compact(v) for k, v in feed.items() if k != 'sections']
    rows = [compact(entries.get(s['id'], s)) for s in sections]
    header.append('"sections":[\n' + ',\n'.join(rows) + '\n]')
    files[INDEX] = ('{\n' + ',\n'.join(header) + '\n}\n').encode()
    if len(files[INDEX]) > MAX_BYTES:
        raise ValueError('Tool directory exceeds 128 KiB')
    return files


def skill_files():
    files = split_index()
    for relative in ('SKILL.md', 'agents/openai.yaml'):
        files[relative] = (SKILL_PATH / relative).read_text(encoding='utf-8').encode()
    return {f'mylevis-hub/{name}': content for name, content in files.items()}


def workbuddy_files(files, version):
    metadata = json.loads((WORKBUDDY / 'connector-meta.json').read_bytes())
    metadata['version'] = version
    shared = {'skills/' + name: content for name, content in files.items()
              if name != 'mylevis-hub/agents/openai.yaml'}
    return {
        'connector-meta.json': (json.dumps(metadata, ensure_ascii=False, indent=2) + '\n').encode(),
        'mcp.json': (WORKBUDDY / 'mcp.json').read_bytes(),
        'icon.png': (WORKBUDDY / 'icon.png').read_bytes(),
        **shared,
    }


def sync_references(files):
    """Keep GitHub installs identical to the ZIP. Only retire previously indexed parts."""
    catalog = SKILL_PATH / INDEX
    refs = catalog.parent
    prefix = 'mylevis-hub/references/'
    parts = {name[len(prefix):]: data for name, data in files.items() if name.startswith(prefix)}
    previous = set()
    if catalog.exists():
        for row in json.loads(catalog.read_bytes())['sections']:
            name = row.get('file')
            if set(row) != {'id', 'title', 'file', 'lines'} or not isinstance(name, str):
                continue
            match = re.fullmatch(r'tools/([a-z0-9_-]+)-[0-9]{2,}\.json', name)
            if match and row['id'].startswith(f'mcp:{match[1]}__'):
                previous.add(name)
    # Generated paths may not redirect writes or cleanup outside references.
    if refs.resolve() != SKILL_PATH.resolve() / 'references' or any(
        (refs / name).resolve() != refs.resolve() / name for name in previous.union(parts)
    ):
        raise ValueError('Unexpected link in generated references')
    (refs / 'tools').mkdir(parents=True, exist_ok=True)
    for name in previous.difference(parts):
        (refs / name).unlink(missing_ok=True)
    for name, data in parts.items():
        (refs / name).write_bytes(data)


def stage(output, version):
    pinned, stable, guide = (output / name for name in release_paths(version))
    files = skill_files()
    sync_references(files)
    write_zip(pinned, files)
    archive_bytes = pinned.read_bytes()
    stable.write_bytes(archive_bytes)
    guide_bytes = render_guide(
        (ROOT / 'docs' / 'quickstart.md').read_text(encoding='utf-8'),
        version,
        sha256(archive_bytes).hexdigest(),
    ).encode()
    guide.write_bytes(guide_bytes)
    (ROOT / 'docs' / 'quickstart.md').write_bytes(guide_bytes)
    write_zip(output / 'workbuddy' / 'mylevis-hub.zip', workbuddy_files(files, version))


def mark(output, version, verify_published):
    paths = release_paths(version)
    archive_bytes, stable_bytes, guide_bytes = [(output / path).read_bytes() for path in paths]
    if archive_bytes != stable_bytes:
        raise ValueError('The pinned and stable ZIPs have different content')
    with ZipFile(output / paths[0]) as archive:
        files = skill_files()
        if sorted(archive.namelist()) != sorted(files):
            raise ValueError('The ZIP does not contain the official Skill files')
        if archive.testzip() is not None or skill_version(archive.read('mylevis-hub/SKILL.md').decode()) != version:
            raise ValueError('The ZIP does not contain the expected Skill version')
        for name, expected in files.items():
            if archive.read(name) != expected:
                raise ValueError('The staged Skill differs from the current source; stage again')
            if name.startswith('mylevis-hub/references/') and (SKILL_PATH.parent / name).read_bytes() != expected:
                raise ValueError(f'GitHub install differs from the staged {name}; stage again')
        with ZipFile(output / 'workbuddy' / 'mylevis-hub.zip') as connector:
            shared = workbuddy_files(files, version)
            if sorted(connector.namelist()) != sorted(shared):
                raise ValueError('WorkBuddy package contains missing or extra files; stage again')
            for name, content in shared.items():
                if connector.read(name) != content:
                    raise ValueError(f'The WorkBuddy package has different {name}; stage again')
    guide = guide_bytes.decode()
    if guide_bytes != (ROOT / 'docs' / 'quickstart.md').read_text(encoding='utf-8').encode():
        raise ValueError('The staged guide differs from docs/quickstart.md')
    if render_guide(guide, version, sha256(archive_bytes).hexdigest()) != guide:
        raise ValueError('The guide version, ZIP link or SHA-256 does not match the release')
    if verify_published:
        for path, expected in zip(paths, (archive_bytes, stable_bytes, guide_bytes), strict=True):
            with urlopen(OSS + path, timeout=15) as response:
                if response.read(len(expected) + 1) != expected:
                    raise ValueError(f'Published object differs from the staged release: {path}')
    temp = output / 'latest.json.tmp'
    temp.write_bytes((json.dumps({'version': version}, separators=(',', ':')) + '\n').encode())
    temp.replace(output / 'latest.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('stage', 'mark'))
    parser.add_argument('output', type=Path)
    parser.add_argument('--verify-published', action='store_true', help='Verify the three public OSS objects before marking')
    args = parser.parse_args()
    if args.verify_published and args.action != 'mark':
        parser.error('--verify-published applies to mark')
    try:
        version = skill_version((SKILL_PATH / 'SKILL.md').read_text(encoding='utf-8'))
        if args.action == 'stage':
            stage(args.output, version)
        else:
            mark(args.output, version, args.verify_published)
    except (ValueError, OSError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
