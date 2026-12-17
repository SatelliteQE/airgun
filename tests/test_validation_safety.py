from types import SimpleNamespace
from unittest.mock import Mock

from playwright.sync_api import Error
import pytest
from widgetastic.exceptions import NoSuchElementException

from airgun.widgets import FieldWithEditButton


class FakeField(FieldWithEditButton):
    @property
    def browser(self):
        return self._fake_browser

    @property
    def confirm_button(self):
        return self._fake_confirm

    @property
    def edit_button(self):
        return self._fake_edit


def make_field(browser, edit_button):
    field = object.__new__(FakeField)
    field._fake_browser = browser
    field._fake_confirm = SimpleNamespace(__locator__=lambda: 'confirm')
    field._fake_edit = edit_button
    return field


def test_validation_retries_if_button_disappears_during_inspection(monkeypatch):
    browser = Mock()
    browser.elements.side_effect = [[object()], []]
    browser.classes.side_effect = NoSuchElementException('button disappeared')
    field = make_field(browser, SimpleNamespace(is_displayed=True))
    results = []

    def poll_twice(func, **_kwargs):
        results.append(func())
        results.append(func())

    monkeypatch.setattr('airgun.widgets.wait_for', poll_twice)
    field._wait_for_validation()
    assert results == [False, True]


def test_validation_does_not_accept_missing_button_before_edit_returns(monkeypatch):
    browser = Mock()
    browser.elements.return_value = []
    field = make_field(browser, SimpleNamespace(is_displayed=False))
    results = []
    monkeypatch.setattr('airgun.widgets.wait_for', lambda func, **_kwargs: results.append(func()))
    field._wait_for_validation()
    assert results == [False]


def test_validation_does_not_suppress_unexpected_browser_errors(monkeypatch):
    browser = Mock()
    browser.elements.return_value = [object()]
    browser.classes.side_effect = Error('page closed')
    field = make_field(browser, SimpleNamespace(is_displayed=False))
    monkeypatch.setattr('airgun.widgets.wait_for', lambda func, **_kwargs: func())
    with pytest.raises(Error, match='page closed'):
        field._wait_for_validation()
