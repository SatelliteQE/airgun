from unittest.mock import Mock

from playwright.sync_api import Error, sync_playwright
import pytest

from airgun.browser import AirgunBrowser
from airgun.widgets import PF5ConfirmationDialog


@pytest.fixture
def browser_page():
    with sync_playwright() as playwright:
        try:
            chromium = playwright.chromium.launch(headless=True)
        except Error as exc:
            if "Executable doesn't exist" in str(exc):
                pytest.skip('Playwright Chromium is not installed')
            raise
        context = chromium.new_context()
        page = context.new_page()
        browser = AirgunBrowser(page, session=None)
        yield browser, page
        context.close()
        chromium.close()


@pytest.mark.parametrize(('cancel', 'expected'), [(False, True), (True, False)])
def test_native_confirm_decision_precedes_trigger(browser_page, cancel, expected):
    browser, page = browser_page
    page.set_content(
        """<button id="delete" onclick="window.deleted=confirm('Delete?')">Delete</button>"""
    )
    with browser.handle_alert_on(cancel=cancel, check_present=True, expected_message='Delete?'):
        page.locator('#delete').click(timeout=3000)
    assert page.evaluate('window.deleted') is expected


@pytest.mark.parametrize(
    ('cancel', 'prompt', 'expected'),
    [(False, 'replacement', 'replacement'), (False, None, 'default'), (True, None, None)],
)
def test_native_prompt_decision_and_text(browser_page, cancel, prompt, expected):
    browser, page = browser_page
    page.set_content(
        """<button id="prompt" onclick="window.result=prompt('Value?', 'default')">Prompt</button>"""
    )
    with browser.handle_alert_on(
        cancel=cancel, prompt=prompt, check_present=True, expected_message='Value?'
    ):
        page.locator('#prompt').click(timeout=3000)
    assert page.evaluate('window.result') == expected


def test_unarmed_native_confirmation_is_dismissed_and_not_reported_as_accepted(browser_page):
    browser, page = browser_page
    page.set_content(
        """<button id="delete" onclick="window.deleted=confirm('Delete?')">Delete</button>"""
    )
    page.locator('#delete').click(timeout=3000)
    assert page.evaluate('window.deleted') is False
    with pytest.raises(RuntimeError, match=r'before.*trigger'):
        browser.handle_alert()


def test_dialog_policy_is_cleared_after_trigger_failure(browser_page):
    browser, page = browser_page
    with pytest.raises(RuntimeError, match='trigger failed'), browser.handle_alert_on(cancel=False):
        raise RuntimeError('trigger failed')
    page.set_content("""<button id="x" onclick="window.answer=confirm('Proceed?')">Go</button>""")
    page.locator('#x').click(timeout=3000)
    assert page.evaluate('window.answer') is False


@pytest.mark.parametrize('cancel', [False, True])
def test_dom_confirmation_uses_same_decision(browser_page, monkeypatch, cancel):
    browser, _page = browser_page
    modal = Mock(spec=PF5ConfirmationDialog)
    monkeypatch.setattr(browser, 'get_alert', lambda squash=False: modal)
    with browser.handle_alert_on(cancel=cancel, check_present=True):
        pass
    if cancel:
        modal.cancel.assert_called_once_with()
        modal.confirm.assert_not_called()
    else:
        modal.confirm.assert_called_once_with()
        modal.cancel.assert_not_called()


def test_policy_is_bound_to_switched_page(browser_page):
    browser, original = browser_page
    second = original.context.new_page()
    second.set_content("""<button id="x" onclick="window.result=confirm('Proceed?')">Go</button>""")
    browser.switch_to_window(1)
    with browser.handle_alert_on(cancel=False, check_present=True, expected_message='Proceed?'):
        second.locator('#x').click(timeout=3000)
    assert second.evaluate('window.result') is True
    browser.switch_to_window(0)
    original.set_content("""<button id="x" onclick="window.result=confirm('Proceed?')">Go</button>""")
    original.locator('#x').click(timeout=3000)
    assert original.evaluate('window.result') is False
    with pytest.raises(RuntimeError, match='Unexpected native dialog'):
        browser.handle_alert()


def test_second_native_dialog_is_dismissed_and_reported(browser_page):
    browser, page = browser_page
    page.set_content(
        """<button id="x" onclick="window.first=confirm('First?'); window.second=confirm('Second?')">Go</button>"""
    )
    with (
        pytest.raises(RuntimeError, match='Unexpected native dialog'),
        browser.handle_alert_on(cancel=False, check_present=True, expected_message='First?'),
    ):
        page.locator('#x').click(timeout=3000)
    assert page.evaluate('window.first') is True
    assert page.evaluate('window.second') is False


def test_dialog_error_raised_when_it_arrives_during_modal_check(browser_page, monkeypatch):
    browser, _page = browser_page

    def check_modal(_locator):
        browser._dialog_error = 'Unexpected native dialog during modal check'
        return False

    monkeypatch.setattr(browser, 'check_alert', check_modal)
    with pytest.raises(RuntimeError, match='Unexpected native dialog'):
        browser.get_alert(squash=True)


def test_nested_policies_are_rejected(browser_page):
    browser, _page = browser_page
    with (
        pytest.raises(RuntimeError, match='Nested alert'),
        browser.handle_alert_on(),
        browser.handle_alert_on(),
    ):
        pass


def test_unidentified_confirm_is_never_accepted(browser_page):
    browser, page = browser_page
    page.set_content("""<button id="x" onclick="window.result=confirm('Delete?')">Go</button>""")
    with pytest.raises(RuntimeError, match='expected message'), browser.handle_alert_on():
        page.locator('#x').click(timeout=3000)
    assert page.evaluate('window.result') is False


def test_unrelated_confirm_cannot_use_armed_acceptance(browser_page):
    browser, page = browser_page
    page.set_content(
        """<button id="x" onclick="window.other=confirm('Other?'); window.target=confirm('Delete?')">Go</button>"""
    )
    with (
        pytest.raises(RuntimeError, match='Unexpected native dialog'),
        browser.handle_alert_on(expected_message='Delete?'),
    ):
        page.locator('#x').click(timeout=3000)
    assert page.evaluate('window.other') is False
    assert page.evaluate('window.target') is False


def test_unarmed_dialog_causes_widgetastic_click_to_fail(browser_page):
    browser, page = browser_page
    page.set_content("""<button id="x" onclick="window.result=confirm('Delete?')">Go</button>""")
    with pytest.raises(RuntimeError, match='Unexpected native dialog'):
        browser.click('#x')
    assert page.evaluate('window.result') is False


def test_delayed_unexpected_dialog_blocks_next_click(browser_page):
    browser, page = browser_page
    page.set_content(
        """<button id="schedule" onclick="setTimeout(() => confirm('Delayed?'), 100)">Schedule</button>
        <button id="action" onclick="window.actionTaken=true">Action</button>"""
    )
    browser.click('#schedule')
    page.wait_for_timeout(500)
    with pytest.raises(RuntimeError, match='Unexpected native dialog'):
        browser.click('#action')
    assert page.evaluate('window.actionTaken') is None
