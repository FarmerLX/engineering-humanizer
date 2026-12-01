"""Integration checks for personal noncommercial engineering + lieflat workflow."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'scripts'
sys.path.insert(0, str(SCRIPTS))

import detect
from lieflat_engine import VENDOR, reporter
from semantic import summarize


PARAGRAPHS = [
    '先说结论，网关接收查询请求后调用查询服务，返回执行状态。任务执行回执仅表示请求已被接收，不表示查询已经执行成功。',
    '查询服务按照请求中的项目编号过滤数据，默认超时为3 s。缓存只保存上一次查询结果，缓存未命中时需要读取原始记录。',
    '联调目前仍在进行，自动重试计划在下一版实现。现有测试只覆盖单节点场景，生产环境尚未验证，不能据此推断完整性能。',
]


def label_all(data):
    labels = {'rename': '0组', 'cohesion': '明确承接', 'colon': '定义或解释', 'iso3': '部分同构'}
    data = copy.deepcopy(data)
    for group, label in labels.items():
        for item in data[group]:
            item.update(label=label, confidence='高', reason='测试所用的已判读样例。', action='keep')
    return data


class FusionTests(unittest.TestCase):
    def test_vendored_snapshot_matches_manifest_and_keeps_license(self):
        manifest = json.loads((VENDOR / 'UPSTREAM.json').read_text(encoding='utf-8'))
        for name, digest in manifest['files'].items():
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256((VENDOR / name).read_bytes()).hexdigest(), digest)
        self.assertIn('NonCommercial', (VENDOR / 'LICENSE').read_text(encoding='utf-8'))
        self.assertFalse((VENDOR / 'SKILL.md').exists())

    def test_fused_detection_excludes_code_and_keeps_short_sample_candidates(self):
        text = '# 说明\n\n~~~~sh\n先说结论，全面赋能，回执。\n~~~~\n\n' + PARAGRAPHS[0]
        result = detect.analyze([('design.md', text)])
        self.assertTrue(result['meta']['short_sample'])
        self.assertEqual(result['meta']['小标题数'], 1)
        self.assertEqual([hit['line'] for hit in result['hits']['起手式']], [7])
        self.assertTrue(all(hit['line'] == 7 for document in result['engineering'] for hit in document['hits']))
        self.assertFalse(result['scope']['directly_comparable_to_upstream_corpus'])

    def test_unjudged_candidates_are_not_reported_as_negative(self):
        result = detect.candidates([('design.md', '\n\n'.join(PARAGRAPHS))])
        summary = summarize(result)
        self.assertGreater(summary['pending'], 0)
        self.assertEqual(summary['groups']['rename']['judged'], 0)
        self.assertEqual(summary['groups']['rename']['judged_coverage'], 0)

    def test_semantic_extraction_keeps_paragraphs_with_document_links(self):
        text = '# 说明\n\n' + PARAGRAPHS[0] + '详情参见[查询说明](https://example.test/docs/query)。'
        data = detect.candidates([('design.md', text)])
        self.assertEqual(len(data['rename']), 1)
        self.assertEqual(data['rename'][0]['line'], 3)
        self.assertIn('查询说明', data['rename'][0]['para'])
        self.assertNotIn('https://', data['rename'][0]['para'])

    def test_invalid_labels_and_missing_reasons_are_rejected(self):
        data = label_all(detect.candidates([('design.md', PARAGRAPHS[0])]))
        self.assertTrue(data['rename'])
        invalid = copy.deepcopy(data)
        invalid['rename'][0]['label'] = '像AI'
        with self.assertRaises(ValueError):
            summarize(invalid)
        invalid = copy.deepcopy(data)
        invalid['rename'][0].pop('reason')
        with self.assertRaises(ValueError):
            summarize(invalid)

    def test_real_section_boundaries_do_not_form_cohesion_chain(self):
        text = PARAGRAPHS[0] + '\n\n# 实现\n\n' + PARAGRAPHS[1] + '\n\n' + PARAGRAPHS[2]
        data = label_all(detect.candidates([('design.md', text)]))
        self.assertTrue(data['cohesion'][0]['crosses_structure'])
        summary = summarize(data)
        self.assertEqual(summary['files']['design.md']['longest_observed_cohesion_chain'], 1)

    def test_file_boundaries_and_sample_gaps_break_observed_chains(self):
        text = '\n\n'.join(PARAGRAPHS)
        data = label_all(detect.candidates([('a.md', text), ('b.md', text)]))
        summary = summarize(data)
        self.assertEqual(summary['files']['a.md']['longest_observed_cohesion_chain'], 2)
        self.assertEqual(summary['files']['b.md']['longest_observed_cohesion_chain'], 2)
        data['cohesion'][1]['interface_index'] = 4
        summary = summarize(data)
        self.assertEqual(summary['files']['a.md']['longest_observed_cohesion_chain'], 1)

    def test_truncated_samples_report_coverage_and_lower_bound(self):
        data = label_all(detect.candidates([('design.md', '\n\n'.join(PARAGRAPHS))]))
        data['meta']['n_rename'] = 100
        data['meta']['truncated'] = {'rename': 60}
        data['rename'][0]['label'] = '3组及以上'
        summary = summarize(data)
        self.assertLess(summary['groups']['rename']['judged_coverage'], 1)
        self.assertEqual(summary['files']['design.md']['rename_connections_lower_bound'], 3)

    def test_upstream_report_import_does_not_shadow_engineering_detector(self):
        original_path = sys.path[:]
        original_detect = sys.modules['detect']
        engine = reporter()
        self.assertTrue(callable(engine.diff_section_md))
        self.assertIs(sys.modules['detect'], original_detect)
        self.assertEqual(sys.path, original_path)

    def run_cli(self, name, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, args)], capture_output=True, text=True)

    def test_cli_full_pipeline_generates_md_and_html_without_editing_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before, after = root / 'before.md', root / 'after.md'
            text = '# 查询设计\r\n\r\n' + '\r\n\r\n'.join(PARAGRAPHS) + '\r\n\r\n```sh\nTIMEOUT=3 ./query\n```\n'
            before.write_bytes(text.encode('utf-8'))
            after.write_bytes(text.replace('先说结论，', '').encode('utf-8'))
            original = {path: path.read_bytes() for path in (before, after)}
            for name, path in [('before', before), ('after', after)]:
                completed = self.run_cli('detect.py', path, '--json', '--out', root / f'{name}.json')
                self.assertEqual(completed.returncode, 0, completed.stderr)
            completed = self.run_cli('detect.py', before, '--candidates', '--out', root / 'semantic.json')
            self.assertEqual(completed.returncode, 0, completed.stderr)
            sem = label_all(json.loads((root / 'semantic.json').read_text(encoding='utf-8')))
            (root / 'semantic.json').write_text(json.dumps(sem, ensure_ascii=False), encoding='utf-8')
            completed = self.run_cli('semantic.py', root / 'semantic.json')
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)['pending'], 0)
            for format_name in ('md', 'html'):
                output = root / f'report.{format_name}'
                completed = self.run_cli('report.py', before, after, root / 'before.json', root / 'after.json', '--semantic', root / 'semantic.json', '--format', format_name, '--out', output)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                page = output.read_text(encoding='utf-8')
                self.assertIn('统计显著性', page)
                self.assertIn('3 s', page)
                self.assertNotIn('改善/恶化', page)
            for path, content in original.items():
                self.assertEqual(path.read_bytes(), content)

    def test_outputs_cannot_overwrite_manuscripts_or_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before = root / 'before.md'
            before.write_text(PARAGRAPHS[0], encoding='utf-8')
            original = before.read_bytes()
            self.assertEqual(self.run_cli('detect.py', before, '--json', '--out', before).returncode, 2)
            self.assertEqual(before.read_bytes(), original)
            data = root / 'before.json'
            self.assertEqual(self.run_cli('detect.py', before, '--json', '--out', data).returncode, 0)
            data_original = data.read_bytes()
            completed = self.run_cli('report.py', before, before, data, data, '--out', data)
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(data.read_bytes(), data_original)

    def test_report_rejects_metrics_from_different_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before, after = root / 'before.md', root / 'after.md'
            before.write_text(PARAGRAPHS[0], encoding='utf-8')
            after.write_text(PARAGRAPHS[1], encoding='utf-8')
            data = root / 'before.json'
            self.assertEqual(self.run_cli('detect.py', before, '--json', '--out', data).returncode, 0)
            output = root / 'report.md'
            completed = self.run_cli('report.py', before, after, data, data, '--out', output)
            self.assertEqual(completed.returncode, 2)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
