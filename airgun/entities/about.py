from airgun.entities.base import BaseEntity
from airgun.navigation import NavigateStepWithWait as NavigateStep, navigator
from airgun.views.about import AboutView


class AboutEntity(BaseEntity):
    endpoint_path = '/about'

@navigator.register(AboutEntity, 'All')
class ShowAboutPage(NavigateStep):
    """Navigate to About page."""

    VIEW = AboutView
    def step(self, *args, **kwargs):
        self.view.menu.select('Administer', 'About')
