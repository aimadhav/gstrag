"""Explicit local developer provisioning; no remote calls or password reset."""
import json
from pathlib import Path
import tempfile
import unittest

from gst_rag.auth import PASSWORDS, Settings
from gst_rag.local_demo import provision_accounts
from gst_rag.store import Store


class LocalAccounts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.settings = Settings(self.root, self.root / 'data/app/gstrag.sqlite3', 'x' * 32)

    def test_explicit_setup_creates_real_local_roles_without_printing_passwords(self):
        result = provision_accounts(self.settings)
        data = json.loads(Path(result['credentials_file']).read_text(encoding='utf-8'))
        store = Store(self.settings.db_path)
        self.assertEqual(len(store.users()), 3)
        self.assertEqual({(u['role'], u['plan']) for u in store.users()}, {('admin', 'pro'), ('user', 'plus'), ('user', 'pro')})
        for account in data['accounts']:
            self.assertGreaterEqual(len(account['password']), 12)
            self.assertNotIn(account['password'], json.dumps(result))
            self.assertTrue(PASSWORDS.verify(account['password'], store.user(username=account['username'])['password_hash']))

    def test_repeated_setup_preserves_passwords_and_manually_changed_plans(self):
        result = provision_accounts(self.settings)
        path = Path(result['credentials_file'])
        before = path.read_bytes()
        store = Store(self.settings.db_path)
        store.set_plan(store.user(username='plus.user')['id'], 'pro')
        provision_accounts(self.settings)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(len(store.users()), 3)
        self.assertEqual(store.user(username='plus.user')['plan'], 'pro')

    def test_existing_accounts_are_never_overwritten_or_seeded(self):
        store = Store(self.settings.db_path)
        store.create_user('existing-admin', 'untouched-hash', 'pro', 'admin', bootstrap=True)
        result = provision_accounts(self.settings)
        self.assertEqual(result['status'], 'existing_accounts_preserved')
        self.assertIsNone(result['credentials_file'])
        self.assertEqual(len(store.users()), 1)
        self.assertFalse((self.root / 'data/app/local-logins.json').exists())
