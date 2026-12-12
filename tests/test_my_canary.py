from lab.canary import StickyRouter


def test_rollout_keeps_original_assignment_for_open_tickets(monkeypatch):
    router = StickyRouter()
    monkeypatch.setattr(router, "bucket", lambda session_id: 18)

    router.set_percent(5)
    assert router.assign("open-ticket") == "stable"

    router.set_percent(25)
    assert router.assign("open-ticket") == "stable"
    assert router.assign("new-ticket") == "canary"

    router.end_session("open-ticket")
    assert router.assign("open-ticket") == "canary"


def test_abort_returns_sorted_canaries_and_sends_new_tickets_to_stable():
    router = StickyRouter()
    router.set_percent(100)
    assert router.assign("ticket-z") == "canary"
    assert router.assign("ticket-a") == "canary"

    assert router.abort() == ["ticket-a", "ticket-z"]
    assert router.aborted and router.canary_percent == 0
    assert router.assign("ticket-z") == "canary"
    assert router.assign("new-ticket") == "stable"

    router.end_session("ticket-z")
    assert router.abort() == ["ticket-a"]
    assert router.assign("ticket-z") == "stable"
