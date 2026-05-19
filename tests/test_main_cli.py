from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

from config import AppConfig
from main import _oauth_flow, migrate, parse_args
from tests.conftest import miro_item


def test_parse_args_supports_noninteractive_flags():
    args = parse_args(
        [
            "--board-id",
            "board",
            "--destination-folder",
            "folder",
            "--auto-chunk",
            "--dry-run-output",
            "out",
            "--miro-replay-dir",
            "replay",
            "--manual-oauth",
            "--title-suffix",
            " suffix",
            "--force-lucid-oauth",
            "--keep-previous-upload",
            "--verify-upload",
        ]
    )

    assert args.board_id == "board"
    assert args.destination_folder == "folder"
    assert args.auto_chunk is True
    assert args.dry_run_output == "out"
    assert args.miro_replay_dir == "replay"
    assert args.manual_oauth is True
    assert args.title_suffix == " suffix"
    assert args.force_lucid_oauth is True
    assert args.keep_previous_upload is True
    assert args.verify_upload is True


def test_manual_oauth_prints_url_accepts_pasted_callback_and_skips_browser(
    monkeypatch,
    capsys,
):
    callback_urls = []

    class FakeOAuthServer:
        callback_url = "http://localhost:8088/auth/lucid/callback"

        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            return self

        def handle_callback_url(self, callback_url):
            callback_urls.append(callback_url)
            return 200, "ok"

        def wait_for_code(self):
            return "manual-code"

    monkeypatch.setattr("main.OAuthServer", FakeOAuthServer)
    monkeypatch.setattr(
        "main.webbrowser.open",
        lambda url: (_ for _ in ()).throw(AssertionError("browser should not open")),
    )
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: "http://localhost:8088/auth/lucid/callback?code=manual-code&state=state",
    )

    def url_factory(**kwargs):
        return "https://lucid.app/oauth2/authorize?client_id=test"

    def exchange_factory(**kwargs):
        assert kwargs["code"] == "manual-code"
        return "lucid-token"

    token = _oauth_flow(
        "lucid",
        AppConfig(lucid_client_id="cid", lucid_client_secret="secret"),
        url_factory,
        exchange_factory,
        manual=True,
    )

    assert token == "lucid-token"
    assert callback_urls == [
        "http://localhost:8088/auth/lucid/callback?code=manual-code&state=state"
    ]
    assert "authorization URL" in capsys.readouterr().out


def test_manual_oauth_treats_eof_as_wait_for_local_callback(
    monkeypatch,
    capsys,
):
    class FakeOAuthServer:
        callback_url = "http://localhost:8088/auth/lucid/callback"

        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            return self

        def handle_callback_url(self, callback_url):
            raise AssertionError("No pasted callback should be handled on EOF")

        def wait_for_code(self):
            return "callback-code"

    monkeypatch.setattr("main.OAuthServer", FakeOAuthServer)
    monkeypatch.setattr(
        "main.webbrowser.open",
        lambda url: (_ for _ in ()).throw(AssertionError("browser should not open")),
    )
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: (_ for _ in ()).throw(EOFError()),
    )

    def url_factory(**kwargs):
        return "https://lucid.app/oauth2/authorize?client_id=test"

    def exchange_factory(**kwargs):
        assert kwargs["code"] == "callback-code"
        return "lucid-token"

    token = _oauth_flow(
        "lucid",
        AppConfig(lucid_client_id="cid", lucid_client_secret="secret"),
        url_factory,
        exchange_factory,
        manual=True,
    )

    assert token == "lucid-token"
    assert "No interactive stdin available" in capsys.readouterr().out


def test_auto_oauth_still_prints_url_and_hint_before_opening_browser(
    monkeypatch,
    capsys,
):
    opened_urls = []

    class FakeOAuthServer:
        callback_url = "http://localhost:8088/auth/lucid/callback"

        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            return self

        def wait_for_code(self):
            return "auto-code"

    monkeypatch.setattr("main.OAuthServer", FakeOAuthServer)
    monkeypatch.setattr("main.webbrowser.open", lambda url: opened_urls.append(url))

    def url_factory(**kwargs):
        return "https://lucid.app/oauth2/authorize?client_id=test"

    def exchange_factory(**kwargs):
        assert kwargs["code"] == "auto-code"
        return "lucid-token"

    token = _oauth_flow(
        "lucid",
        AppConfig(lucid_client_id="cid", lucid_client_secret="secret"),
        url_factory,
        exchange_factory,
        manual=False,
    )

    output = capsys.readouterr().out
    assert token == "lucid-token"
    assert opened_urls == ["https://lucid.app/oauth2/authorize?client_id=test"]
    assert "https://lucid.app/oauth2/authorize?client_id=test" in output
    assert "--manual-oauth" in output


