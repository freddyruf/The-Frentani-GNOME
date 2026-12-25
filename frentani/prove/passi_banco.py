"""Apre File e guarda in che ambiente gira."""
import os


def prova(_app, b):
    yield 1
    b.esito['ambiente'] = dict(os.environ)


def eterna(_app, _b):
    yield 90
