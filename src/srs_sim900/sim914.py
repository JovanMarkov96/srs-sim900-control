from .sim910 import SIM910


class SIM914(SIM910):
    """SRS SIM914 Cascaded Preamplifier (dual-stage, high gain).

    Two cascaded gain stages giving four combined gain settings.
    Remote command set is identical to the SIM910; gain values differ.

    Valid gains : 100, 1000, 10000, 100000
    (verify available settings against the installed hardware version)

    Reference: SRS SIM914 manual, §3 (Remote Operation).
    """

    VALID_GAINS = {100, 1000, 10000, 100000}