def test_authenticate_lucid_persists_token_to_env_file(monkeypatch, tmp_path, capsys):
    env_path = tmp_path / ".env"
    env_path.write_text("LUCID_CLIENT_ID=cid\nLUCID_CLIENT_SECRET=secret\n", encoding="utf-8")
    monkeypatch.setattr("main._oauth_flow", lambda *args, **kwargs: "fresh-token")

    from main import authenticate_lucid

    token = authenticate_lucid(
        AppConfig(
            lucid_client_id="cid",
            lucid_client_secret="secret",
            env_file_path=str(env_path),
        ),
        manual=True,
    )

    assert token == "fresh-token"
    assert "LUCID_ACCESS_TOKEN=fresh-token" in env_path.read_text(encoding="utf-8")
    assert "Saved LUCID_ACCESS_TOKEN" in capsys.readouterr().out


def test_authenticate_lucid_uses_existing_token_without_writing(monkeypatch, tmp_path):
    env_path = tmp_path / ".env"
    env_path.write_text("LUCID_ACCESS_TOKEN=existing\n", encoding="utf-8")
    monkeypatch.setattr(
        "main._oauth_flow",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("OAuth should be skipped")),
    )

    from main import authenticate_lucid

    token = authenticate_lucid(
        AppConfig(lucid_access_token="existing", env_file_path=str(env_path)),
        manual=True,
    )

    assert token == "existing"
    assert env_path.read_text(encoding="utf-8") == "LUCID_ACCESS_TOKEN=existing\n"


def test_authenticate_lucid_force_renews_existing_token(monkeypatch, tmp_path):
    env_path = tmp_path / ".env"
    env_path.write_text("LUCID_ACCESS_TOKEN=existing\n", encoding="utf-8")
    monkeypatch.setattr("main._oauth_flow", lambda *args, **kwargs: "fresh-token")

    from main import authenticate_lucid

    token = authenticate_lucid(
        AppConfig(
            lucid_access_token="existing",
            lucid_client_id="cid",
            lucid_client_secret="secret",
            env_file_path=str(env_path),
        ),
        manual=True,
        force=True,
    )

    assert token == "fresh-token"
    assert "LUCID_ACCESS_TOKEN=fresh-token" in env_path.read_text(encoding="utf-8")


def test_migrate_small_board_uses_mocked_clients(monkeypatch, tmp_path, capsys):
    class FakeMiroClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_board(self, board_id):
            return {"id": board_id, "name": "Roadmap"}

        def get_board_items(self, board_id):
            return [miro_item("s1")]

        def get_board_connectors(self, board_id):
            return []

    uploaded = {}

    class FakeLucidClient:
        def __init__(self, *args, **kwargs):
            pass

        def upload_document(self, archive_path, title, folder_id=None):
            uploaded["title"] = title
            uploaded["folder_id"] = folder_id
            return "https://lucid.app/doc"

    monkeypatch.setattr("main.authenticate_miro", lambda config, manual=False: "miro-token")
    monkeypatch.setattr("main.authenticate_lucid", lambda config, manual=False: "lucid-token")
    monkeypatch.setattr("main.MiroClient", FakeMiroClient)
    monkeypatch.setattr("main.LucidClient", FakeLucidClient)

    args = SimpleNamespace(
        board_id="board",
        destination_folder="folder",
        auto_chunk=False,
        dry_run_output=None,
        miro_replay_dir=None,
        manual_oauth=False,
        title_suffix=" 20260518T170000",
    )
    urls = migrate(args, AppConfig(migration_runs_dir=str(tmp_path / "runs")))

    assert urls == ["https://lucid.app/doc"]
    assert uploaded == {"title": "Roadmap 20260518T170000", "folder_id": "folder"}
    output = capsys.readouterr().out
    assert "Migration complete" in output
    assert "MIGRATION FIDELITY REPORT" in output
    assert (tmp_path / "runs" / "latest-run.txt").exists()


