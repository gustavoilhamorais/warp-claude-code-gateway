"""Tests for analytics (ISL-125)."""


def test_record_and_get_events():
    from gateway.ops.analytics import AnalyticsCollector

    collector = AnalyticsCollector()
    collector.record(
        event_type="pre_compact", session_id="s1",
        data={"prefix_count": 3},
    )
    collector.record(
        event_type="session_end", session_id="s1",
        data={"turns": 5},
    )
    events = collector.get_events(session_id="s1")
    assert len(events) == 2
    assert events[0].event_type == "pre_compact"


def test_filter_by_session():
    from gateway.ops.analytics import AnalyticsCollector

    collector = AnalyticsCollector()
    collector.record(event_type="e1", session_id="s1")
    collector.record(event_type="e2", session_id="s2")
    assert len(collector.get_events(session_id="s1")) == 1
    assert len(collector.get_events()) == 2


def test_clear():
    from gateway.ops.analytics import AnalyticsCollector

    collector = AnalyticsCollector()
    collector.record(event_type="e1", session_id="s1")
    collector.clear()
    assert collector.get_events() == []
