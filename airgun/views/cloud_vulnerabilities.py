from widgetastic.widget import Checkbox, Select, Text, TextInput, Widget
from widgetastic_patternfly5 import (
    Button as PF5Button,
    Dropdown as PF5Dropdown,
    FormSelect as PF5FormSelect,
    Modal as PF5Modal,
    Pagination as PF5Pagination,
)
from widgetastic_patternfly5.components.menus.select import CheckboxSelect as PF5CheckboxSelect
from widgetastic_patternfly5.ouia import (
    ExpandableTable as PF5OUIAExpandableTable,
)

from airgun.views.common import BaseLoggedInView
from airgun.views.host_new import PF5CheckboxTreeView
from airgun.widgets import SearchInput


class PreOpenedCheckboxSelect(PF5CheckboxSelect):
    """CheckboxSelect for popper menus opened by an external toggle button."""

    @property
    def is_open(self):
        return True

    @property
    def is_enabled(self):
        return True

    def open(self):
        pass

    def close(self, ignore_nonpresent=False):
        pass


class EditBusinessRiskModal(PF5Modal):
    """Modal for editing CVE business risk (single or bulk)."""

    ROOT = './/div[@data-ouia-component-id="edit-cve-business-risk-modal"]'

    title = Text('.//h1[contains(@class, "pf-v5-c-modal-box__title")]')
    selection_text = Text('.//div[contains(@class, "pf-v5-c-modal-box__body")]//p')

    # Radio buttons for business risk levels (using input name attribute)
    critical = Checkbox(locator='.//input[@name="Critical"]')
    high = Checkbox(locator='.//input[@name="High"]')
    medium = Checkbox(locator='.//input[@name="Medium"]')
    low = Checkbox(locator='.//input[@name="Low"]')
    not_defined = Checkbox(locator='.//input[@name="Not defined"]')

    justification_note = TextInput(locator='.//textarea[@aria-label="justification note"]')

    save = PF5Button('Save')
    cancel = PF5Button('Cancel')

    @property
    def is_displayed(self):
        return self.title.is_displayed


class EditStatusModal(PF5Modal):
    """Modal for editing CVE status (single or bulk)."""

    ROOT = './/div[@data-ouia-component-id="editCveStatusModal"]'

    title = Text('.//h1[contains(@class, "pf-v5-c-modal-box__title")]')
    selection_text = Text('.//div[contains(@class, "pf-v5-c-modal-box__body")]//p')

    # Dropdown for status options
    status_select = Select(locator='.//select')

    justification_note = TextInput(locator='.//textarea[@aria-label="justification note"]')
    no_overwrite = Checkbox(locator='.//input[@id="overwrite-checkbox"]')

    save = PF5Button('Save')
    cancel = PF5Button('Cancel')

    @property
    def is_displayed(self):
        return self.title.is_displayed


class BulkActionsMenu(Widget):
    """Bulk actions kebab menu for selected CVEs."""

    ROOT = './/button[@data-ouia-component-id="BulkActionsToggle"]'

    def item_select(self, item):
        """Open the bulk actions menu and click an item."""
        # Click the toggle button
        self.browser.click(self)

        # Wait for menu to appear and click the item
        # Use absolute XPath since menu is dynamically positioned in the document
        item_locator = f'.//div[contains(@class, "pf-v5-c-menu")]//span[contains(@class, "pf-v5-c-menu__item-text") and contains(text(), "{item}")]'
        self.browser.click(item_locator)


class RowActionsMenu(Widget):
    """Row kebab menu for individual CVE actions."""

    ROOT = './/button[@aria-label="Kebab toggle"]'

    def read(self):
        """This column doesn't have readable data."""
        return None

    def item_select(self, item):
        """Open the kebab menu and click an item."""
        # Click the kebab button (this widget's root element)
        self.browser.click(self)

        # Wait for menu to appear and click the item
        # The menu appears as a sibling of the button in the parent <td>
        # Search from parent to find the menu
        item_locator = f'.//div[contains(@class, "pf-v5-c-menu")]//span[contains(@class, "pf-v5-c-menu__item-text") and contains(text(), "{item}")]'
        self.browser.click(item_locator)


