from contextlib import contextmanager
from unittest.mock import Mock

import pytest

from airgun.entities.host import HostEntity
from airgun.entities.host_new import NewHostEntity
from airgun.entities.os import OperatingSystemEntity


@pytest.mark.parametrize('entity_class', [OperatingSystemEntity, HostEntity, NewHostEntity])
@pytest.mark.parametrize('cancel', [False, True])
def test_delete_arms_confirmation_before_trigger(entity_class, cancel):
    entity = object.__new__(entity_class)
    entity.browser = Mock()
    view = Mock()
    view.flash = Mock(spec=['assert_no_error', 'dismiss'])
    entity.navigate_to = Mock(return_value=view)
    armed = []
    triggered = []

    @contextmanager
    def handle_alert_on(*, cancel):
        armed.append(cancel)
        try:
            yield
        finally:
            armed.clear()

    def trigger(*_args):
        assert armed == [cancel]
        triggered.append(True)

    entity.browser.handle_alert_on = handle_alert_on
    if entity_class is OperatingSystemEntity:
        view.table.row.return_value.__getitem__ = Mock(
            return_value=Mock(widget=Mock(fill=trigger))
        )
    else:
        view.get_row_kebab.return_value.item_select.side_effect = trigger

    entity.delete('test-object', cancel=cancel)
    assert triggered == [True]
    assert not armed
    if entity_class is OperatingSystemEntity:
        view.table.row.assert_called_once_with(title='test-object')
    else:
        view.table.row.assert_called_once_with(name='test-object')
        view.get_row_kebab.assert_called_once_with(row=view.table.row.return_value)


@pytest.mark.parametrize('entity_class', [OperatingSystemEntity, HostEntity, NewHostEntity])
def test_delete_does_not_act_when_exact_row_is_missing(entity_class):
    view = Mock()
    view.table.row.side_effect = LookupError('Exact row not found')
    entity = entity_class.__new__(entity_class)
    entity.navigate_to = Mock(return_value=view)
    entity.browser = Mock()
    entity.browser.handle_alert_on.return_value.__enter__ = Mock()
    entity.browser.handle_alert_on.return_value.__exit__ = Mock(return_value=False)

    with pytest.raises(LookupError, match='Exact row not found'):
        entity.delete('missing-object')
    view.get_row_kebab.assert_not_called()
    entity.browser.refresh.assert_not_called()
