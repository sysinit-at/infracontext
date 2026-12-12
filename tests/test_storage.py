"""Tests for infracontext.storage — YAML I/O, Pydantic round-trip, atomic writes."""

import pytest
from pydantic import BaseModel

from infracontext.storage import (
    StorageError,
    append_to_list,
    read_model,
    read_yaml,
    remove_from_list,
    update_yaml,
    write_model,
    write_yaml,
)


class SampleModel(BaseModel):
    name: str
    value: int = 0

    model_config = {"extra": "forbid"}


# ── read_yaml ─────────────────────────────────────────────────────


class TestReadYaml:
    def test_nonexistent_returns_empty(self, tmp_path):
        assert read_yaml(tmp_path / "nope.yaml") == {}

    def test_empty_file_returns_empty(self, tmp_path):
        f = tmp_path / "empty.yaml"
        f.write_text("")
        assert read_yaml(f) == {}

    def test_round_trip(self, tmp_path):
        f = tmp_path / "data.yaml"
        write_yaml(f, {"key": "value", "num": 42})
        assert read_yaml(f) == {"key": "value", "num": 42}

    def test_yaml11_bool_words_round_trip_as_strings(self, tmp_path):
        """The writer speaks YAML 1.2 (yes/no/on/off are strings, emitted
        unquoted); the fast reader must not reinterpret them as YAML 1.1
        booleans — that silently corrupted attribute values and made every
        re-sync see phantom changes."""
        f = tmp_path / "data.yaml"
        data = {"a": "yes", "b": "no", "c": "on", "d": "off", "e": "Yes", "f": "y"}
        write_yaml(f, data)
        assert read_yaml(f) == data

    def test_real_booleans_still_round_trip(self, tmp_path):
        f = tmp_path / "data.yaml"
        write_yaml(f, {"t": True, "f": False})
        assert read_yaml(f) == {"t": True, "f": False}

    def test_hand_written_true_false_still_resolve_as_bools(self, tmp_path):
        f = tmp_path / "data.yaml"
        f.write_text("t: true\nf: False\n")
        assert read_yaml(f) == {"t": True, "f": False}


class TestUpdateYamlVeto:
    def test_updater_returning_false_leaves_file_untouched(self, tmp_path):
        from infracontext.storage import update_yaml

        f = tmp_path / "data.yaml"
        f.write_text("# comment\nkey:   value\n")  # deliberately odd spacing
        before = f.read_text()

        assert update_yaml(f, lambda cm: False) is False
        assert f.read_text() == before  # not even reformatted

    def test_updater_returning_none_still_writes(self, tmp_path):
        from infracontext.storage import update_yaml

        f = tmp_path / "data.yaml"
        f.write_text("key: value\n")

        def _mutate(cm):
            cm["extra"] = 1

        assert update_yaml(f, _mutate) is True
        assert "extra: 1" in f.read_text()


# ── write_yaml ────────────────────────────────────────────────────


class TestWriteYaml:
    def test_header_comment_preserved(self, tmp_path):
        f = tmp_path / "commented.yaml"
        write_yaml(f, {"hello": "world"}, header_comment="This is a header")
        content = f.read_text()
        assert "This is a header" in content
        # Data is still readable
        assert read_yaml(f) == {"hello": "world"}

    def test_creates_parent_dirs(self, tmp_path):
        f = tmp_path / "deep" / "nested" / "file.yaml"
        write_yaml(f, {"ok": True})
        assert read_yaml(f) == {"ok": True}

    def test_no_leftover_tmp_files(self, tmp_path):
        f = tmp_path / "clean.yaml"
        write_yaml(f, {"data": 1})
        tmp_files = list(tmp_path.glob(".clean.yaml.*.tmp"))
        assert tmp_files == []


# ── read_model / write_model ──────────────────────────────────────


class TestModelRoundTrip:
    def test_round_trip(self, tmp_path):
        f = tmp_path / "model.yaml"
        m = SampleModel(name="test", value=99)
        write_model(f, m)
        loaded = read_model(f, SampleModel)
        assert loaded is not None
        assert loaded.name == "test"
        assert loaded.value == 99

    def test_none_on_missing(self, tmp_path):
        assert read_model(tmp_path / "missing.yaml", SampleModel) is None

    def test_none_on_empty(self, tmp_path):
        f = tmp_path / "empty.yaml"
        f.write_text("")
        assert read_model(f, SampleModel) is None


# ── update_yaml ───────────────────────────────────────────────────


