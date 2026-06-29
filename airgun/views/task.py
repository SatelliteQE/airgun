from selenium.common.exceptions import NoSuchElementException
from wait_for import wait_for
from widgetastic.widget import Table, Text, View
from widgetastic_patternfly5 import (
    BreadCrumb,
    Button,
    Button as PF5Button,
    Pagination as PF5Pagination,
)

from airgun.views.common import BaseLoggedInView, SearchableViewMixinPF4
from airgun.widgets import (
    ActionsDropdown,
    PieChart,
    ProgressBar,
    ReadOnlyEntry,
    SatTable,
)

CARD_TITLE = ".//div[contains(@class, 'pf-v5-c-card__title')]"
TASKS_PAGINATION_LOCATOR = (
    ".//div[contains(@class, 'pf-v5-c-pagination') and contains(@class, 'pf-m-bottom')"
    " and contains(@class, 'tfm-pagination')]"
)


class TaskReadOnlyEntry(ReadOnlyEntry):
    BASE_LOCATOR = ".//small[normalize-space(.)='{}']/parent::div/following-sibling::div"

    def read(self):
        return super().read().lower()


class TaskReadOnlyEntryError(ReadOnlyEntry):
    BASE_LOCATOR = ".//span[contains(., '{}')]//parent::div/following-sibling::pre"


class TasksView(BaseLoggedInView, SearchableViewMixinPF4):
    title = Text(".//h1[normalize-space(.)='Tasks']")
    focus = ActionsDropdown(".//div[./button[@id='tasks-dashboard-time-period-dropdown']]")
    table = SatTable(
        ".//table[@data-ouia-component-id='table']",
        column_widgets={
            'Action': Text('./preceding-sibling::td[@data-label="Action"]/a'),
        },
    )

    pagination = PF5Pagination(TASKS_PAGINATION_LOCATOR)

    @property
    def is_displayed(self):
        return self.browser.wait_for_element(self.title, exception=False) is not None

    @View.nested
    class RunningChart(View):
        ROOT = ".//div[@id='running-tasks-card']"
        name = Text(CARD_TITLE)
        total = PieChart("./div[contains(@class, 'card-pf-body')]")

    @View.nested
    class PausedChart(View):
        ROOT = ".//div[@id='paused-tasks-card']"
        name = Text(CARD_TITLE)
        total = PieChart("./div[contains(@class, 'card-pf-body')]")

    @View.nested
    class StoppedChart(View):
        ROOT = ".//div[@id='stopped-tasks-card']"
        name = Text(CARD_TITLE)
        table = Table(
            locator='.//table[contains(@class, "stopped-table")]',
            column_widgets={
                'Total': Button('.//button'),
            },
        )

    @View.nested
    class ScheduledChart(View):
        ROOT = ".//div[@id='scheduled-tasks-card']"
        name = Text(CARD_TITLE)
        total = Text(".//div[@class='scheduled-data']")


class TaskDetailsView(BaseLoggedInView):
    breadcrumb = BreadCrumb()
    BREADCRUMB_LENGTH = 2

    @property
    def is_displayed(self):
        breadcrumb_loaded = self.browser.wait_for_element(self.breadcrumb, exception=False)
        return (
            breadcrumb_loaded
            and self.breadcrumb.locations[0] == 'Tasks'
            and len(self.breadcrumb.locations) == self.BREADCRUMB_LENGTH
        )

    @View.nested
    class task(View):
        ROOT = '//section[contains(@class, "task-details-overview-section")]'
        result = TaskReadOnlyEntry(name='Result')
        triggered_by = TaskReadOnlyEntry(name='Triggered by')
        execution_type = TaskReadOnlyEntry(name='Execution type')
        start_at = TaskReadOnlyEntry(name='Start at')
        started_at = TaskReadOnlyEntry(name='Started at')
        ended_at = TaskReadOnlyEntry(name='Ended at')
        start_before = TaskReadOnlyEntry(name='Start before')
        state = Text(".//p[@data-ouia-component-id='task-info-running-state-summary']")
        progressbar = ProgressBar(locator='.//div[contains(@class,"pf-v5-c-progress__bar")]')
        output = ReadOnlyEntry(
            locator=".//strong[normalize-space(.)='Output']/parent::div/following-sibling::div"
        )
        errors = TaskReadOnlyEntryError(name='Errors')
        dynflow_console = PF5Button('Dynflow console')

    def wait_for_result(self, timeout=60, delay=1):
        """Wait for task details to load and the task result to become successful."""
        wait_for(
            lambda: self.is_displayed and self.task.result.read() == 'success',
            timeout=timeout,
            delay=delay,
            # The breadcrumb can appear before the task result while details are loading.
            handle_exception=NoSuchElementException,
            logger=self.logger,
        )
