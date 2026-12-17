from widgetastic.utils import ParametrizedLocator
from widgetastic.widget import ConditionalSwitchableView, Table, Text, TextInput, View
from widgetastic_patternfly import BreadCrumb
from widgetastic_patternfly5 import (
    Button as PF5Button,
)
from widgetastic_patternfly5.ouia import Select as PF5OUIASelect

from airgun.views.common import BaseLoggedInView, SatTab, SearchableViewMixinPF4
from airgun.views.host_new import EditAnsibleRolesView
from airgun.widgets import (
    ActionsDropdown,
    ConfigGroupMultiSelect,
    FilteredDropdown,
    MultiSelect,
    OptionalChipGroup,
    OptionalFilteredDropdown,
    PuppetClassesMultiSelect,
    RadioGroup,
)


class ActivationKeyDropDown(ActionsDropdown):
    dropdown = Text('.//*[self::div]')

    @property
    def items(self):
        """Returns a list of all dropdown items as strings."""
        self.dropdown.click()
        return [
            self.browser.text(el) for el in self.browser.elements(self.ITEMS_LOCATOR, parent=self)
        ]


class HostGroupsView(BaseLoggedInView, SearchableViewMixinPF4):
    title = Text(
        "//h1[contains(., 'Host Group Configuration') or normalize-space(.)='Host Groups']"
    )
    new = Text("//a[contains(@href, '/hostgroups/new')]")
    new_on_blank_page = PF5Button('Create Host Group')
    table = Table(
        './/table',
        column_widgets={
            'Name': Text('./a'),
            'Actions': ActionsDropdown("./div[contains(@class, 'btn-group')]"),
        },
    )

    @property
    def is_displayed(self):
        page_loaded = self.browser.wait_for_element(
            self.title, exception=False
        ) or self.browser.wait_for_element(self.new_on_blank_page, exception=False)
        return page_loaded and self.browser.url.endswith('hostgroups')


class HostGroupCreateView(BaseLoggedInView):
    breadcrumb = BreadCrumb()
    submit = Text('//input[@name="commit"]')

    @property
    def is_displayed(self):
        breadcrumb_loaded = self.browser.wait_for_element(self.breadcrumb, exception=False)
        return (
            breadcrumb_loaded
            and self.breadcrumb.locations[0] == 'Host Groups'
            and self.breadcrumb.read() == 'Create Host Group'
        )

    @View.nested
    class host_group(SatTab):
        TAB_NAME = 'Host Group'

        parent_name = FilteredDropdown(id='hostgroup_parent_id')
        name = TextInput(id='hostgroup_name')
        description = TextInput(id='hostgroup_description')
        content_view_environment = FilteredDropdown(id='hostgroup_content_view_environment_id')
        content_source = FilteredDropdown(id='content_source_id')
        puppet_environment = OptionalFilteredDropdown(id='hostgroup_puppet_attributes_environment')
        deploy = FilteredDropdown(id='hostgroup_compute_resource')
        puppet_master = OptionalFilteredDropdown(id='hostgroup_puppet_proxy')
        puppet_ca = OptionalFilteredDropdown(id='hostgroup_puppet_ca_proxy')
        openscap_capsule = OptionalFilteredDropdown(id='hostgroup_openscap_proxy')

    @View.nested
    class ansible_roles(SatTab):
        TAB_NAME = 'Ansible Roles'

        @View.nested
        class resources(EditAnsibleRolesView):
            pass

    @View.nested
    class puppet_enc(SatTab):
        TAB_NAME = 'Puppet ENC'
        config_groups = ConfigGroupMultiSelect(locator='.')
        classes = PuppetClassesMultiSelect(locator='.')

    @View.nested
    class network(SatTab):
        domain = FilteredDropdown(id='hostgroup_domain')
        ipv4_subnet = FilteredDropdown(id='hostgroup_subnet')
        ipv6_subnet = FilteredDropdown(id='hostgroup_subnet6')
        realm = FilteredDropdown(id='hostgroup_realm')

    @View.nested
    class operating_system(SatTab):
        TAB_NAME = 'Operating System'

        architecture = FilteredDropdown(id='hostgroup_architecture')
        operating_system = FilteredDropdown(id='hostgroup_operatingsystem')
        media_type = RadioGroup(locator="//div[label[contains(., 'Media Selection')]]")
        media_content = ConditionalSwitchableView(reference='media_type')

        @media_content.register('All Media')
        class TypeMedium(View):
            media = FilteredDropdown(id='hostgroup_medium')

        @media_content.register('Synced Content')
        class TypeSynced(View):
            synced_content = FilteredDropdown(id='host_group_kickstart_repository')

        ptable = FilteredDropdown(id='hostgroup_ptable')
        root_password = TextInput(id='hostgroup_root_pass')

    @View.nested
    class parameters(SatTab):
        pass

    @View.nested
    class locations(SatTab):
        resources = MultiSelect(id='ms-hostgroup_location_ids')

    @View.nested
    class organizations(SatTab):
        # Satellite builds differ on the tab label spelling: 'Organizations'
        # (US) on some, 'Organisations' (British) on others. Match either
        # spelling instead of relying on the auto-derived TAB_NAME.
        TAB_LOCATOR = ParametrizedLocator(
            './/ul[contains(@class, "nav-tabs")]/li[./a['
            'contains(normalize-space(.), "Organizations") or '
            'contains(normalize-space(.), "Organisations")]]'
        )
        resources = MultiSelect(id='ms-hostgroup_organization_ids')

    @View.nested
    class activation_keys(SatTab):
        TAB_NAME = 'Activation Keys'
        activation_keys = PF5OUIASelect(component_id='ak-select')
        ak_chip_group = OptionalChipGroup(
            locator='//div[@aria-label="Chip group category" and @data-ouia-component-type="PF5/ChipGroup"]'
        )


class HostGroupEditView(HostGroupCreateView):
    breadcrumb = BreadCrumb()
    submit = Text('//input[@name="commit"]')

    @property
    def is_displayed(self):
        breadcrumb_loaded = self.browser.wait_for_element(self.breadcrumb, exception=False)
        return (
            breadcrumb_loaded
            and self.breadcrumb.locations[0] == 'Host Groups'
            and self.breadcrumb.read().startswith('Edit ')
        )
