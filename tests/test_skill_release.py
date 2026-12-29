import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]


class SkillReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.source = root / 'source'
        self.output = root / 'output'
        for relative in ('skills/mylevis-hub', 'connectors/workbuddy'):
            shutil.copytree(ROOT / relative, self.source / relative, ignore=shutil.ignore_patterns('references'))
        for relative in ('scripts/prepare_skill_release.py', 'docs/quickstart.md', 'data/agent-help.json'):
            target = self.source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        self.feed = self.source / 'data' / 'agent-help.json'

    def release(self, action, *, check=True):
        return subprocess.run(
            [sys.executable, str(self.source / 'scripts' / 'prepare_skill_release.py'), action, str(self.output)],
            capture_output=True, text=True, check=check,
        )

    def test_marker_matches_the_downloads_and_guide(self):
        self.release('stage')
        marker = self.output / 'latest.json'
        self.assertFalse(marker.exists())
        self.release('mark')
        payload = json.loads(marker.read_text(encoding='utf-8'))
        self.assertEqual(list(payload), ['version'])
        version = payload['version']
        pinned = self.output / 'skills' / version / 'mylevis-hub.zip'
        stable = self.output / 'skills' / 'mylevis-hub.zip'
        guide = (self.output / 'guide.md').read_text(encoding='utf-8')
        self.assertEqual(pinned.read_bytes(), stable.read_bytes())
        self.assertIn(f'Skill {version} ZIP', guide)
        self.assertIn(hashlib.sha256(pinned.read_bytes()).hexdigest(), guide)
        with ZipFile(pinned) as archive:
            self.assertCountEqual(archive.namelist(), {
                'mylevis-hub/SKILL.md', 'mylevis-hub/agents/openai.yaml',
                *self.check_index(archive, 'mylevis-hub'),
            })
            self.assertIn(f'version: "{version}"', archive.read('mylevis-hub/SKILL.md').decode())

    def check_index(self, archive, folder):
        refs = self.source / 'skills' / 'mylevis-hub' / 'references'
        files = set()

        def read(name):
            path = f'{folder}/references/{name}'
            data = archive.read(path)
            self.assertLessEqual(len(data), 128 * 1024, path)
            self.assertEqual(data, (refs / name).read_bytes(), path)
            files.add(path)
            return data

        catalog = read('agent-help.json')
        rows = json.loads(catalog)['sections']
        original = json.loads(self.feed.read_bytes())['sections']
        expected = {item['id']: item for item in original}
        self.assertCountEqual([row['id'] for row in rows], list(expected))
        parts = {}
        stored_ids = []
        for row in rows:
            key = row['id']
            if not key.startswith('mcp:'):
                self.assertEqual(row, expected[key])
                continue
            self.assertEqual(set(row), {'id', 'title', 'file', 'lines'})
            self.assertEqual(row['title'], expected[key].get('title', ''))
            service = key[4:].split('__', 1)[0]
            name = row['file']
            self.assertTrue(name.startswith(f'tools/{service}-'), name)
            if name not in parts:
                part = read(name)
                stored_ids.extend(item['id'] for item in json.loads(part))
                parts[name] = part.splitlines()
            start, end = row['lines']
            self.assertGreaterEqual(start, 1)
            self.assertLessEqual(end, len(parts[name]))
            tool = json.loads(b'\n'.join(parts[name][start - 1:end]).strip().rstrip(b','))
            self.assertEqual(tool, expected[key], key)
            self.assertIsInstance(tool['inputSchema'], dict, key)
        self.assertTrue(stored_ids)
        self.assertCountEqual(stored_ids, [key for key in expected if key.startswith('mcp:')])
        return files

    def test_incomplete_release_leaves_the_previous_marker_in_place(self):
        self.release('stage')
        self.release('mark')
        marker = self.output / 'latest.json'
        previous = marker.read_bytes()
        stable = self.output / 'skills' / 'mylevis-hub.zip'
        stable.write_bytes(b'different archive')
        result = self.release('mark', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_bytes(), previous)

    def test_compact_index_can_be_searched_and_read_by_line_after_install(self):
        tool = {'id': 'mcp:service__example', 'inputSchema': {'properties': {'size': {'maximum': 10}}}}
        self.feed.write_text(json.dumps({'sections': [tool]}), encoding='utf-8')
        self.release('stage')
        self.release('mark')
        with ZipFile(self.output / 'skills' / 'mylevis-hub.zip') as archive:
            text = archive.read('mylevis-hub/references/agent-help.json').decode()
            row, = json.loads(text)['sections']
            self.assertEqual(row['file'], 'tools/service-01.json')
            self.assertNotIn('inputSchema', text)
            hit, = [line for line in text.splitlines() if tool['id'] in line]
            self.assertEqual(json.loads(hit.strip().rstrip(',')), row)
            self.assertEqual(json.loads(archive.read('mylevis-hub/references/' + row['file'])), [tool])

    def test_split_uses_utf8_bytes_and_preserves_complete_tools(self):
        tools = [
            {'id': f'mcp:shop__item{i}', 'title': '查询', 'inputSchema': {}, 'text': '评' * 23000}
            for i in range(2)
        ]
        self.feed.write_text(json.dumps({'sections': tools}), encoding='utf-8')
        self.release('stage')
        with ZipFile(self.output / 'skills' / 'mylevis-hub.zip') as archive:
            self.check_index(archive, 'mylevis-hub')
            self.assertIn('mylevis-hub/references/tools/shop-02.json', archive.namelist())

    def test_stage_rejects_unaddressable_tools(self):
        tool = {'id': 'mcp:shop__lookup', 'title': 'Lookup', 'inputSchema': {}}
        for cause, entries in {
            'duplicate': [tool, tool],
            'unsafe service': [dict(tool, id='mcp:../bad__lookup')],
            'unsafe tool name': [dict(tool, id='mcp:shop__../bad')],
            'oversized tool': [dict(tool, text='评' * 44000)],
            'oversized catalog': [dict(tool, id=f'mcp:shop__{i}', title='评' * 23000) for i in range(2)],
        }.items():
            with self.subTest(cause=cause):
                self.feed.write_text(json.dumps({'sections': entries}), encoding='utf-8')
                result = self.release('stage', check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Traceback', result.stderr)
                self.assertFalse((self.output / 'skills' / 'mylevis-hub.zip').exists())

    def test_stage_rejects_a_text_only_tool_index(self):
        self.feed.write_text('{"sections":[{"id":"mcp:service__example","text":"Example"}]}', encoding='utf-8')
        result = self.release('stage', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('inputSchema', result.stderr)
        self.assertFalse((self.output / 'skills' / 'mylevis-hub.zip').exists())

    def test_mark_rejects_a_modified_or_missing_direct_install_shard(self):
        self.release('stage')
        refs = self.source / 'skills' / 'mylevis-hub' / 'references'
        part = next((refs / 'tools').glob('*.json'))
        for change in ('modified', 'missing'):
            with self.subTest(change=change):
                if change == 'modified':
                    part.write_bytes(b'[]')
                else:
                    part.unlink()
                result = self.release('mark', check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Traceback', result.stderr)
                self.assertFalse((self.output / 'latest.json').exists())

    def test_restage_removes_only_previously_indexed_obsolete_shards(self):
        entries = [{'id': f'mcp:{key}__lookup', 'inputSchema': {}} for key in ('store', 'market')]
        entries.append({'id': '/docs/readme', 'file': 'tools/custom-01.json'})
        self.feed.write_text(json.dumps({'sections': entries}), encoding='utf-8')
        self.release('stage')
        tools = self.source / 'skills' / 'mylevis-hub' / 'references' / 'tools'
        obsolete = tools / 'market-01.json'
        self.assertTrue(obsolete.exists())
        user_file = tools / 'custom-01.json'
        user_file.write_bytes(b'{"owner":"user"}')
        self.feed.write_text(json.dumps({'sections': entries[:1]}), encoding='utf-8')
        self.release('stage')
        self.assertFalse(obsolete.exists())
        self.assertEqual(user_file.read_bytes(), b'{"owner":"user"}')
        with ZipFile(self.output / 'skills' / 'mylevis-hub.zip') as archive:
            self.assertEqual([n for n in archive.namelist() if '/tools/' in n],
                             ['mylevis-hub/references/tools/store-01.json'])

    def test_mark_rejects_missing_or_outdated_workbuddy_files(self):
        self.release('stage')
        path = self.output / 'workbuddy' / 'mylevis-hub.zip'
        with ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        index = 'skills/mylevis-hub/references/agent-help.json'
        part = next(name for name in files if '/references/tools/' in name)
        for target, replacement in ((index, b'{}'), (part, b'[]'), (part, None), ('connector-meta.json', b'{}')):
            with self.subTest(target=target, replacement=replacement):
                with ZipFile(path, 'w') as archive:
                    for name, data in files.items():
                        if name == target:
                            data = replacement
                        if data is not None:
                            archive.writestr(name, data)
                result = self.release('mark', check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('WorkBuddy', result.stderr)
                self.assertFalse((self.output / 'latest.json').exists())

    def test_workbuddy_package_reuses_the_skill_and_oauth_connection(self):
        self.release('stage')
        with ZipFile(self.output / 'workbuddy' / 'mylevis-hub.zip') as archive:
            self.assertCountEqual(archive.namelist(), {
                'connector-meta.json', 'mcp.json', 'icon.png',
                'skills/mylevis-hub/SKILL.md', *self.check_index(archive, 'skills/mylevis-hub'),
            })
            source = (self.source / 'skills' / 'mylevis-hub' / 'SKILL.md').read_text(encoding='utf-8')
            self.assertEqual(archive.read('skills/mylevis-hub/SKILL.md').decode(), source)
            metadata = json.loads(archive.read('connector-meta.json'))
            self.assertIn(f'version: "{metadata["version"]}"', source)
            self.assertEqual(metadata['source'], 'mylevis-hub')
            self.assertEqual(metadata['auth_mode'], 'server-side')
            self.assertEqual(metadata['server_auth']['auth_type'], 'mcp_oauth')
            oauth = metadata['server_auth']['data']['mcp_oauth']
            self.assertEqual(oauth['scopes'], 'mcp:call')
            servers = json.loads(archive.read('mcp.json'))['mcpServers']
            self.assertEqual(list(servers), ['mylevis-hub'])
            self.assertEqual(servers['mylevis-hub']['type'], 'streamableHttp')
            self.assertEqual(servers['mylevis-hub']['url'], oauth['server_url'])
            self.assertTrue(oauth['server_url'].startswith('https://'))
            self.assertNotIn('headers', servers['mylevis-hub'])

    def test_guide_changed_after_staging_cannot_be_marked_as_published(self):
        self.release('stage')
        guide = self.output / 'guide.md'
        guide.write_bytes(guide.read_bytes() + b'\nDifferent update instructions.\n')
        result = self.release('mark', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('staged guide differs from docs/quickstart.md', result.stderr)
        self.assertFalse((self.output / 'latest.json').exists())

    def test_stage_keeps_the_repository_guide_in_sync_when_skill_content_changes(self):
        skill = self.source / 'skills' / 'mylevis-hub' / 'SKILL.md'
        skill.write_bytes(skill.read_bytes() + b'\nAdditional usage guidance.\n')
        self.release('stage')
        guide = (self.output / 'guide.md').read_bytes()
        self.assertEqual((self.source / 'docs' / 'quickstart.md').read_bytes(), guide)
        self.release('mark')

    def test_skill_changed_after_staging_cannot_be_marked_as_published(self):
        self.release('stage')
        skill = self.source / 'skills' / 'mylevis-hub' / 'SKILL.md'
        skill.write_bytes(skill.read_bytes() + b'\nNew instructions after staging.\n')
        result = self.release('mark', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('staged Skill differs from the current source', result.stderr)
        self.assertFalse((self.output / 'latest.json').exists())