class TestUpdateYaml:
    def test_invalid_yaml_not_overwritten(self, tmp_path):
        f = tmp_path / "bad.yaml"
        f.write_text("invalid: [unterminated\n")
        with pytest.raises(StorageError, match="bad.yaml"):
            update_yaml(f, lambda cm: cm.update({"new": 1}))
        assert f.read_text() == "invalid: [unterminated\n"

    def test_updates_existing(self, tmp_path):
        f = tmp_path / "upd.yaml"
        write_yaml(f, {"count": 1})

        def inc(cm):
            cm["count"] = cm["count"] + 1

        assert update_yaml(f, inc) is True
        assert read_yaml(f)["count"] == 2

    def test_comment_preservation(self, tmp_path):
        f = tmp_path / "commented.yaml"
        # Write a file with a header comment
        write_yaml(f, {"key": "original"}, header_comment="Keep this comment")

        def change(cm):
            cm["key"] = "modified"

        update_yaml(f, change)
        content = f.read_text()
        assert "Keep this comment" in content
        assert read_yaml(f)["key"] == "modified"

    def test_create_if_missing_true(self, tmp_path):
        f = tmp_path / "new.yaml"

        def init(cm):
            cm["created"] = True

        assert update_yaml(f, init, create_if_missing=True) is True
        assert read_yaml(f)["created"] is True

    def test_create_if_missing_false(self, tmp_path):
        f = tmp_path / "nope.yaml"
        assert update_yaml(f, lambda cm: None, create_if_missing=False) is False
        assert not f.exists()


# ── append_to_list / remove_from_list ─────────────────────────────


class TestListOperations:
    def test_append(self, tmp_path):
        f = tmp_path / "list.yaml"
        append_to_list(f, "items", {"name": "first"})
        append_to_list(f, "items", {"name": "second"})
        data = read_yaml(f)
        assert len(data["items"]) == 2
        assert data["items"][0]["name"] == "first"
        assert data["items"][1]["name"] == "second"

    def test_remove_by_predicate(self, tmp_path):
        f = tmp_path / "list.yaml"
        append_to_list(f, "items", {"id": 1, "name": "keep"})
        append_to_list(f, "items", {"id": 2, "name": "remove"})
        append_to_list(f, "items", {"id": 3, "name": "keep-too"})

        removed = remove_from_list(f, "items", lambda d: d.get("id") == 2)
        assert removed is True
        data = read_yaml(f)
        assert len(data["items"]) == 2
        assert all(item["name"] != "remove" for item in data["items"])

    def test_remove_returns_false_when_nothing_removed(self, tmp_path):
        f = tmp_path / "list.yaml"
        append_to_list(f, "items", {"id": 1})
        removed = remove_from_list(f, "items", lambda d: d.get("id") == 999)
        assert removed is False


# ── resilient reading (non-mapping / malformed YAML) ─────────────


class TestResilientReadYaml:
    def test_top_level_list_treated_as_empty(self, tmp_path, caplog):
        """A hand-edited file that's a list shouldn't crash dict(...)."""
        f = tmp_path / "list.yaml"
        f.write_text("- a\n- b\n")

        import logging

        with caplog.at_level(logging.WARNING):
            assert read_yaml(f) == {}
        assert "list" in caplog.text.lower() or "mapping" in caplog.text.lower()

    def test_top_level_scalar_treated_as_empty(self, tmp_path):
        f = tmp_path / "scalar.yaml"
        f.write_text("just-a-string\n")
        assert read_yaml(f) == {}

    def test_malformed_yaml_raises_storage_error(self, tmp_path):
        """Malformed YAML raises a typed StorageError, not a raw YAMLError."""
        f = tmp_path / "bad.yaml"
        f.write_text("foo: [unclosed\n")

        with pytest.raises(StorageError, match="Failed to parse YAML"):
            read_yaml(f)

    @pytest.mark.parametrize(
        "payload",
        [b"name: \xff", b"date: 2026-02-31", b"value: !!timestamp invalid", b"value: !!bool invalid"],
    )
    def test_invalid_scalar_raises_storage_error(self, tmp_path, payload):
        f = tmp_path / "bad.yaml"
        f.write_bytes(payload)
        with pytest.raises(StorageError, match="bad.yaml"):
            read_yaml(f)

    def test_unreadable_file_raises_storage_error(self, tmp_path):
        f = tmp_path / "directory.yaml"
        f.mkdir()
        with pytest.raises(StorageError, match="directory.yaml"):
            read_yaml(f)

    def test_storage_error_is_subclass_of_exception(self):
        assert issubclass(StorageError, Exception)

    def test_round_trip_uses_safe_loader(self, tmp_path):
        """The fast path must still parse comments correctly as data."""
        f = tmp_path / "data.yaml"
        # A comment line that the safe loader ignores
        f.write_text("# a comment\nkey: value\n")
        assert read_yaml(f) == {"key": "value"}

    def test_scalar_type_semantics_preserved(self, tmp_path):
        """The CSafeLoader read path resolves scalars to the same Python types
        the model layer expects: ISO dates -> datetime.date, ints/floats/bools
        stay native. (Learnings carry date fields, so this must not regress.)"""
        import datetime

        f = tmp_path / "typed.yaml"
        f.write_text(
            "date: 2024-01-15\n"
            "ts: 2024-01-15T10:30:00Z\n"
            "count: 42\n"
            "ratio: 3.14\n"
            "flag: true\n"
            "empty: null\n"
        )
        data = read_yaml(f)
        assert data["date"] == datetime.date(2024, 1, 15)
        assert isinstance(data["date"], datetime.date)
        assert isinstance(data["ts"], datetime.datetime)
        assert data["count"] == 42 and isinstance(data["count"], int)
        assert data["ratio"] == 3.14 and isinstance(data["ratio"], float)
        assert data["flag"] is True
        assert data["empty"] is None
