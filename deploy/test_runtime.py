"""Launcher contract checks: no Docker, providers, credentials or customer data."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import start
import check_lock


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        corpus = self.root / "data/app/corpus.json"
        corpus.parent.mkdir(parents=True)
        corpus.write_text('{}', encoding='utf-8')
        self.env = {"GST_STORAGE_ROOT": str(self.root), "GST_JWT_SECRET": "test-only-placeholder-32-bytes-long"}

    def test_accepts_mounted_root_with_data_child(self):
        self.assertEqual(start.validate(self.env, lambda _: True), (self.root, 8000))
        self.assertFalse((self.root / "data/app/gstrag.sqlite3").exists())

    def test_rejects_ephemeral_directory(self):
        with self.assertRaisesRegex(ValueError, "mount"):
            start.validate(self.env, lambda _: False)

    def test_requires_private_jwt_without_creating_key(self):
        del self.env['GST_JWT_SECRET']
        with self.assertRaisesRegex(ValueError, 'JWT'):
            start.validate(self.env, lambda _: True)
        self.assertFalse((self.root / 'data/app/jwt.key').exists())

    def test_requires_private_corpus(self):
        (self.root / 'data/app/corpus.json').unlink()
        with self.assertRaisesRegex(ValueError, 'provision'):
            start.validate(self.env, lambda _: True)

    def test_rejects_wrong_railway_mount(self):
        self.env['RAILWAY_VOLUME_MOUNT_PATH'] = str(self.root / 'other')
        with self.assertRaisesRegex(ValueError, 'equal'):
            start.validate(self.env, lambda _: True)

    def test_invalid_startup_prints_no_secret_or_traceback(self):
        output = io.StringIO()
        with patch.object(start, 'validate', side_effect=ValueError(self.env['GST_JWT_SECRET'])), contextlib.redirect_stderr(output):
            self.assertEqual(start.main(), 1)
        self.assertNotIn(self.env['GST_JWT_SECRET'], output.getvalue())
        self.assertNotIn('Traceback', output.getvalue())

    def test_cpu_lock_guard(self):
        path = self.root / 'uv.lock'
        for registry, succeeds in [('https://pypi.org/simple', False), ('https://download.pytorch.org/whl/cpu', True)]:
            path.write_text('\n'.join(f'[[package]]\nname = "{name}"\nsource = {{ registry = "{registry}" }}' for name in ('torch', 'torchvision')), encoding='utf-8')
            if succeeds:
                check_lock.check(path)
            else:
                with self.assertRaisesRegex(ValueError, 'pytorch-cpu'):
                    check_lock.check(path)

    def provision_synthetic_corpus(self):
        pdf = self.root / 'data/sources/synthetic.pdf'
        pdf.parent.mkdir(parents=True)
        pdf.write_bytes(b'%PDF-1.4\n% synthetic preflight fixture only\n')
        source = {'document_id': 'synthetic', 'source_type': 'firm_book',
                  'pdf_path': 'data/sources/synthetic.pdf',
                  'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest()}
        (self.root / 'data/app/corpus.json').write_text(json.dumps({
            'records': [{'document_id': 'synthetic', 'source_type': 'firm_book', 'plan_required': 'pro'}],
            'sources': [source], 'links': []}), encoding='utf-8')
        return pdf

    def test_read_only_preflight_checks_real_corpus_without_database(self):
        self.provision_synthetic_corpus()
        with patch.dict(os.environ, self.env, clear=True), patch.object(start.os.path, 'ismount', return_value=True), \
             patch.object(start.sys, 'argv', ['start.py', '--check']), \
             patch('gst_rag.token_budget.load_budget_tokenizer'), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(start.main(), 0)
        self.assertFalse((self.root / 'data/app/gstrag.sqlite3').exists())

    def test_modified_pdf_blocks_start_before_database(self):
        self.provision_synthetic_corpus().write_bytes(b'changed')
        with patch.dict(os.environ, self.env, clear=True), patch.object(start.os.path, 'ismount', return_value=True), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(start.main(), 1)
        self.assertFalse((self.root / 'data/app/gstrag.sqlite3').exists())

    def test_executes_one_worker_on_assigned_port(self):
        self.provision_synthetic_corpus()
        with patch.dict(os.environ, {**self.env, 'PORT': '8123'}, clear=True), \
             patch.object(start.os.path, 'ismount', return_value=True), \
             patch.object(start.sys, 'argv', ['start.py']), \
             patch('gst_rag.token_budget.load_budget_tokenizer'), patch.object(start.os, 'execv') as execute:
            start.main()
        argv = execute.call_args.args[1]
        self.assertEqual(argv[argv.index('--workers') + 1], '1')
        self.assertEqual(argv[argv.index('--port') + 1], '8123')
        self.assertNotIn('--reload', argv)


if __name__ == '__main__':
    unittest.main()