class FilterTypeMenu(Widget):
    """Dropdown for selecting the type of filter (e.g., 'Applies to OS')"""

    ROOT = './/button[@aria-label="Conditional filter toggle"]'

    def item_select(self, item):
        """Open the filter type menu and click an item."""
        # Click the toggle button
        self.browser.click(self)

        # Wait for menu to appear and click the item (search from document root)
        item_locator = f'.//div[contains(@class, "pf-v5-c-menu")]//span[contains(@class, "pf-v5-c-menu__item-text") and contains(text(), "{item}")]'
        self.browser.click(item_locator)


class ExportMenu(Widget):
    """Export dropdown menu for downloading vulnerabilities data."""

    ROOT = './/button[contains(@class, "pf-v5-c-menu-toggle") and @aria-label="Export"]'

    def item_select(self, item):
        """Open the export menu and click an item."""
        self.browser.click(self)
        item_locator = (
            f'.//div[@data-ouia-component-id="Export"]'
            f'//span[contains(@class, "pf-v5-c-menu__item-text")'
            f' and contains(text(), "{item}")]'
        )
        self.browser.click(item_locator)


class TableSortWidget(Widget):
    """Widget for sorting table columns by clicking column headers."""

    ROOT = './/table[@data-ouia-component-id="cves-table"]'

    def sort_by(self, column_name):
        """Click the sort button for a specific column."""
        sort_button_locator = (
            './/th[contains(@class, "pf-v5-c-table__sort")]'
            '//button[contains(@class, "pf-v5-c-table__button")'
            f' and .//span[normalize-space(.)="{column_name}"]]'
        )
        self.browser.click(sort_button_locator)
        self.browser.plugin.ensure_page_safe()


class CloudVulnerabilityView(BaseLoggedInView):
    """Main Insights Vulnerabilities view."""

    title = Text('.//h1[normalize-space(.)="Vulnerabilities"]')

    # Locator template for filter chip close button
    filter_chip_group_locator = (
        './/div[contains(concat(" ", normalize-space(@class), " "), " pf-v5-c-chip-group ")'
        ' and .//span[contains(@class, "pf-v5-c-chip-group__label")'
        ' and normalize-space(.)="{filter_name}"]]'
    )
    close_filter_locator = filter_chip_group_locator + '//button[@aria-label="close"]'

    cves_with_known_exploits_card = PF5Button(
        './/div[@data-ouia-component-type="PF5/Card"][.//b[text()="CVEs with known exploits"]]'
    )
    cves_with_security_rules_card = PF5Button(
        './/div[@data-ouia-component-type="PF5/Card"][.//b[text()="CVEs with security rules"]]'
    )
    cves_with_critical_severity_card = PF5Button(
        './/div[@data-ouia-component-type="PF5/Card"][.//b[text()="CVEs with critical severity"]]'
    )
    cves_with_important_severity_card = PF5Button(
        './/div[@data-ouia-component-type="PF5/Card"][.//b[text()="CVEs with important severity"]]'
    )
    search_bar = SearchInput(locator='.//input[contains(@aria-label, "search-field")]')
    cve_menu_toggle = PF5Button('.//button[contains(@class, "pf-v5-c-menu-toggle")]')
    no_cves_found_message = Text('.//h5[contains(@class, "pf-v5-c-empty-state__title-text")]')
    no_authorized_header = Text('.//div[@data-ouia-component-id="NotAuthorized-header"]')
    export_menu = ExportMenu()

    # OS Filter widgets
    # Multi-step conditional filter:
    # 1. Select "Applies to OS" from filter_type_menu
    # 2. Click the os_filter_button to open the dropdown
    # 3. Select OS versions from the os_filter_tree (TreeView with checkboxes)
    filter_type_menu = FilterTypeMenu()
    os_filter_button = PF5Button(locator='.//button[@aria-label="Group filter"]')
    os_filter_tree = PF5CheckboxTreeView(locator='.//div[@class="pf-v5-c-tree-view"]')

    # Advisory filter widgets
    advisory_filter_button = PF5Button(locator='.//button[@aria-label="Options menu"]')
    advisory_filter_select = PreOpenedCheckboxSelect(
        locator='//div[@data-ouia-component-id="Filter by advisory"]'
    )

    # Bulk actions menu
    bulk_actions = BulkActionsMenu()

    # Modals
    edit_business_risk_modal = EditBusinessRiskModal()
    edit_status_modal = EditStatusModal()

    one_or_more_hosts_filter_cancel = PF5Button(
        locator=(
            filter_chip_group_locator.format(filter_name='Hosts')
            + '//div[contains(@class, "pf-v5-c-chip")'
            ' and .//span[contains(@class, "pf-v5-c-chip__text") and normalize-space(.)="1 or more"]]'
            '//button[@aria-label="close"]'
        )
    )
    table_sort = TableSortWidget()

    vulnerabilities_table = PF5OUIAExpandableTable(
        component_id='cves-table',
        column_widgets={
            0: Checkbox(locator='.//label/input[@type="checkbox"]'),
            1: PF5Button(locator='.//button[@aria-label="Details"]'),
            'CVE ID': Text('.//td[@data-label="CVE ID"]'),
            'Publish date': Text('.//td[@data-label="Publish date"]'),
            'Severity': Text('.//td[@data-label="Severity"]'),
            'CVSS base score': Text('.//td[@data-label="CVSS base score"]'),
            'Affected hosts': Text('.//td[@data-label="Affected hosts"]'),
            'Applies to OS': Text('.//td[@data-label="Applies to OS"]'),
            'Business risk': Text('.//td[@data-label="Business risk"]'),
            'Status': Text('.//td[@data-label="Status"]'),
            'Advisory': Text('.//td[@data-label="Advisory"]'),
            'Column with row actions': RowActionsMenu(),
        },
    )
    pagination = PF5Pagination()

    @property
    def is_displayed(self):
        return self.title.is_displayed or self.no_authorized_header.is_displayed


