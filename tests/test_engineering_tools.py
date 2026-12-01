"""Behavioral checks for read-only scanning and protected engineering content."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from check_preservation import compare
from lint import input_files, scan
from markdown_scope import prose_mask


class EngineeringToolsTests(unittest.TestCase):
    def test_detects_prose_after_protected_blocks_with_original_location(self):
        text = '---\ntitle: 全面赋能\n---\n~~~~shell\necho 全面赋能\n```\n~~~~\n正文全面赋能。\n'
        report = scan(text, "example.md")
        self.assertTrue(report["hits"])
        self.assertTrue(all(hit["line"] == 8 for hit in report["hits"]))
        for hit in report["hits"]:
            line = text.splitlines()[hit["line"] - 1]
            self.assertEqual(line[hit["column"] - 1:][:len(hit["match"])], hit["match"])

    def test_inline_commands_urls_and_paths_are_outside_prose_scope(self):
        text = '运行 ``echo `全面赋能` ``，查看 [说明](https://example.test/契约(a)) 和 /tmp/全面赋能.txt。\n'
        self.assertEqual(scan(text, "example.md")["candidate_count"], 0)

    def test_structural_lines_do_not_produce_style_candidates(self):
        text = '# 全面赋能\n\n> 全面赋能\n\n1. 全面赋能\n\n|名称|说明|\n|---|---|\n|契约|全面赋能|\n'
        self.assertEqual(scan(text, "example.md")["candidate_count"], 0)

    def test_table_without_edge_pipes_and_setext_heading_are_protected(self):
        text = '全面赋能\n========\n\n名称 | 说明\n--- | ---\n契约 | 全面赋能\n'
        self.assertEqual(scan(text, "example.md")["candidate_count"], 0)

    def test_term_candidates_do_not_automatically_declare_error(self):
        text = '消息回执不表示执行成功；控制器使用闭环控制；接口契约由测试验证。'
        report = scan(text, "example.md")
        self.assertEqual({hit["rule"] for hit in report["hits"]}, {"E01"})
        self.assertTrue(all(hit["status"] == "needs_context_review" for hit in report["hits"]))
        self.assertNotIn("score", report)
        self.assertNotIn("probability", report)

    def test_ordinary_conditions_lists_and_transitions_do_not_trigger(self):
        text = '当缓存失效时，系统读取数据库。首先验证输入，其次执行查询。这意味着读取可能失败。\n'
        self.assertEqual(scan(text, "example.md")["candidate_count"], 0)

    def test_sample_limit_does_not_change_counts(self):
        text = '契约和回执需要明确含义，闭环也一样。'
        all_hits = scan(text, "example.md", 20)
        limited = scan(text, "example.md", 1)
        self.assertEqual(all_hits["counts"], limited["counts"])
        self.assertEqual(limited["candidate_count"], 3)
        self.assertEqual(limited["omitted_hits"], 2)

    def test_conservative_handling_of_unterminated_fences(self):
        self.assertEqual(prose_mask('```shell\necho 契约\n').strip(), '')

    def test_prose_rewrite_can_preserve_engineering_artifacts(self):
        before = '# 部署\n\n非常好的问题！配置可能减少延迟，目前尚未验证。\n\n```sh\nAPP_PORT=8080 ./start\n```\n\n查看 [说明](./docs/setup.md)。\n'
        after = before.replace('非常好的问题！', '')
        result = compare(before, after)
        self.assertTrue(result["passed"])
        self.assertFalse(result["fact_review_needed"])

    def test_each_protected_artifact_change_fails_comparison(self):
        cases = [
            ('---\nx: 1\n---\n正文', 'x: 1', 'x: 2'),
            ('# 标题\n正文', '# 标题', '# 新标题'),
            ('~~~sh\necho 1\n~~~\n', 'echo 1', 'echo 2'),
            ('使用 `--dry-run`。', '--dry-run', '--force'),
            ('[安装](./install.md)', './install.md', './remove.md'),
            ('[安装][setup]', 'setup', 'other'),
            ('[setup]: ./install.md\n', './install.md', './remove.md'),
            ('|状态|计划|\n', '计划', '完成'),
            ('1. 先备份\n', '先备份', '直接删除'),
            ('> 仅用于测试\n', '仅用于测试', '可生产部署'),
            ('路径 /var/log/app.log。', '/var/log/app.log', '/tmp/app.log'),
            ('<a id="setup"></a>\n', 'setup', 'other'),
        ]
        for before, source, replacement in cases:
            with self.subTest(before=before):
                self.assertFalse(compare(before, before.replace(source, replacement))["passed"])

    def test_cross_kind_reordering_fails_even_when_values_match(self):
        before = '# 标题\n\n```sh\ntrue\n```\n'
        after = '```sh\ntrue\n```\n\n# 标题\n'
        result = compare(before, after)
        self.assertTrue(all(result["protected_checks"].values()))
        self.assertFalse(result["passed"])

    def test_numbers_and_status_change_are_review_clues(self):
        before = '接口超时3 s，计划上线，尚未验证，可能失败。'
        after = '接口超时5 s，已经上线，验证完成。'
        result = compare(before, after)
        self.assertTrue(result["passed"])
        self.assertTrue(result["fact_review_needed"])
        self.assertNotEqual(result["review_clues"]["before"]["numbers"], result["review_clues"]["after"]["numbers"])

    def test_semantic_change_with_same_counts_is_not_claimed_safe(self):
        result = compare('服务A超时3 s，服务B超时5 s。', '服务A超时5 s，服务B超时3 s。')
        self.assertTrue(result["passed"])
        self.assertFalse(result["fact_review_needed"])
        self.assertIn('仍需人工核对', result["notice"])

    def test_directory_scan_respects_scope_and_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ['visible.md', 'visible.txt', 'code.py', '.hidden.md']:
                (root / name).write_text('全面赋能', encoding='utf-8')
            for folder in ['.git', 'node_modules']:
                (root / folder).mkdir()
                (root / folder / 'excluded.md').write_text('全面赋能', encoding='utf-8')
            (root / 'linked.md').symlink_to(root / 'visible.md')
            self.assertEqual({p.name for p in input_files(root)}, {'visible.md', 'visible.txt'})
            with self.assertRaises(ValueError):
                input_files(root / 'linked.md')

    def test_cli_reports_without_modifying_source_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'README.md'
            content = '# 用法\r\n\r\n正文全面赋能。\r\n'.encode('utf-8')
            path.write_bytes(content)
            completed = subprocess.run([sys.executable, str(SCRIPTS / 'lint.py'), str(path), '--json'], capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertGreater(json.loads(completed.stdout)['files'][0]['candidate_count'], 0)
            self.assertEqual(path.read_bytes(), content)

    def test_cli_reports_read_errors_and_returns_nonzero(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'invalid.md'
            path.write_bytes(b'\xff\xfe')
            completed = subprocess.run([sys.executable, str(SCRIPTS / 'lint.py'), str(path), '--json'], capture_output=True, text=True)
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(len(json.loads(completed.stdout)['errors']), 1)


if __name__ == '__main__':
    unittest.main()
