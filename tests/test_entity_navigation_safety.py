from types import SimpleNamespace
from unittest.mock import Mock

import navmazing
import pytest
from widgetastic.exceptions import NoSuchElementException

from airgun.entities.activationkey import EditExistingActivationKey
from airgun.entities.domain import EditDomain
from airgun.entities.os import EditOperatingSystem
from airgun.entities.user import EditUser


@pytest.mark.parametrize(
    ('step_class', 'section', 'field'),
    [(EditDomain, 'domain', 'full_name'), (EditUser, 'user', 'login')],
)
def test_edit_navigation_checks_requested_identity(step_class, section, field):
    identity = Mock()
    identity.read.return_value = 'object-a'
    view = SimpleNamespace(is_displayed=True, **{section: SimpleNamespace(**{field: identity})})
    step = object.__new__(step_class)
    step.__dict__['view'] = view

    assert step.am_i_here(entity_name='object-a') is True
    assert step.am_i_here(entity_name='object-b') is False
    assert step.am_i_here() is False
    identity.read.side_effect = NoSuchElementException('identity is not available')
    assert step.am_i_here(entity_name='object-a') is False


def test_os_edit_lookup_uses_exact_title():
    step = object.__new__(EditOperatingSystem)
    step.parent = Mock()
    row = step.parent.table.row.return_value
    row.__getitem__ = Mock(return_value=Mock(widget=Mock()))
    step.step(entity_name='target')
    step.parent.table.row.assert_called_once_with(title='target')
    row.__getitem__.return_value.widget.click.assert_called_once_with()


def test_activation_key_navigation_checks_identity_not_just_route():
    identity = Mock()
    identity.read.return_value = 'key-a'
    view = SimpleNamespace(is_displayed=True, details=SimpleNamespace(name=identity))
    step = object.__new__(EditExistingActivationKey)
    step.__dict__['view'] = view
    step.navigate_obj = SimpleNamespace(browser=SimpleNamespace(page=SimpleNamespace(
        url='https://example.test/activation_keys/123'
    )))

    assert step.am_i_here(entity_name='key-a') is True
    assert step.am_i_here(entity_name='key-b') is False
    assert step.am_i_here() is False
    identity.read.side_effect = NoSuchElementException('identity is not available')
    assert step.am_i_here(entity_name='key-a') is False


@pytest.mark.parametrize('changes_to_requested_entity', [False, True])
def test_domain_navigation_never_returns_wrong_entity(monkeypatch, changes_to_requested_entity):
    state = {'name': 'object-a'}
    identity = SimpleNamespace(read=lambda: state['name'])
    view = SimpleNamespace(is_displayed=True, domain=SimpleNamespace(full_name=identity))
    step = object.__new__(EditDomain)
    step.__dict__['view'] = view
    step._name = 'Edit'
    step.logger = Mock()
    step.prerequisite = Mock(return_value=object())
    step.resetter = Mock()

    def select_entity(*_args, **kwargs):
        if changes_to_requested_entity:
            state['name'] = kwargs['entity_name']

    step.step = Mock(side_effect=select_entity)
    monkeypatch.setattr(
        'airgun.navigation.wait_for',
        lambda func, func_args, func_kwargs, **_kwargs: (func(*func_args, **func_kwargs), 0),
    )
    if changes_to_requested_entity:
        assert step.go(entity_name='object-b') is view
    else:
        with pytest.raises(navmazing.NavigationTriesExceeded):
            step.go(entity_name='object-b')
    step.prerequisite.assert_called_once_with(entity_name='object-b')
    step.step.assert_called_once_with(entity_name='object-b')
