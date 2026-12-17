from types import SimpleNamespace
from unittest.mock import Mock

from airgun.entities.subscription import SubscriptionEntity
from airgun.views.subscription import SubscriptionListView


def test_filter_columns_refreshes_playwright_browser(monkeypatch):
    browser = SimpleNamespace(
        refresh=Mock(), plugin=SimpleNamespace(ensure_page_safe=Mock()), logger=Mock()
    )
    entity = object.__new__(SubscriptionEntity)
    entity.browser = browser
    entity.navigate_to = Mock(return_value=SimpleNamespace(manage_columns_button=Mock()))
    manage_view = Mock(is_displayed=True)
    list_view = SimpleNamespace(is_displayed=True, displayed_table_header_names=['Name'])
    monkeypatch.setattr(
        'airgun.entities.subscription.SubscriptionManageColumnsView', lambda _browser: manage_view
    )
    monkeypatch.setattr(
        'airgun.entities.subscription.SubscriptionListView', lambda *_args, **_kwargs: list_view
    )
    monkeypatch.setattr('airgun.entities.subscription.wait_for', lambda func, **_kwargs: func())
    monkeypatch.setattr('airgun.entities.subscription.sleep', lambda _seconds: None)

    assert entity.filter_columns({'Name': True}) == ['Name']
    manage_view.fill.assert_called_once_with({'Name': True})
    manage_view.submit.assert_called_once_with()
    browser.refresh.assert_called_once_with()
    browser.plugin.ensure_page_safe.assert_called_once_with()


def test_subscription_headers_use_playwright_locators():
    visible = SimpleNamespace(is_visible=lambda: True, inner_text=lambda: ' Name ')
    empty = SimpleNamespace(is_visible=lambda: True, inner_text=lambda: '  ')
    hidden = SimpleNamespace(is_visible=lambda: False, inner_text=lambda: 'Hidden')
    browser = SimpleNamespace(elements=lambda _locator: [visible, empty, hidden])
    view = SimpleNamespace(browser=browser, displayed_table_headers='headers')

    assert SubscriptionListView.displayed_table_header_names.fget(view) == ['Name']
