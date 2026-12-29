from app.analytics import build_all_reports, build_report, plural
from app.data import ADVICE, EXAMPLES, MESSAGES, PRODUCTS
from app.models import Message, SessionState

JACKET = "KRT-NORD-01"  # rozmiar 3, jakość 2, status 1


def state_with(*causes):
    return SessionState(
        messages=[Message(product_id=JACKET, cause=c, text="test", added=True) for c in causes]
    )


def test_demo_data_is_complete():
    assert len(PRODUCTS) == 12
    assert len(MESSAGES) == 72
    assert set(ADVICE) == set(EXAMPLES) == set(PRODUCTS)


def test_demo_advice_matches_most_common_cause():
    for report in build_all_reports(SessionState()):
        assert report.main_cause == report.counts.most_common(1)[0][0]
        assert not report.changed


def test_two_messages_change_main_cause_in_every_product():
    for report in build_all_reports(SessionState()):
        second = report.counts.most_common(2)[1][0]
        assert report.needed_to_change(second) == 2


def test_tie_does_not_change_main_cause():
    report = build_report(JACKET, state_with("jakosc_reklamacja"))
    assert report.main_cause == "rozmiar"
    assert report.needed_to_change("jakosc_reklamacja") == 1


def test_overtaking_changes_main_cause_and_advice():
    report = build_report(JACKET, state_with("jakosc_reklamacja", "jakosc_reklamacja"))
    assert report.main_cause == "jakosc_reklamacja"
    assert report.changed
    assert report.advice.headline != ADVICE[JACKET].headline


def test_main_cause_can_return_to_original():
    state = state_with("jakosc_reklamacja", "jakosc_reklamacja", "rozmiar", "rozmiar")
    report = build_report(JACKET, state)
    assert report.main_cause == "rozmiar"
    assert report.advice == ADVICE[JACKET]


def test_other_never_becomes_main_cause():
    report = build_report(JACKET, state_with(*["inne"] * 10))
    assert report.main_cause == "rozmiar"
    assert report.needed_to_change("inne") is None


def test_polish_plural():
    words = ("wiadomość", "wiadomości", "wiadomości!")
    assert [plural(n, *words) for n in (1, 2, 5, 12, 22)] == [words[0], words[1], words[2], words[2], words[1]]