def test_migrate_reauthenticates_once_if_lucid_token_rejected_before_upload(
    monkeypatch,
    tmp_path,
    capsys,
):
    from errors import RemoteAuthenticationError

    class FakeMiroClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_board(self, board_id):
            return {"id": board_id, "name": "Roadmap"}

        def get_board_items(self, board_id):
            return [miro_item("s1")]

        def get_board_connectors(self, board_id):
            return []

    auth_calls = []

    def fake_authenticate_lucid(config, manual=False, force=False):
        auth_calls.append(force)
        return "fresh-token" if force else "stale-token"

    upload_tokens = []

    class FakeLucidClient:
        def __init__(self, token, *args, **kwargs):
            self.token = token

        def upload_document(self, archive_path, title, folder_id=None):
            upload_tokens.append(self.token)
            if self.token == "stale-token":
                raise RemoteAuthenticationError("Lucid import failed with HTTP 401.")
            return "https://lucid.app/doc"

    monkeypatch.setattr("main.authenticate_miro", lambda config, manual=False: "miro-token")
    monkeypatch.setattr("main.authenticate_lucid", fake_authenticate_lucid)
    monkeypatch.setattr("main.MiroClient", FakeMiroClient)
    monkeypatch.setattr("main.LucidClient", FakeLucidClient)

    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=False,
        dry_run_output=None,
        miro_replay_dir=None,
        manual_oauth=True,
        title_suffix="",
        force_lucid_oauth=False,
    )

    urls = migrate(args, AppConfig(migration_runs_dir=str(tmp_path / "runs")))

    assert urls == ["https://lucid.app/doc"]
    assert auth_calls == [False, True]
    assert upload_tokens == ["stale-token", "fresh-token"]
    assert "retrying once" in capsys.readouterr().out


def test_migrate_trashes_previous_upload_after_successful_replacement(
    monkeypatch,
    tmp_path,
    capsys,
):
    class FakeMiroClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_board(self, board_id):
            return {"id": board_id, "name": "Roadmap"}

        def get_board_items(self, board_id):
            return [miro_item("s1")]

        def get_board_connectors(self, board_id):
            return []

    runs_dir = tmp_path / "runs"
    previous_run = runs_dir / "20260518T170000-roadmap"
    previous_run.mkdir(parents=True)
    previous_url = "https://lucid.app/lucidchart/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/edit"
    previous_run.joinpath("manifest.json").write_text(
        json.dumps({"uploaded_urls": [previous_url]}),
        encoding="utf-8",
    )
    trashed = []

    class FakeLucidClient:
        def __init__(self, *args, **kwargs):
            pass

        def upload_document(self, archive_path, title, folder_id=None):
            return "https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"

        def trash_document(self, document_id):
            trashed.append(document_id)

    monkeypatch.setattr("main.authenticate_miro", lambda config, manual=False: "miro-token")
    monkeypatch.setattr("main.authenticate_lucid", lambda config, manual=False: "lucid-token")
    monkeypatch.setattr("main.MiroClient", FakeMiroClient)
    monkeypatch.setattr("main.LucidClient", FakeLucidClient)

    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=False,
        dry_run_output=None,
        miro_replay_dir=None,
        manual_oauth=False,
        title_suffix="",
        keep_previous_upload=False,
    )

    urls = migrate(args, AppConfig(migration_runs_dir=str(runs_dir)))

    assert urls == ["https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"]
    assert trashed == ["aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"]
    output = capsys.readouterr().out
    assert "Trashed previous Lucid migration document" in output


