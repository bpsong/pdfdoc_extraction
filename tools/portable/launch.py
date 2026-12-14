"""First launch and local supervision for the portable Windows distribution."""

from __future__ import annotations

import _thread
import argparse
import os
from pathlib import Path
import secrets
import socket
import stat
import sys
from tempfile import TemporaryDirectory
import threading
import time
from typing import Any
from urllib.request import ProxyHandler, build_opener
import webbrowser

import bcrypt
import yaml

from modules.auth_utils import validate_password
from modules.config_manager import ConfigManager
from modules.db.connection import managed_connect
from modules.db.repositories import UserRepository
from modules.services.ingress_binding_service import IngressBindingService
from modules.services.pipeline_template_service import PipelineTemplateService
from modules.services.startup_migration_service import initialize_database
from modules.services.task_registry_service import BUILTIN_TASKS
from modules.services.validation_facade import ValidationFacade
from tools.portable.cloud_key import configure_cloud

ALIAS = "llamacloud-primary"


def starter(folder: Path) -> dict[str, Any]:
    """Define an editable invoice/receipt pipeline using only a secret alias."""
    def step(key: str, **params: Any) -> dict[str, Any]:
        module, name = BUILTIN_TASKS[key]
        return {"module": module, "class": name, "params": params, "on_error": "stop"}

    tasks = {
        "llamacloud_split": step(
            "llamacloud_split", enabled=True, api_key={"$secret": ALIAS},
            categories=[
                {"name": "invoice", "description": "An invoice requesting payment for goods or services."},
                {"name": "receipt", "description": "A sales receipt confirming payment received."},
            ],
            split_dir=str(folder / "split"),
        ),
        "extract_pdf": step(
            "extract_pdf", api_key={"$secret": ALIAS}, tier="agentic", extraction_target="per_doc",
            fields={
                "document_number": {"type": "str", "alias": "Invoice or receipt number"},
                "supplier": {"type": "str", "alias": "Supplier or merchant name"},
                "total": {"type": "str", "alias": "Total amount including currency"},
            },
        ),
        "store_metadata_as_json": step(
            "store_metadata_as_json", data_dir=str(folder / "exports"), filename="{id}.json",
        ),
    }
    return {"schema_version": 1, "pipeline": list(tasks), "tasks": tasks}


def new_settings(folder: Path, port: int) -> dict[str, Any]:
    """Create a deployment with independent paths and signing key."""
    return {
        "database": {"path": str(folder / "app_state.sqlite3")},
        "web": {
            "host": "127.0.0.1", "port": port, "allowed_hosts": ["127.0.0.1", "localhost"],
            "upload_dir": str(folder / "uploads"), "secret_key": secrets.token_urlsafe(48),
        },
        "watch_folder": {
            "dir": str(folder / "watch"), "processing_dir": str(folder / "processing"),
            "polling_interval": 2,
        },
        "use_llamacloud_environment": True,
    }


def setup(folder: Path, port: int = 8765) -> ConfigManager:
    """Provision a fresh workspace without changing existing accounts or pipelines."""
    folder.mkdir(exist_ok=True, parents=True)
    for name in ("watch", "uploads", "processing", "split", "exports"):
        (folder / name).mkdir(exist_ok=True)
    path = folder / "config.yaml"
    database = folder / "app_state.sqlite3"
    if not path.exists():
        if database.exists():
            raise RuntimeError("Restore the missing DocFlowData/config.yaml before starting.")
        tmp = path.with_suffix(".new")
        tmp.write_text(yaml.safe_dump(new_settings(folder, port)), encoding="utf-8")
        tmp.replace(path)
    config = ConfigManager(path)
    if (config.get("web.host") != "127.0.0.1"
            or Path(config.get("database.path")) != database):
        raise RuntimeError("Portable deployment paths changed. Use the original data folder.")
    if database.exists():
        return config
    with TemporaryDirectory(dir=folder) as staging:
        temp_db = Path(staging) / database.name
        settings = config.get_all()
        settings["database"]["path"] = str(temp_db)
        config.replace_config(settings)
        _provision(config, folder)
        temp_db.rename(database)
    return ConfigManager(path)


