from widgetastic.widget import (
    Checkbox,
    Select,
    Table,
    Text,
    TextInput,
    View,
)
from widgetastic_patternfly5 import BreadCrumb

from airgun.views.common import (
    AddRemoveResourcesView,
    AddRemoveSubscriptionsView,
    BaseLoggedInView,
    SatTab,
    SatTabWithDropdown,
    SearchableViewMixin,
)
from airgun.views.host_new import ContentViewDetailsCard
from airgun.widgets import (
    ActionsDropdown,
    ConfirmationDialog,
    EditableEntry,
    EditableEntrySelect,
    EditableLimitEntry,
    LimitInput,
)


class ActivationKeysView(BaseLoggedInView, SearchableViewMixin):
    """View for the ActivationKeys page"""

    title = Text(".//h2[contains(., 'Activation Keys')]")
    new = Text(".//button[contains(@href, '/activation_keys/new')]")
    table = Table('.//table', column_widgets={'Name': Text('.//a')})

    @property
    def is_displayed(self):
        return self.title.is_displayed


class ActivationKeyCreateView(BaseLoggedInView):
    """View for the ActivationKeys Create page"""

    breadcrumb = BreadCrumb()
    name = TextInput(id='name')
    hosts_limit = LimitInput()
    description = TextInput(id='description')

    # Button/link to open CV/LCE assignment modal
    assign_cv_env_btn = Text(".//button[contains(., 'Assign') or contains(@ng-click, 'assign')]")

    submit = Text(".//button[contains(@ng-click, 'handleSave')]")

    @property
    def is_displayed(self):
        # The form field is a stable readiness signal; the legacy breadcrumb
        # markup is not exposed through the PatternFly Playwright widget.
        return self.name.is_displayed


class ActivationKeyEditView(BaseLoggedInView):
    """View for the ActivationKeys Edit page"""

    action_menu = Text(".//button[contains(normalize-space(.), 'Select Action')]")
    breadcrumb = BreadCrumb()
    actions = ActionsDropdown(".//div[contains(@class, 'btn-group')]")
    dialog = ConfirmationDialog()

    @property
    def is_displayed(self):
        # The action menu is rendered on the detail page after the view hydrates.
        return self.action_menu.is_displayed

    @View.nested
    class details(SatTab):
        name = EditableEntry(name='Name')
        description = EditableEntry(name='Description')
        hosts_limit = EditableLimitEntry(name='Host Limit')
        host_limit_edit_btn = Text(
            locator='.//dd[@bst-edit-custom="activationKey.max_hosts"]//div[@ng-click="edit()"]'
        )
        unlimited_content_host_checkbox = Checkbox(
            locator='.//input[@ng-model="activationKey.unlimited_hosts"]'
        )
        host_limit_input = TextInput(locator='.//input[@ng-model="activationKey.max_hosts"]')
        host_limit_save_btn = Text(
            locator='.//dd[contains(@bst-edit-custom, "activationKey.max_hosts")]//button[@ng-click="save()"]'
        )
        host_limit_cancel_btn = Text(
            locator='.//dd[contains(@bst-edit-custom, "activationKey.max_hosts")]//button[@ng-click="cancel()"]'
        )

        service_level = EditableEntrySelect(name='Service Level')

        # Reuse the standalone ContentViewDetailsCard class from host_new.py
        content_view_details = ContentViewDetailsCard

        @property
        def is_displayed(self):
            """Override to avoid tab detection issues"""
            return True

        def select(self):
            """Override to prevent tab selection - Details is always visible"""
            pass

    @View.nested
    class subscriptions(SatTab):
        resources = View.nested(AddRemoveSubscriptionsView)

    @View.nested
    class repository_sets(SatTab, SearchableViewMixin):
        TAB_NAME = 'Repository Sets'
        repo_type = Select(locator='.//select[@id="repositoryTypes"]')
        actions = ActionsDropdown('.//div[contains(@class, "btn-group ng-scope")]/div')
        table = Table(locator='.//table')
        repository_name = Text(
            locator='.//table[@class="table table-bordered table-striped"]/tbody/tr//td[2]'
        )
        check_box = Checkbox(
            locator='.//table[@class="table table-bordered table-striped"]/tbody/tr//td[1]'
        )

    @View.nested
    class host_collections(SatTab):
        TAB_NAME = 'Host Collections'
        resources = View.nested(AddRemoveResourcesView)

    @View.nested
    class content_hosts(SatTabWithDropdown):
        TAB_NAME = 'Associations'
        SUB_ITEM = 'Content Hosts'
        table = Table(locator='.//table')
