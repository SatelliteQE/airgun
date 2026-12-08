import subprocess
import sys
import textwrap
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

from widgetastic.exceptions import NoSuchElementException, RowNotFound

from airgun.entities import host_new
from airgun.views.task import TaskDetailsView


def test_airgun_session_imports_without_selenium():
    script = textwrap.dedent(
        """
        import importlib.abc
        import sys

        class BlockSelenium(importlib.abc.MetaPathFinder):
            def find_spec(self, fullname, path=None, target=None):
                if fullname == 'selenium' or fullname.startswith('selenium.'):
                    raise ModuleNotFoundError('Selenium is not installed', name=fullname)

        sys.meta_path.insert(0, BlockSelenium())
        import airgun.session
        """
    )
    result = subprocess.run(
        [sys.executable, '-c', script], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_task_result_wait_retries_widgetastic_missing_element():
    result = Mock()
    result.read.side_effect = [NoSuchElementException('loading'), 'success']
    view = SimpleNamespace(is_displayed=True, task=SimpleNamespace(result=result), logger=Mock())
    TaskDetailsView.wait_for_result(view, timeout=1, delay=0.001)
    expected_attempts = 2
    assert result.read.call_count == expected_attempts


def test_new_host_navigation_retries_missing_widgetastic_rows(monkeypatch):
    table = Mock()
    table.headers = ['Name']
    row = MagicMock()
    table.row.side_effect = [NoSuchElementException('loading'), RowNotFound('loading'), row]
    parent = SimpleNamespace(searchbox=Mock(), browser=Mock(), title=Mock(), table=table)
    step = object.__new__(host_new.ShowNewHostDetails)
    step.parent = parent
    original_wait_for = host_new.wait_for

    def quick_wait(func, **kwargs):
        kwargs.update(timeout=1, delay=0.001)
        return original_wait_for(func, **kwargs)

    monkeypatch.setattr(host_new, 'wait_for', quick_wait)
    step.step(entity_name='expected-host')
    expected_attempts = 3
    assert table.row.call_count == expected_attempts
    row.__getitem__.return_value.widget.click.assert_called_once_with()
