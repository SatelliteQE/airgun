from types import SimpleNamespace

import pytest

from airgun.widgets import SatFlashMessages

TOAST_POLL_THRESHOLD = 2


def test_assert_no_error_waits_for_delayed_error_toast():
    class DelayedToastMessages(SatFlashMessages):
        @property
        def msg_count(self):
            self.polls += 1
            return int(self.polls >= TOAST_POLL_THRESHOLD)

        def messages(self, **_msg_filter):
            if self.msg_count:
                yield SimpleNamespace(type='error', text='blocked')

    widget = object.__new__(DelayedToastMessages)
    widget.__dict__['polls'] = 0

    with pytest.raises(AssertionError, match='Flash error: blocked'):
        widget.assert_no_error()

    assert widget.polls >= TOAST_POLL_THRESHOLD


def test_assert_no_error_allows_no_toast(monkeypatch):
    def wait_for_once(func, **kwargs):
        assert kwargs['timeout'] > 0
        assert func() is False

    monkeypatch.setattr('airgun.widgets.wait_for', wait_for_once)

    class NoToastMessages(SatFlashMessages):
        @property
        def msg_count(self):
            return 0

        def messages(self, **_msg_filter):
            return iter(())

    widget = object.__new__(NoToastMessages)
    widget.assert_no_error()
