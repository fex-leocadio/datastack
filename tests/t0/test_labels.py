"""T0: route label order and the swap rule (D39), six pairs as the audit required."""
import pytest

from tools import gates
from tools.gates import Route

pytestmark = pytest.mark.t0

R = Route


@pytest.mark.parametrize("current,candidate,allowed,why", [
    (R("read-write", "guard", "no-ask"), R("verified-read-only", "guard", "no-ask"), True, "better on mode"),
    (R("read-write", "guard", "no-ask"), R("read-write", "locked", "no-ask"), True, "better on lock"),
    (R("read-write", "guard", "no-ask"), R("read-write", "guard", "ask"), True, "better on host net"),
    (R("verified-read-only", "locked", "ask"), R("verified-read-only", "guard", "ask"), False, "worse on lock"),
    (R("verified-read-only", "guard", "ask"), R("read-write", "locked", "ask"), False, "mixed: better lock, worse mode"),
    (R("unverified", "none", "no-ask"), R("read-write", "none", "no-ask"), True, "equal: read-write = unverified"),
])
def test_swap_rule(cases, current, candidate, allowed, why):
    assert gates.swap_allowed(cases, current, candidate) is allowed, why


def test_axis_orders(cases):
    axes = cases["labels"]["axes"]
    assert axes["mode"]["verified-read-only"] > axes["mode"]["read-write"] == axes["mode"]["unverified"]
    assert axes["lock"]["locked"] > axes["lock"]["guard"] > axes["lock"]["none"]
    assert axes["host_net"]["ask"] > axes["host_net"]["no-ask"]


def test_unknown_label_is_never_better(cases):
    with pytest.raises(ValueError):
        gates.label_rank(cases, R("bypass", "locked", "ask"))
