"""Opt-in hooks for recording Selenium commands performed by UI tests."""

from contextvars import ContextVar
from datetime import UTC, datetime
from hashlib import sha256
import logging
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

LOGGER = logging.getLogger(__name__)

_INTERACTION_RECORDER = ContextVar('airgun_interaction_recorder', default=None)
_ELEMENT_LOCATORS = ('element-6066-11e4-a52e-4f735466cecf', 'ELEMENT')
_FIND_COMMANDS = {
    'findElement',
    'findElements',
    'findChildElement',
    'findChildElements',
}
_ELEMENT_ACTIONS = {
    'clickElement': 'click',
    'clearElement': 'clear',
    'sendKeysToElement': 'type',
    'submitElement': 'submit',
}
_ELEMENT_READS = {
    'getElementText': 'read_text',
    'getElementAttribute': 'read_attribute',
    'getElementProperty': 'read_property',
    'isElementDisplayed': 'check_visibility',
    'isElementEnabled': 'check_enabled',
    'isElementSelected': 'check_selected',
}


def set_interaction_recorder(recorder):
    """Set a callback which receives Selenium interaction events in this context."""
    return _INTERACTION_RECORDER.set(recorder)


def reset_interaction_recorder(token):
    """Restore the previous interaction callback."""
    _INTERACTION_RECORDER.reset(token)


def _safe_url(url):
    if not isinstance(url, str):
        return None
    parsed = urlsplit(url)
    host = parsed.hostname or ''
    try:
        port = parsed.port
    except ValueError:
        port = None
    if port:
        host = f'{host}:{port}'
    query = urlencode([(key, '<redacted>') for key, _ in parse_qsl(parsed.query)])
    return urlunsplit((parsed.scheme, host, parsed.path, query, ''))