def test_migrate_can_keep_previous_upload(monkeypatch, tmp_path):
    class FakeMiroClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_board(self, board_id):
            return {"id": board_id, "name": "Roadmap"}

        def get_board_items(self, board_id):
            return [miro_item("s1")]

        def get_board_connectors(self, board_id):
            return []

    runs_dir = tmp_path / "runs"
    previous_run = runs_dir / "20260518T170000-roadmap"
    previous_run.mkdir(parents=True)
    previous_run.joinpath("manifest.json").write_text(
        json.dumps(
            {
                "uploaded_urls": [
                    "https://lucid.app/lucidchart/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/edit"
                ]
            }
        ),
        encoding="utf-8",
    )

    class FakeLucidClient:
        def __init__(self, *args, **kwargs):
            pass

        def upload_document(self, archive_path, title, folder_id=None):
            return "https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"

        def trash_document(self, document_id):
            raise AssertionError("Previous upload should be kept")

    monkeypatch.setattr("main.authenticate_miro", lambda config, manual=False: "miro-token")
    monkeypatch.setattr("main.authenticate_lucid", lambda config, manual=False: "lucid-token")
    monkeypatch.setattr("main.MiroClient", FakeMiroClient)
    monkeypatch.setattr("main.LucidClient", FakeLucidClient)

    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=False,
        dry_run_output=None,
        miro_replay_dir=None,
        manual_oauth=False,
        title_suffix="",
        keep_previous_upload=True,
    )

    assert migrate(args, AppConfig(migration_runs_dir=str(runs_dir))) == [
        "https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"
    ]


def test_migrate_can_verify_upload_read_only(monkeypatch, tmp_path):
    class FakeMiroClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_board(self, board_id):
            return {"id": board_id, "name": "Roadmap"}

        def get_board_items(self, board_id):
            return [miro_item("s1")]

        def get_board_connectors(self, board_id):
            return []

    class FakeLucidClient:
        def __init__(self, *args, **kwargs):
            pass

        def upload_document(self, archive_path, title, folder_id=None):
            return "https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"

        def get_document(self, document_id):
            return {"documentId": document_id, "title": "Roadmap", "canEdit": True}

        def get_document_contents(self, document_id):
            return {"pages": [{"items": {"shapes": [{"id": "shape_s1"}], "lines": []}}]}

        def trash_document(self, document_id):
            raise AssertionError("No previous upload should be trashed")

    monkeypatch.setattr("main.authenticate_miro", lambda config, manual=False: "miro-token")
    monkeypatch.setattr("main.authenticate_lucid", lambda config, manual=False: "lucid-token")
    monkeypatch.setattr("main.MiroClient", FakeMiroClient)
    monkeypatch.setattr("main.LucidClient", FakeLucidClient)

    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=False,
        dry_run_output=None,
        miro_replay_dir=None,
        manual_oauth=False,
        title_suffix="",
        keep_previous_upload=False,
        verify_upload=True,
    )

    urls = migrate(args, AppConfig(migration_runs_dir=str(tmp_path / "runs")))
    latest = Path((tmp_path / "runs" / "latest-run.txt").read_text(encoding="utf-8").strip())

    assert urls == ["https://lucid.app/lucidchart/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb/edit"]
    verification = json.loads(
        (latest / "post-upload-verification.json").read_text(encoding="utf-8")
    )
    assert verification["documents"][0]["metadata_status"] == "ok"
    assert verification["documents"][0]["observed_shapes"] == 1


def test_migrate_oversized_board_auto_chunks_and_warns_about_cross_connectors(
    monkeypatch,
    tmp_path,
    capsys,
):
    class FakeMiroClient:
        def __init__(self, *args, **kwargs):
            pass

        def get_board(self, board_id):
            return {"id": board_id, "name": "Roadmap"}

        def get_board_items(self, board_id):
            return [miro_item("a", x=0), miro_item("b", x=1000)]

        def get_board_connectors(self, board_id):
            return [{"id": "c1", "startItem": {"id": "a"}, "endItem": {"id": "b"}}]

    uploaded_titles = []

    class FakeLucidClient:
        def __init__(self, *args, **kwargs):
            pass

        def upload_document(self, archive_path, title, folder_id=None):
            uploaded_titles.append(title)
            return f"https://lucid.app/{len(uploaded_titles)}"

    monkeypatch.setattr("main.authenticate_miro", lambda config, manual=False: "miro-token")
    monkeypatch.setattr("main.authenticate_lucid", lambda config, manual=False: "lucid-token")
    monkeypatch.setattr("main.MiroClient", FakeMiroClient)
    monkeypatch.setattr("main.LucidClient", FakeLucidClient)

    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=True,
        dry_run_output=None,
        miro_replay_dir=None,
        manual_oauth=False,
        title_suffix="",
    )
    urls = migrate(
        args,
        AppConfig(lucid_json_safe_limit_bytes=1000, migration_runs_dir=str(tmp_path / "runs")),
    )

    assert urls == ["https://lucid.app/1", "https://lucid.app/2"]
    assert uploaded_titles == ["Roadmap - Part 1", "Roadmap - Part 2"]
    output = capsys.readouterr().out
    assert "too large" in output
    assert "cross-chunk connector" in output
    assert "MIGRATION FIDELITY REPORT" in output


