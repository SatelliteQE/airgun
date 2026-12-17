from configparser import ConfigParser
import logging
import os

SETTINGS_FILE_NAME = 'settings.ini'


def get_project_root():
    """Return the path to the project root directory.

    :return: A directory path.
    :rtype: str
    """
    return os.path.realpath(
        os.path.join(
            os.path.dirname(__file__),
            os.pardir,
        )
    )


class AirgunSettings:
    def __init__(self):
        self.verbosity = logging.INFO
        self.tmp_dir = None


class SatelliteSettings:
    def __init__(self):
        self.hostname = None
        self.username = None
        self.password = None


class PlaywrightSettings:
    def __init__(self):
        self.browser = 'chromium'
        self.screenshots_path = None
        self.headless = True
        self.slow_mo = 0
        self.provider = 'local'
        self.ws_endpoint = None
        self.browseroptions = None


class Settings:
    def __init__(self):
        self.configured = False
        self.airgun = AirgunSettings()
        self.satellite = SatelliteSettings()
        self.playwright = PlaywrightSettings()

    def _configure_logging(self):
        logging.captureWarnings(False)
        logging.basicConfig(
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            level=self.airgun.verbosity,
        )
        logging.getLogger('airgun').setLevel(self.airgun.verbosity)

    def _configure_thirdparty_logging(self):
        logging.getLogger('widgetastic_null').setLevel(self.airgun.verbosity)

    def configure(self, settings=None):
        """Parses arg `settings` or settings file if None passed and sets class
        attributes accordingly
        """
        config = ConfigParser()
        # using str instead of optionxform not to .lower() options
        config.optionxform = str
        if settings is not None:
            for section in settings:
                config.add_section(section)
                for key, value in settings[section].items():
                    config.set(section, key, str(value))
        else:
            settings_path = os.path.join(get_project_root(), SETTINGS_FILE_NAME)
            config.read(settings_path)

        for section in config.sections():
            if not hasattr(self, section):
                continue
            for key, value in config[section].items():
                setattr(getattr(self, section), key, value)

        self._configure_logging()
        self._configure_thirdparty_logging()

        self.configured = True
