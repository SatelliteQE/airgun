from navmazing import NavigateToSibling
from wait_for import wait_for

from airgun.entities.base import BaseEntity
from airgun.navigation import NavigateStepWithWait as NavigateStep, navigator
from airgun.views.dynflowconsole import DynflowConsoleView
from airgun.views.job_invocation import (
    JobInvocationCreateView,
    JobInvocationStatusView,
    JobInvocationsView,
)
from airgun.views.task import TaskDetailsView


class JobInvocationEntity(BaseEntity):
    endpoint_path = '/job_invocations'

    def run(self, values):
        """Run specific job"""
        view = self.navigate_to(self, 'Run')
        view.fill(values)
        view.submit.click()  # PF5 wizard: submit.click() handles everything

    def search(self, value):
        """Search for specific job invocation"""
        view = self.navigate_to(self, 'All')
        return view.search(value)

    def read(self, entity_name, host_name, widget_names=None):
        """Read values for scheduled or already executed job"""
        view = self.navigate_to(self, 'Job Status', entity_name=entity_name, host_name=host_name)
        return view.read(widget_names=widget_names)

    def wait_job_invocation_state(self, entity_name, host_name, expected_state='succeeded'):
        """Check job invocation state from table view"""
        view = self.navigate_to(self, 'All')
        view.search(f'host = {host_name}')

        wait_for(
            lambda: view.table.row(description=entity_name)['Status'].read() == expected_state,
            timeout=300,
            delay=10,
            fail_func=view.browser.refresh,
            logger=view.logger,
        )

    def submit_prefilled_view(self):
        """This entity loads pre filled job invocation view and submits it."""
        view = JobInvocationCreateView(self.browser)
        view.wait_displayed(timeout=10)
        self.browser.plugin.ensure_page_safe()
        view.submit.click()

    def get_job_category_and_template(self):
        """Reads selected job category and template for job invocation."""
        view = JobInvocationCreateView(self.browser)
        view.wait_displayed(timeout=10)
        self.browser.plugin.ensure_page_safe()
        read_values = {
            'job_category': view.category_and_template.job_category.read(),
            'job_template': view.category_and_template.job_template_text_input.read(),
        }
        return read_values

    def get_targeted_hosts(self):
        """Read targeted hosts for job invocation."""
        view = JobInvocationCreateView(self.browser)
        view.wait_displayed(timeout=10)
        self.browser.plugin.ensure_page_safe()
        if view.next_button.is_displayed and view.next_button.is_enabled:
            view.next_button.click()
            self.browser.plugin.ensure_page_safe()
            wait_for(
                lambda: view.target_hosts_and_inputs.is_displayed,
                timeout=30,
                handle_exception=True,
                logger=view.logger,
            )
        return view.target_hosts_and_inputs.read()

    def read_hostgroups(self):
        """Read host groups in selection"""
        view = self.navigate_to(self, 'Run')
        view.fill(
            {
                'category_and_template.job_category': 'Commands',
                'category_and_template.job_template_text_input': 'Run Command - Script Default',
                'target_hosts_and_inputs.targetting_type': 'Host groups',
            }
        )
        return view.target_hosts_and_inputs.targets_host_groups.items

    def read_dynflow_output(self, entity_name, host_name):
        """Read dynflow console output"""
        view = self.navigate_to(self, 'Job Status', entity_name=entity_name, host_name=host_name)
        wait_for(lambda: view.overview.hosts_table.is_displayed, timeout=10)
        view.overview.hosts_table.row(host=host_name)['Actions'].widget.fill('Host task')
        view = TaskDetailsView(self.browser)
        view.wait_for_result()
        with self.browser.page.context.expect_page() as new_page_info:
            view.task.dynflow_console.click()
        new_page = new_page_info.value
        new_page.wait_for_load_state('domcontentloaded')
        old_page = self.browser.page
        self.browser.page = new_page
        self.browser.active_context = new_page
        console = DynflowConsoleView(self.browser)
        wait_for(lambda: console.is_displayed, timeout=100)
        result = console.output.read()
        self.browser.page = old_page
        self.browser.active_context = old_page
        new_page.close()
        return result

    def leapp_fix_inhibitor(self, entity_name, host_name, expected_state='Success'):
        """Fix inhibitors in leapp preupgrade report"""
        view = self.navigate_to(self, 'Job Status', entity_name=entity_name, host_name=host_name)
        view.leapp_preupgrade_report.leapp_report_title.click()
        wait_for(lambda: view.leapp_preupgrade_report.fix_selected.is_displayed, timeout=10)
        view.leapp_preupgrade_report.fix_selected.click()
        wait_for(
            lambda: view.overview.read()['job_status'] == expected_state,
            timeout=300,
            delay=10,
            logger=view.logger,
        )

@navigator.register(JobInvocationEntity, 'All')
class ShowAllJobs(NavigateStep):
    """Navigate to All Job Invocations screen."""

    VIEW = JobInvocationsView
    def step(self, *args, **kwargs):
        self.view.menu.select('Monitor', 'Jobs')

@navigator.register(JobInvocationEntity, 'Run')
class RunNewJob(NavigateStep):
    """Navigate to Create new Job Invocation screen."""

    VIEW = JobInvocationCreateView

    prerequisite = NavigateToSibling('All')

    def step(self, *args, **kwargs):
        self.parent.new.click()

@navigator.register(JobInvocationEntity, 'Job Status')
class JobStatus(NavigateStep):
    """Navigate to Job Invocation status screen.

    Args:
       entity_name: name of the job
       host_name: name of the host to which job was applied
    """

    VIEW = JobInvocationStatusView

    def prerequisite(self, *args, **kwargs):
        return self.navigate_to(self.obj, 'All')

    def step(self, *args, **kwargs):
        self.parent.search(f'host = {kwargs.get("host_name")}')
        self.parent.table.row(description=kwargs.get('entity_name'))['Description'].widget.click()