def test_migrate_dry_run_replay_skips_auth_and_writes_archive_report(
    tmp_path,
    monkeypatch,
    capsys,
):
    replay_dir = tmp_path / "replay"
    replay_dir.mkdir()
    (replay_dir / "board.json").write_text(
        json.dumps({"id": "board", "name": "Replay Roadmap"}),
        encoding="utf-8",
    )
    (replay_dir / "items.json").write_text(
        json.dumps({"data": [miro_item("s1")]}),
        encoding="utf-8",
    )
    (replay_dir / "connectors.json").write_text(json.dumps([]), encoding="utf-8")

    monkeypatch.setattr(
        "main.authenticate_miro",
        lambda config, manual=False: (_ for _ in ()).throw(
            AssertionError("Miro auth should be skipped")
        ),
    )
    monkeypatch.setattr(
        "main.authenticate_lucid",
        lambda config, manual=False: (_ for _ in ()).throw(
            AssertionError("Lucid auth should be skipped")
        ),
    )

    output_dir = tmp_path / "dry-run"
    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=False,
        dry_run_output=str(output_dir),
        miro_replay_dir=str(replay_dir),
        manual_oauth=False,
        title_suffix="",
    )

    outputs = migrate(args, AppConfig(migration_runs_dir=str(tmp_path / "runs")))

    assert len(outputs) == 2
    archive_path = output_dir / "01-replay-roadmap.lucid"
    report_path = output_dir / "migration-report.md"
    assert str(archive_path) in outputs
    assert str(report_path) in outputs
    assert archive_path.exists()
    assert report_path.exists()
    with zipfile.ZipFile(archive_path) as archive:
        document_json = json.loads(archive.read("document.json").decode("utf-8"))
    assert document_json["pages"][0]["title"] == "Replay Roadmap"
    assert "Dry run: yes" in report_path.read_text(encoding="utf-8")
    report = report_path.read_text(encoding="utf-8")
    assert "MIGRATION FIDELITY REPORT" in report
    assert "Fidelity Scope" in report
    assert "Replay source:" in report
    output = capsys.readouterr().out
    assert "No Lucid upload was attempted" in output
    assert "Persistent run archive" in output
    assert (tmp_path / "runs" / "latest-run.txt").exists()


def test_migrate_chunked_dry_run_writes_multiple_archives_from_replay(
    tmp_path,
    monkeypatch,
):
    replay_dir = tmp_path / "replay"
    replay_dir.mkdir()
    (replay_dir / "metadata.json").write_text(
        json.dumps({"id": "board", "title": "Replay Chunks"}),
        encoding="utf-8",
    )
    (replay_dir / "items.json").write_text(
        json.dumps([miro_item("a", x=0), miro_item("b", x=1000)]),
        encoding="utf-8",
    )
    (replay_dir / "connectors.json").write_text(
        json.dumps([{"id": "c1", "startItem": {"id": "a"}, "endItem": {"id": "b"}}]),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "main.authenticate_lucid",
        lambda config, manual=False: (_ for _ in ()).throw(
            AssertionError("Lucid auth should be skipped")
        ),
    )

    output_file = tmp_path / "import.lucid"
    args = SimpleNamespace(
        board_id="board",
        destination_folder=None,
        auto_chunk=True,
        dry_run_output=str(output_file),
        miro_replay_dir=str(replay_dir),
        manual_oauth=False,
        title_suffix="",
    )

    outputs = migrate(
        args,
        AppConfig(lucid_json_safe_limit_bytes=1000, migration_runs_dir=str(tmp_path / "runs")),
    )

    assert str(tmp_path / "import-part-1.lucid") in outputs
    assert str(tmp_path / "import-part-2.lucid") in outputs
    assert str(tmp_path / "import.report.md") in outputs
    assert "cross-chunk connector" in (tmp_path / "import.report.md").read_text(encoding="utf-8")
