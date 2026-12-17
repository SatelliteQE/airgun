from widgetastic.widget import Text
from widgetastic_patternfly5 import BreadCrumb, Button

from airgun.views.common import BaseLoggedInView, SatTable, SearchableViewMixin


class ConfigReportsView(BaseLoggedInView, SearchableViewMixin):
    title = Text(".//h1[normalize-space(.)='Reports']")
    export = Button('Export')
    table = SatTable(
        './/table',
        column_widgets={
            'Last report': Text('./a'),
            'Actions': Text('.//a[@data-method="delete"]'),
        },
    )

    @property
    def is_displayed(self):
        return self.title.is_displayed


class ConfigReportDetailsView(BaseLoggedInView):
    breadcrumb = BreadCrumb()

    @property
    def is_displayed(self):
        return self.breadcrumb.is_displayed and self.breadcrumb.locations[0] == 'Config Reports'

    delete = Button('Delete')
    host_details = Button('Host details')
