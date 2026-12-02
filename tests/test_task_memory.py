"""Latest-report cache: one entry per indexer, newest wins, silent indexers are forgotten."""


def test_newest_report_per_indexer(load_tool):
    module = load_tool("task_memory")
    module.store_report({"pylon_id": "a", "tasks": {"t1": {}}}, now=100.0)
    module.store_report({"pylon_id": "b", "tasks": {}}, now=101.0)
    module.store_report({"pylon_id": "a", "tasks": {"t2": {}}}, now=104.0)
    reports = {r["pylon_id"]: r for r in module.latest_reports(now=105.0)}
    assert reports["a"]["tasks"] == {"t2": {}} and reports["a"]["age_seconds"] == 1.0
    assert reports["b"]["age_seconds"] == 4.0


def test_report_without_pylon_id_is_ignored(load_tool):
    module = load_tool("task_memory")
    module.store_report({"tasks": {}}, now=1.0)
    assert module.latest_reports(now=2.0) == []


def test_silent_indexer_is_forgotten(load_tool):
    # An indexer that restarted comes back under a new pylon id; the old one must not linger.
    module = load_tool("task_memory")
    module.store_report({"pylon_id": "old"}, now=0.0)
    module.store_report({"pylon_id": "new"}, now=200.0)
    assert [r["pylon_id"] for r in module.latest_reports(now=200.0 + 1)] == ["new"]
    assert "old" not in module._reports


def test_empty_cache(load_tool):
    assert load_tool("task_memory").latest_reports(now=0.0) == []


def test_restart_in_place_replaces_old_entry(load_tool):
    # Same container, new pylon id after restart: one chip, not a ghost plus a live one.
    module = load_tool("task_memory")
    module.store_report({"pylon_id": "old", "host": "indexer-1", "tasks": {"a": {}}}, now=0.0)
    module.store_report({"pylon_id": "new", "host": "indexer-1", "tasks": {}}, now=30.0)
    reports = module.latest_reports(now=31.0)
    assert [r["pylon_id"] for r in reports] == ["new"]


def test_goodbye_removes_indexer(load_tool):
    module = load_tool("task_memory")
    module.store_report({"pylon_id": "p1", "host": "indexer-1"}, now=0.0)
    module.store_report({"pylon_id": "p1", "host": "indexer-1", "stopping": True}, now=1.0)
    assert module.latest_reports(now=2.0) == []


def test_late_goodbye_from_old_instance_is_ignored(load_tool):
    # The new instance already reported; the old one's goodbye must not remove it.
    module = load_tool("task_memory")
    module.store_report({"pylon_id": "new", "host": "indexer-1"}, now=10.0)
    module.store_report({"pylon_id": "old", "host": "indexer-1", "stopping": True}, now=11.0)
    assert [r["pylon_id"] for r in module.latest_reports(now=12.0)] == ["new"]


def test_two_indexers_kept_apart(load_tool):
    module = load_tool("task_memory")
    module.store_report({"pylon_id": "a", "host": "indexer-1"}, now=0.0)
    module.store_report({"pylon_id": "b", "host": "indexer-2"}, now=0.0)
    assert sorted(r["pylon_id"] for r in module.latest_reports(now=1.0)) == ["a", "b"]
