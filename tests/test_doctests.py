"""Run the examples written in module docstrings, so the docs can't drift from the code."""

import doctest

from who_gives_orders import paths, provenance, refs


def load_tests(loader, tests, ignore):
    for module in (provenance, paths, refs):
        tests.addTests(doctest.DocTestSuite(module))
    return tests