def _provision(config: ConfigManager, folder: Path) -> None:
    """Only publish the new database once the entire setup succeeds."""
    initialize_database(config)
    with managed_connect(config) as conn:
        users = UserRepository(conn)
        password = secrets.token_urlsafe(18) + "aA7!"
        validate_password(password)
        print("\nFirst launch. Save this password before continuing. It is shown only once.")
        print("Username: admin")
        print(f"Password: {password}")
        input("Press Enter after saving the password. ")
        aliases = set(config.get("pipeline_secrets", {}))
        service = PipelineTemplateService(
            conn, validation=ValidationFacade(config), configured_secret_aliases=aliases,
        )
        created = service.create_template(
            template_key="cloud-documents", name="LlamaCloud invoices and receipts",
            initial_definition=starter(folder), user="admin",
        )
        template_id = created["template"]["id"]
        if ALIAS in aliases:
            published = service.publish(template_id, expected_revision=1, user="admin")
            service.update_template(template_id, status="active", user="admin")
            IngressBindingService(conn, config).create(
                folder_path=str(folder / "watch"), enabled=False,
                pipeline_version_id=published["version"]["id"], user="admin",
            )
            print("\nStarter pipeline published. Enable the folder in Admin > Watch folders.")
        else:
            print("\nStarter draft saved. Supply a key on restart, then publish and activate it.")
        users.initialize({
            name: bcrypt.hashpw(value.encode(), bcrypt.gensalt(12)).decode()
            for name, value in (("admin", password), ("operator", secrets.token_urlsafe(32)))
        })


def notify_when_ready(port: int, browser: bool, folder: Path) -> None:
    """Open the login screen only after the supervised services report readiness."""
    url = f"http://127.0.0.1:{port}"
    opener = build_opener(ProxyHandler({}))
    for _ in range(180):
        try:
            with opener.open(url + "/health/ready", timeout=2) as reply:
                if reply.status == 200:
                    break
        except OSError:
            pass
        time.sleep(1)
    else:
        print("Startup is taking longer than expected. Check DocFlowData/app.supervisor.log.")
        return
    print(f"\nDocFlow ready at {url}/login")
    print("Keep this window open. Press Ctrl+C to stop DocFlow.")
    if browser:
        webbrowser.open(url + "/login")
    else:
        # A blocking stdin read can hold a Windows pipe needed by later subprocesses.
        while not (folder / "stop.request").is_file():
            time.sleep(0.5)
        _thread.interrupt_main()


def run() -> None:
    """Use the unmodified supervisor with the bundled interpreter and local configuration."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--set-key", action="store_true")
    args = parser.parse_args()
    folder = Path(os.environ["DOCFLOW_DATA"]).resolve()
    for name in list(os.environ):
        if name.startswith(("PREFECT_", "DOCFLOW_")):
            del os.environ[name]
    os.environ.update(
        APP_ENV="production", USE_RELOAD="false", PREFECT_HOME=str(folder / "prefect"),
        PREFECT_SERVER_ANALYTICS_ENABLED="false", PREFECT_LOGGING_TO_API_ENABLED="false",
        CONFIG_PATH=str(folder / "config.yaml"),
    )
    if not (folder / "app_state.sqlite3").exists() and stat.S_ISREG(os.fstat(sys.stdout.fileno()).st_mode):
        raise RuntimeError("Open DocFlow directly for first-time password setup.")
    try:
        if not configure_cloud(folder, args.set_key):
            return
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
        return
    config = setup(folder)
    port = int(config.get("web.port"))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))
    print(f"Starting DocFlow on port {port} ...")
    import main

    threading.Thread(
        target=notify_when_ready, args=(port, not args.no_browser, folder), daemon=True,
    ).start()
    sys.argv = ["main.py", "--config-path", str(folder / "config.yaml")]
    main.main()


if __name__ == "__main__":
    run()
