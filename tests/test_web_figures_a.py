"""Stream A's deep-dive figures: the business-day offset used by the E "heartbeat" chart, and the simulated-data source note."""
import numpy as np

from analysis import web_figures_a as w
from analysis.data_sources import FIGURE_SOURCES, SIMULATED, sources_markdown


def _d(s):
    return np.datetime64(s)


def test_offset_is_zero_on_release_day_and_counts_business_days():
    rel = [_d("2024-05-02")]                                   # Thursday
    assert w._bday_offset(_d("2024-05-02"), rel) == 0
    assert w._bday_offset(_d("2024-05-03"), rel) == 1          # Friday
    assert w._bday_offset(_d("2024-05-06"), rel) == 2          # Monday: the weekend does not count
    assert w._bday_offset(_d("2024-04-30"), rel) == -2


def test_offset_uses_the_nearest_release_and_a_tie_counts_as_after():
    rel = [_d("2024-05-01"), _d("2024-05-07")]                 # Wed and the next Tue: Fri 3 May is 2 after and 2 before
    assert w._bday_offset(_d("2024-05-02"), rel) == 1
    assert w._bday_offset(_d("2024-05-03"), rel) == 2


def test_simulated_figure_says_it_has_no_real_data():
    assert FIGURE_SOURCES["6bw_kalibracija"] == [] and "6bw_kalibracija" in SIMULATED
    assert "izmišljeni" in sources_markdown("6bw_kalibracija")
