import logging
from types import SimpleNamespace
from unittest.mock import Mock

from playwright.sync_api import Error
import pytest

from airgun.browser import PlaywrightBrowserFactory
from airgun.session import Session


def test_cookie_backed_session_does_not_log_session_cookie(monkeypatch, caplog):
    cookie_value = 'synthetic-session-cookie'
    session = object.__new__(Session)
    session._session_cookie = SimpleNamespace(
        cookies=SimpleNamespace(get_dict=lambda: {'_session_id': cookie_value})
    )
    session._hostname = 'example.invalid'
    session._user = 'test-user'
    session.name = 'test-session'
    session.browser = None

    class FailingFactory:
        def __init__(self, **_kwargs):
            pass

        def get_browser(self):
            raise RuntimeError('synthetic startup failure')

    monkeypatch.setattr('airgun.session.PlaywrightBrowserFactory', FailingFactory)
    caplog.set_level(logging.INFO, logger='airgun.session')

    with pytest.raises(RuntimeError, match='synthetic startup failure'):
        session._prepare_browser('https://example.invalid/')

    assert cookie_value not in caplog.text


@pytest.mark.parametrize('cleanup_fails', [False, True])
def test_partial_browser_startup_is_cleaned_up_without_masking_original_error(
    monkeypatch, cleanup_fails
):
    session = object.__new__(Session)
    session._session_cookie = None
    session._hostname = 'example.invalid'
    session._user = 'test-user'
    session.name = 'test-session'
    session.browser = None
    factory = Mock()
    factory.get_browser.side_effect = RuntimeError('synthetic startup failure')
    if cleanup_fails:
        factory.finalize.side_effect = RuntimeError('synthetic cleanup failure')
    monkeypatch.setattr('airgun.session.PlaywrightBrowserFactory', lambda **_kwargs: factory)

    with pytest.raises(RuntimeError, match='synthetic startup failure'):
        session._prepare_browser('https://example.invalid/')

    factory.finalize.assert_called_once_with(False)


@pytest.mark.parametrize('error_source', ['video', 'page_close'])
def test_factory_closes_all_resources_after_playwright_error(error_source):
    factory = PlaywrightBrowserFactory(hostname='example.invalid')
    factory._page = Mock()
    factory._page.is_closed.return_value = False
    factory._context = Mock()
    factory._browser_instance = Mock()
    factory._playwright = Mock()
    if error_source == 'video':
        factory._page.video.path.side_effect = Error('remote video path unavailable')
    else:
        factory._page.video = None
        factory._page.close.side_effect = Error('page already closed')

    factory.finalize(False)

    factory._context.close.assert_called_once_with()
    factory._browser_instance.close.assert_called_once_with()
    factory._playwright.stop.assert_called_once_with()
