"""Disposable review probe: corrected patterns, never imported."""

def collect(items=None):
    return [] if items is None else items

mapping = {'key': 2}

def example():
    try:
        return 0
    finally:
        pass
