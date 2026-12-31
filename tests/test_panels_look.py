"""The pictures that follow the look: the address each one gets."""
import pytest

from council.panels_look import Painter

BLOCK = "11111111-1111-1111-1111-111111111111"
PAGE = "22222222-2222-2222-2222-222222222222"


def addresses(**more):
    config = {"address": "https://memory.example.com/resim/", "blocks": {BLOCK: "yolda"},
              "cells": [{"page": PAGE, "column": "Cover", "name": "kart-su"}], **more}
    jobs = [request[2] for _, request in Painter._jobs(None, config, "notion", [])]
    return [jobs[0]["image"]["external"]["url"], jobs[1]["properties"]["Cover"]["files"][0]["external"]["url"]]


def test_a_picture_has_a_plain_address_until_it_was_drawn_anew():
    base = "https://memory.example.com/resim/notion"
    assert addresses() == [f"{base}/yolda.svg", f"{base}/kart-su.svg"]
    assert addresses(version=2) == [f"{base}/yolda.svg?v=2", f"{base}/kart-su.svg?v=2"]


@pytest.mark.parametrize("version", [0, -1, True, "2", "2&x=1", None, 1.5])
def test_only_a_plain_number_becomes_part_of_the_address(version):
    assert addresses(version=version)[0].endswith("/yolda.svg")