class ActionsDropdownMenu(Widget):
    """Actions dropdown menu on CVE details page."""

    ROOT = './/button[@data-testid="dropdown-toggle"]'

    def item_select(self, item):
        """Open the actions dropdown and click an item."""
        # Click the toggle button
        self.browser.click(self)

        # Wait for menu to appear and click the item
        # Use absolute XPath since menu is dynamically positioned in the document
        item_locator = f'.//div[contains(@class, "pf-v5-c-menu")]//span[contains(@class, "pf-v5-c-menu__item-text") and contains(text(), "{item}")]'
        self.browser.click(item_locator)


class CVEDetailsView(BaseLoggedInView):
    """Class that describes the Vulnerabilities Details page"""

    title = Text('.//h1[@data-ouia-component-type="RHI/Header"]')
    description = Text('.//div[@class="pf-v5-c-content"]')
    search_bar = SearchInput(locator='.//input[contains(@aria-label, "search-field")]')

    # Actions dropdown
    actions_dropdown = ActionsDropdownMenu()

    # Modals (shared with main view)
    edit_business_risk_modal = EditBusinessRiskModal()
    edit_status_modal = EditStatusModal()

    actions = PF5Dropdown(
        locator='.//div[./button[contains(@class, "pf-v5-c-menu-toggle") and contains(., "Actions")]]'
    )
    affected_hosts_table = PF5OUIAExpandableTable(
        component_id='systems-table',
        column_widgets={
            'Name': Text('./a'),
            'OS': Text('.//td[contains(@data-label, "OS")]'),
            'Last seen': Text('.//td[contains(@data-label, "Last seen")]'),
        },
    )

    @property
    def is_displayed(self):
        return self.title.is_displayed


class EditVulnerabilitiesModal(PF5Modal):
    """View representing edit CVE Modal"""

    title = Text('.//h1[contains(@class, "pf-v5-c-modal-box__title")]')
    justification_note = TextInput(
        locator=".//textarea[contains(@aria-label, 'justification note')]"
    )
    status = PF5FormSelect(locator=".//select[contains(@aria-label, 'Select Input')]")
    save = PF5Button('Save')
    cancel = PF5Button('Cancel')

    @property
    def is_displayed(self):
        return self.title.is_displayed