def _element_ids(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in _ELEMENT_LOCATORS:
                yield str(child)
            else:
                yield from _element_ids(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _element_ids(child)
    elif hasattr(value, 'id'):
        yield str(value.id)


def _script_is_interactive(script):
    script = script.lower()
    # Airgun runs this read-only readiness probe before many UI operations.
    return not ('jqueryinactive' in script and 'ajaxinactive' in script)


def _action_chain_type(action_names):
    pointer_downs = action_names.count('pointerDown')
    pointer_ups = action_names.count('pointerUp')
    if pointer_downs and pointer_ups:
        if pointer_downs > 1:
            return 'double_click'
        pointer_down = action_names.index('pointerDown')
        pointer_up = action_names.index('pointerUp')
        if 'pointerMove' in action_names[pointer_down + 1 : pointer_up]:
            return 'drag'
        return 'click'
    if 'keyDown' in action_names or 'keyUp' in action_names:
        return 'keyboard_action'
    if 'pointerMove' in action_names:
        return 'hover'
    return 'action_chain'


def instrument_webdriver(driver, session_name=None):  # noqa: C901
    """Record element lookups and browser actions at Selenium's command boundary.

    Recording is inactive unless the current context has a callback. Input values and
    script arguments are intentionally omitted from emitted events.
    """
    recorder = _INTERACTION_RECORDER.get()
    if recorder is None or getattr(driver, '_airgun_interaction_recorder_installed', False):
        return driver

    original_execute = driver.execute
    element_locators = {}
    current_url = None

    def emit(event_type, **details):
        event = {
            'timestamp': datetime.now(UTC).isoformat(),
            'session': session_name,
            'event': event_type,
            'page_url': _safe_url(current_url),
            'outcome': 'success',
            **details,
        }
        try:
            recorder(event)
        except Exception:
            LOGGER.exception('Unable to write UI interaction event')

    def locator_for(params):
        locator = {'by': params.get('using'), 'value': params.get('value')}
        if params.get('id') is not None:
            parent_element_id = str(params['id'])
            locator['parent_element_id'] = parent_element_id
            parent_locator = element_locators.get(parent_element_id)
            if parent_locator is not None:
                locator['parent_locator'] = parent_locator
        return locator

    def target_for(element_id):
        element_id = str(element_id)
        return {'element_id': element_id, 'locator': element_locators.get(element_id)}

    def remember_elements(result, locator):
        value = result.get('value') if isinstance(result, dict) else result
        elements = value if isinstance(value, (list, tuple)) else (value,)
        element_ids = []
        for element in elements:
            element_id = getattr(element, 'id', None)
            if element_id is not None:
                element_id = str(element_id)
                element_locators[element_id] = locator
                element_ids.append(element_id)
        return element_ids

    def refresh_url():
        nonlocal current_url
        try:
            response = original_execute('getCurrentUrl', {})
        except Exception:  # noqa: BLE001
            return
        new_url = response.get('value') if isinstance(response, dict) else response
        if isinstance(new_url, str) and new_url != current_url:
            previous_url = current_url
            current_url = new_url
            element_locators.clear()
            emit('route_change', previous_url=_safe_url(previous_url), url=_safe_url(new_url))

    def execute(command, params=None):  # noqa: C901
        nonlocal current_url
        params = params or {}
        command_name = getattr(command, 'value', command)
        command_name = str(command_name)

        try:
            result = original_execute(command, params)
        except Exception as error:
            if command_name in _FIND_COMMANDS:
                emit(
                    'lookup',
                    locator=locator_for(params),
                    outcome='error',
                    error_type=type(error).__name__,
                )
            elif command_name in _ELEMENT_ACTIONS:
                element_id = params.get('id')
                emit(
                    _ELEMENT_ACTIONS[command_name],
                    target=target_for(element_id) if element_id is not None else None,
                    outcome='error',
                    error_type=type(error).__name__,
                )
            elif command_name == 'actions':
                ids = list(dict.fromkeys(_element_ids(params)))
                emit(
                    'action_chain',
                    targets=[target_for(element_id) for element_id in ids],
                    outcome='error',
                    error_type=type(error).__name__,
                )
            elif command_name in _ELEMENT_READS:
                element_id = params.get('id')
                details = {'target': target_for(element_id)} if element_id is not None else {}
                if command_name in {'getElementAttribute', 'getElementProperty'}:
                    details['attribute'] = params.get('name')
                emit(
                    _ELEMENT_READS[command_name],
                    **details,
                    outcome='error',
                    error_type=type(error).__name__,
                )
            elif command_name in {'goBack', 'goForward', 'refresh', 'get'}:
                emit(
                    'navigate',
                    command=command_name,
                    outcome='error',
                    error_type=type(error).__name__,
                )
            elif command_name in {'executeScript', 'executeAsyncScript'}:
                script = params.get('script', '')
                if isinstance(script, str) and _script_is_interactive(script):
                    emit(
                        'script',
                        script_hash=sha256(script.encode()).hexdigest()[:16],
                        outcome='error',
                        error_type=type(error).__name__,
                    )
            raise

        if command_name == 'get':
            previous_url = current_url
            current_url = params.get('url')
            element_locators.clear()
            emit('navigate', previous_url=_safe_url(previous_url), url=_safe_url(current_url))
            refresh_url()
        elif command_name == 'getCurrentUrl':
            new_url = result.get('value') if isinstance(result, dict) else result
            if new_url and new_url != current_url:
                previous_url = current_url
                current_url = new_url
                element_locators.clear()
                emit('route_change', previous_url=_safe_url(previous_url), url=_safe_url(new_url))
        elif command_name in _FIND_COMMANDS:
            locator = locator_for(params)
            element_ids = remember_elements(result, locator)
            value = result.get('value') if isinstance(result, dict) else result
            count = len(value) if isinstance(value, (list, tuple)) else int(value is not None)
            emit(
                'lookup',
                locator=locator,
                element_ids=element_ids,
                result_count=count,
                outcome='success',
            )
        elif command_name in _ELEMENT_ACTIONS:
            action = _ELEMENT_ACTIONS[command_name]
            element_id = params.get('id')
            emit(action, target=target_for(element_id) if element_id is not None else None)
        elif command_name == 'sendKeysToActiveElement':
            emit('type', target={'element': 'active'})
        elif command_name == 'actions':
            action_names = []
            for source in params.get('actions', ()):
                action_names.extend(
                    action.get('type')
                    for action in source.get('actions', ())
                    if isinstance(action, dict) and action.get('type')
                )
            ids = list(dict.fromkeys(_element_ids(params)))
            emit(
                _action_chain_type(action_names),
                actions=action_names,
                targets=[target_for(element_id) for element_id in ids],
            )
        elif command_name in _ELEMENT_READS:
            element_id = params.get('id')
            event_type = _ELEMENT_READS[command_name]
            details = {'target': target_for(element_id)} if element_id is not None else {}
            if command_name in {'getElementAttribute', 'getElementProperty'}:
                details['attribute'] = params.get('name')
            emit(event_type, **details)
        elif command_name in {'goBack', 'goForward', 'refresh'}:
            emit(command_name, outcome='success')
            refresh_url()
        elif command_name in {
            'switchToFrame',
            'switchToParentFrame',
            'switchToWindow',
            'newWindow',
            'close',
        }:
            emit('browser_context_change', command=command_name)
        elif command_name in {'acceptAlert', 'dismissAlert', 'setAlertValue'}:
            emit('alert_action', command=command_name)
        elif command_name in {'executeScript', 'executeAsyncScript'}:
            script = params.get('script', '')
            if isinstance(script, str) and _script_is_interactive(script):
                ids = list(dict.fromkeys(_element_ids(params.get('args', ()))))
                emit(
                    'script',
                    script_hash=sha256(script.encode()).hexdigest()[:16],
                    targets=[target_for(element_id) for element_id in ids],
                )
                refresh_url()

        if command_name in {
            'actions',
            *_ELEMENT_ACTIONS,
            'sendKeysToActiveElement',
            'submitElement',
        }:
            refresh_url()

        return result

    driver.execute = execute
    driver._airgun_interaction_recorder_installed = True
    return driver
