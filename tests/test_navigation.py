from types import SimpleNamespace

from airgun.navigation import NavigateStep, NavigateStepWithWait


def test_post_navigate_receives_retry_count():
    calls = []

    class Step(NavigateStepWithWait):
        VIEW = None

        def post_navigate(self, _tries, *args, **kwargs):
            calls.append((_tries, args, kwargs))

    step = object.__new__(Step)
    step.DEFAULT_TRIES = 1
    step._name = 'destination'
    step.logger = SimpleNamespace(info=lambda *_args, **_kwargs: None)
    step.pre_navigate = lambda *_args, **_kwargs: None
    step.am_i_here = lambda *_args, **_kwargs: True
    step.resetter = lambda *_args, **_kwargs: None

    assert step.go(7, 'argument', option='value') is None
    assert calls == [(7, ('argument',), {'option': 'value'})]


def test_am_i_here_uses_view_state_not_entity_breadcrumb():
    step = object.__new__(NavigateStep)
    step.__dict__['view'] = SimpleNamespace(
        is_displayed=True,
        breadcrumb=SimpleNamespace(locations=['Domains', 'Edit DNS name']),
    )

    assert step.am_i_here(entity_name='entity lookup name') is True
