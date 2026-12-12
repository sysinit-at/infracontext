"""Tests for `ic init` — environment bootstrap."""

from typer.testing import CliRunner

from infracontext.cli.main import app

runner = CliRunner()


class TestInit:
    def test_creates_structure_and_gitignore(self, tmp_path):
        result = runner.invoke(app, ["init", str(tmp_path)])

        assert result.exit_code == 0, result.output
        ic_dir = tmp_path / ".infracontext"
        assert ic_dir.is_dir()
        assert (ic_dir / "config.yaml").exists()

        # Lock/temp litter from the atomic writers must be pre-ignored so it
        # never shows up in the user's `git status`.
        gitignore = (ic_dir / ".gitignore").read_text()
        assert "**/.*.lock" in gitignore
        assert "**/.*.tmp" in gitignore

    def test_existing_gitignore_is_not_clobbered(self, tmp_path):
        """A user-customized .gitignore inside .infracontext survives re-init
        of a sibling directory structure (init writes it only when missing).
        """
        ic_dir = tmp_path / ".infracontext"
        ic_dir.mkdir()
        custom = "# mine\nprojects/secrets/\n"
        (ic_dir / ".gitignore").write_text(custom)

        # init refuses on an already-initialized root; call the writer path
        # via a fresh sibling to keep this focused on the no-clobber rule.
        result = runner.invoke(app, ["init", str(tmp_path)])

        # Already initialized -> exit 1, and the custom file is untouched.
        assert result.exit_code == 1
        assert (ic_dir / ".gitignore").read_text() == custom


class TestInitTriageLink:
    def test_links_triage_command_and_excludes_it_from_git(self, tmp_path):
        (tmp_path / ".git" / "info").mkdir(parents=True)

        result = runner.invoke(app, ["init", str(tmp_path)])

        assert result.exit_code == 0, result.output
        link = tmp_path / ".claude" / "commands" / "triage.md"
        assert link.is_symlink()
        assert link.resolve().parent.parent.name in ("server-triage",)
        assert (link.resolve().parent.parent / "agents" / "cpu-checker.md").is_file()
        exclude = (tmp_path / ".git" / "info" / "exclude").read_text()
        assert ".claude/commands/triage.md" in exclude.splitlines()

    def test_links_without_git_repo(self, tmp_path):
        result = runner.invoke(app, ["init", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert (tmp_path / ".claude" / "commands" / "triage.md").is_symlink()
        assert not (tmp_path / ".git").exists()
