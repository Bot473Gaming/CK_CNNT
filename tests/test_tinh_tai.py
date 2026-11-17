import math

from tinh_tai import extrapolate, required_instances, requests_per_second


def test_scenario_a_is_15_rps():
    assert requests_per_second(3000, 3, 600) == 15.0


def test_scenario_b_is_300_rps():
    assert requests_per_second(3000, 3, 30) == 300.0


def test_required_instances_rounds_up():
    # 300 * 1.3 / 120 = 3.25 -> 4
    assert required_instances(300, 120) == 4


def test_required_instances_exact_boundary():
    assert required_instances(120, 130, headroom=0.3) == 2  # 120*1.3/130 = 1.2 -> 2


def test_extrapolate_linear():
    assert math.isclose(extrapolate(350.0, 100, 3000), 10500.0)
