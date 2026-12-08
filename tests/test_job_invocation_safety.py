from types import SimpleNamespace

from playwright.sync_api import Error
import pytest
from widgetastic.exceptions import NoSuchElementException

from airgun.views.job_invocation import JobInvocationStatusView


@pytest.mark.parametrize(
    ('exception', 'expected'),
    [(NoSuchElementException('missing breadcrumb'), False), (Error('page closed'), None)],
)
def test_job_status_only_suppresses_missing_widget_errors(exception, expected):
    class Breadcrumb:
        def wait_displayed(self):
            return True

        @property
        def locations(self):
            raise exception

    view = SimpleNamespace(
        breadcrumb=Breadcrumb(),
        title=SimpleNamespace(wait_displayed=lambda: True, read=lambda: 'Status'),
        BREADCRUMB_LENGTH=2,
    )
    if expected is None:
        with pytest.raises(Error, match='page closed'):
            JobInvocationStatusView.is_displayed.fget(view)
    else:
        assert JobInvocationStatusView.is_displayed.fget(view) is expected
