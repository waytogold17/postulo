"""Offer sources. Each source exposes NAME, LABEL and fetch(config, secrets) -> list[Offer]."""

from . import francetravail, jobspy_indeed, lba

ALL = {m.NAME: m for m in (lba, francetravail, jobspy_indeed)}
