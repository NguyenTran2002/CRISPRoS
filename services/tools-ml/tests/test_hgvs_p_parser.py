"""Tests for the HGVS-p parser in `esm2.parse_hgvs_p`."""

from __future__ import annotations

import pytest
from esm2 import parse_hgvs_p


def test_three_letter_hbb_glu7val() -> None:
    assert parse_hgvs_p("p.Glu7Val") == ("E", 7, "V")


def test_one_letter_hbb_e6v() -> None:
    assert parse_hgvs_p("p.E6V") == ("E", 6, "V")


def test_three_letter_tp53_arg175his() -> None:
    assert parse_hgvs_p("p.Arg175His") == ("R", 175, "H")


def test_one_letter_kras_g12d() -> None:
    assert parse_hgvs_p("p.G12D") == ("G", 12, "D")


def test_unparseable_no_position_raises() -> None:
    with pytest.raises(ValueError):
        parse_hgvs_p("p.foo")


def test_unknown_three_letter_code_raises() -> None:
    with pytest.raises(ValueError):
        parse_hgvs_p("p.Xyz1Val")
