"""Explicit local demo account provisioning; never overwrite an existing login."""
import argparse
from datetime import datetime, timezone
import json
import secrets

from .auth import PASSWORDS, Settings
from .store import Store


def provision_accounts(settings):
    store = Store(settings.db_path)
    path = settings.root / "data/app/local-logins.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    else:
        if store.users():
            return {"status": "existing_accounts_preserved", "credentials_file": None}
        data = {"purpose": "Bharat GST local development only", "created_at": datetime.now(timezone.utc).isoformat(),
            "accounts": [{"username": name, "password": secrets.token_urlsafe(20), "role": role, "plan": plan}
                for name, role, plan in [("admin", "admin", "pro"), ("plus.user", "user", "plus"), ("pro.user", "user", "pro")]]}
        path.parent.mkdir(parents=True, exist_ok=True)
        # Save before creating users so an interrupted first run can resume.
        with path.open("x", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        path.chmod(0o600)
    for account in data["accounts"]:
        existing = store.user(username=account["username"])
        if existing:
            if not PASSWORDS.verify(account["password"], existing["password_hash"]):
                raise ValueError("Local credential file no longer matches an account; existing password was preserved")
            continue
        store.create_user(account["username"], PASSWORDS.hash(account["password"]), account["plan"], account["role"],
                          bootstrap=account["role"] == "admin")
    return {"status": "local_accounts_ready", "credentials_file": str(path),
            "accounts": [{k: account[k] for k in ["username", "role", "plan"]} for account in data["accounts"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create-demo-accounts", action="store_true", required=True)
    parser.parse_args()
    settings = Settings.local()
    result = provision_accounts(settings)
    result.update(retriever=settings.retriever, generation=settings.generation,
                  gemini_key_present=bool(settings.gemini_key), firm_export_enabled=settings.gemini_allow_firm_content)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
