"""Tests for infracontext.paths — path validation, traversal protection, discovery."""

from unittest.mock import patch

import pytest

from infracontext.paths import (
    INFRACONTEXT_DIR,
    InvalidProjectSlugError,
    ProjectPaths,
    _validate_path_component,
    find_environment_root,
    list_projects,
    project_exists,
    validate_project_slug,
)

# ── validate_project_slug ──────────────────────────────────────────


class TestValidateProjectSlug:
    def test_simple_slug(self):
        assert validate_project_slug("production") == "production"

    def test_hierarchical_slug(self):
        assert validate_project_slug("acme/production") == "acme/production"

    def test_slug_with_dots_dashes_underscores(self):
        assert validate_project_slug("my-project_v2.0") == "my-project_v2.0"

    def test_empty_raises(self):
        with pytest.raises(InvalidProjectSlugError, match="cannot be empty"):
            validate_project_slug("")

    def test_whitespace_only_raises(self):
        with pytest.raises(InvalidProjectSlugError, match="cannot be empty"):
            validate_project_slug("   ")

    def test_traversal_dotdot_raises(self):
        with pytest.raises(InvalidProjectSlugError):
            validate_project_slug("../etc")

    def test_traversal_dotdot_slash_raises(self):
        with pytest.raises(InvalidProjectSlugError):
            validate_project_slug("foo/../../etc")

    def test_invalid_chars_raises(self):
        with pytest.raises(InvalidProjectSlugError):
            validate_project_slug("foo bar")

    def test_two_level_hierarchy_rejected(self):
        with pytest.raises(InvalidProjectSlugError):
            validate_project_slug("a/b/c")

    def test_starts_with_dot_rejected(self):
        with pytest.raises(InvalidProjectSlugError):
            validate_project_slug(".hidden")

    def test_strips_whitespace(self):
        assert validate_project_slug("  prod  ") == "prod"


# ── _validate_path_component ───────────────────────────────────────


