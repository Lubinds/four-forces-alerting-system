"""Redesign step 6: the brief's labels exist in English and Spanish, with the same placeholders."""

import re

import pytest

import brief

TABLES = {"TEMPLATES": brief.TEMPLATES, "HTML_LABELS": brief.HTML_LABELS}


def placeholders(text):
    return sorted(re.findall(r"\{(\w+)\}", text))


@pytest.mark.parametrize("name", TABLES)
def test_same_keys_and_placeholders(name):
    table = TABLES[name]
    assert set(table["es"]) == set(table["en"])
    for key, text in table["en"].items():
        # Spanish spells {Topic} in lower case; Spanish sentences don't capitalize the topic name.
        assert [p.lower() for p in placeholders(table["es"][key])] == [p.lower() for p in placeholders(text)], key
        assert table["es"][key].strip(), key


def test_every_topic_has_both_names():
    for topic, names in brief.TOPIC_LABELS.items():
        assert set(names) == {"en", "es"} and names["en"] != names["es"], topic


@pytest.mark.parametrize("name", TABLES)
def test_word_list(name):
    for key, text in TABLES[name]["en"].items():
        assert not re.search(r"\bboard\b", text, re.I), key
    for key, text in TABLES[name]["es"].items():
        assert "tablero" not in text.lower(), key