class TestValidatePathComponent:
    def test_valid_component(self):
        assert _validate_path_component("vm", "node type") == "vm"

    def test_dot_rejected(self):
        with pytest.raises(ValueError, match="not allowed"):
            _validate_path_component(".", "node type")

    def test_dotdot_rejected(self):
        with pytest.raises(ValueError, match="not allowed"):
            _validate_path_component("..", "node type")

    def test_slash_rejected(self):
        with pytest.raises(ValueError, match="path separators"):
            _validate_path_component("a/b", "slug")

    def test_backslash_rejected(self):
        with pytest.raises(ValueError, match="path separators"):
            _validate_path_component("a\\b", "slug")

    def test_empty_rejected(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            _validate_path_component("", "slug")


# ── ProjectPaths.for_project ──────────────────────────────────────


class TestProjectPathsForProject:
    def test_valid_project(self, tmp_environment):
        paths = ProjectPaths.for_project("myproject", tmp_environment)
        assert paths.root.name == "myproject"
        assert paths.nodes_dir == paths.root / "nodes"

    def test_hierarchical_project(self, tmp_environment):
        paths = ProjectPaths.for_project("acme/prod", tmp_environment)
        assert "acme" in str(paths.root)
        assert "prod" in str(paths.root)

    def test_traversal_literal_rejected(self, tmp_environment):
        with pytest.raises(InvalidProjectSlugError):
            ProjectPaths.for_project("../escape", tmp_environment)

    def test_traversal_resolved_rejected(self, tmp_environment):
        """Symlink-based escape is caught by post-resolve check."""
        # Create a symlink inside projects/ pointing outside
        escape_target = tmp_environment.root.parent / "outside"
        escape_target.mkdir(exist_ok=True)
        link = tmp_environment.projects_dir / "evil"
        link.symlink_to(escape_target)

        with pytest.raises(InvalidProjectSlugError, match="escapes"):
            ProjectPaths.for_project("evil", tmp_environment)

    @pytest.mark.parametrize("slug", ["alias", "alias/prod"])
    def test_project_symlink_cannot_select_a_sibling(self, tmp_environment, slug):
        projects = tmp_environment.projects_dir
        ProjectPaths.for_project("real", tmp_environment).ensure_dirs()
        ProjectPaths.for_project("real/prod", tmp_environment).ensure_dirs()
        (projects / "alias").symlink_to(projects / "real", target_is_directory=True)

        with pytest.raises(InvalidProjectSlugError, match="symlink"):
            ProjectPaths.for_project(slug, tmp_environment)
        assert not project_exists(slug, tmp_environment)
        assert list_projects(tmp_environment) == ["real", "real/prod"]

    def test_node_file_path(self, tmp_environment):
        paths = ProjectPaths.for_project("test", tmp_environment)
        nf = paths.node_file("vm", "web-01")
        assert nf.name == "web-01.yaml"
        assert nf.parent.name == "vm"


# ── find_environment_root ─────────────────────────────────────────


class TestFindEnvironmentRoot:
    def test_finds_in_current_dir(self, tmp_path):
        (tmp_path / INFRACONTEXT_DIR).mkdir()
        assert find_environment_root(tmp_path) == tmp_path

    def test_walks_up(self, tmp_path):
        (tmp_path / INFRACONTEXT_DIR).mkdir()
        child = tmp_path / "sub" / "deep"
        child.mkdir(parents=True)
        assert find_environment_root(child) == tmp_path

    def test_stops_at_git_root(self, tmp_path):
        """Should not find .infracontext above git root."""
        # Simulate git root at tmp_path/repo
        repo = tmp_path / "repo"
        repo.mkdir()
        (repo / ".git").mkdir()

        # .infracontext is above repo
        (tmp_path / INFRACONTEXT_DIR).mkdir()

        with patch("infracontext.paths.find_git_root", return_value=repo):
            assert find_environment_root(repo) is None

    def test_returns_none_when_missing(self, tmp_path):
        with patch("infracontext.paths.find_git_root", return_value=tmp_path):
            assert find_environment_root(tmp_path) is None


# ── list_projects / project_exists ────────────────────────────────


class TestListProjects:
    def test_empty(self, tmp_environment):
        assert list_projects(tmp_environment) == []

    def test_single_project(self, tmp_project, tmp_environment):
        projects = list_projects(tmp_environment)
        assert "testproject" in projects

    def test_multiple_projects(self, tmp_environment):
        for name in ["alpha", "beta"]:
            p = ProjectPaths.for_project(name, tmp_environment)
            p.ensure_dirs()
        projects = list_projects(tmp_environment)
        assert set(projects) == {"alpha", "beta"}

    def test_relationships_only_project_survives_checkout(self, tmp_environment):
        # Git does not preserve the empty nodes/ folder of a new project.
        project = ProjectPaths.for_project("org/staging", tmp_environment)
        project.root.mkdir(parents=True)
        project.relationships_yaml.write_text("relationships: []\n")
        assert project_exists("org/staging", tmp_environment)
        assert list_projects(tmp_environment) == ["org/staging"]

    def test_ignores_invalid_slugs_and_nested_data(self, tmp_project, tmp_environment):
        (tmp_project.attachments_dir / "vm" / "web" / "nodes").mkdir(parents=True)
        (tmp_environment.projects_dir / "invalid name" / "nodes").mkdir(parents=True)
        assert list_projects(tmp_environment) == ["testproject"]


class TestProjectExists:
    def test_exists(self, tmp_project, tmp_environment):
        assert project_exists("testproject", tmp_environment) is True

    def test_not_exists(self, tmp_environment):
        assert project_exists("nonexistent", tmp_environment) is False

    def test_invalid_slug_returns_false(self, tmp_environment):
        assert project_exists("../bad", tmp_environment) is False


# ── legacy tenants/ detection ─────────────────────────────────────


class TestDetectLegacyTenantsDir:
    def test_empty_tenants_dir_is_ignored(self, tmp_path):
        """An empty leftover tenants/ has nothing to migrate — warning about
        it on every command would be pure noise.
        """
        from infracontext.paths import INFRACONTEXT_DIR, _detect_legacy_tenants_dir

        (tmp_path / INFRACONTEXT_DIR / "tenants").mkdir(parents=True)
        assert _detect_legacy_tenants_dir(tmp_path) is None

    def test_populated_tenants_dir_is_reported(self, tmp_path):
        from infracontext.paths import INFRACONTEXT_DIR, _detect_legacy_tenants_dir

        tenants = tmp_path / INFRACONTEXT_DIR / "tenants"
        (tenants / "acme").mkdir(parents=True)
        assert _detect_legacy_tenants_dir(tmp_path) == tenants

    def test_missing_tenants_dir_is_none(self, tmp_path):
        from infracontext.paths import INFRACONTEXT_DIR, _detect_legacy_tenants_dir

        (tmp_path / INFRACONTEXT_DIR).mkdir(parents=True)
        assert _detect_legacy_tenants_dir(tmp_path) is None


# ── project did-you-mean suggestions ──────────────────────────────


class TestSuggestProjects:
    def test_tail_component_match_wins(self, monkeypatch):
        """`-p stegra` against hierarchical slugs suggests qoncept/stegra."""
        from infracontext import cli

        monkeypatch.setattr(
            "infracontext.paths.list_projects",
            lambda env=None: ["demo", "qoncept/stegra", "qoncept/other"],
        )
        assert cli._suggest_projects("stegra") == ["qoncept/stegra"]

    def test_fuzzy_match_on_typo(self, monkeypatch):
        monkeypatch.setattr(
            "infracontext.paths.list_projects",
            lambda env=None: ["production", "staging", "dev"],
        )
        from infracontext import cli

        assert cli._suggest_projects("prodcution") == ["production"]

    def test_no_matches_returns_empty(self, monkeypatch):
        monkeypatch.setattr(
            "infracontext.paths.list_projects",
            lambda env=None: ["alpha"],
        )
        from infracontext import cli

        assert cli._suggest_projects("zzz") == []

    def test_listing_failure_is_silent(self, monkeypatch):
        """Suggestions are best-effort — a broken environment must not turn
        the original 'not found' error into a traceback.
        """
        def _boom(env=None):
            raise RuntimeError("no environment")

        monkeypatch.setattr("infracontext.paths.list_projects", _boom)
        from infracontext import cli

        assert cli._suggest_projects("x") == []
