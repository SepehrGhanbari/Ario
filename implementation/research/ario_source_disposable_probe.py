"""Disposable review probe: deliberately risky Python patterns, never imported."""

def collect(items=[]):
    return items

mapping = {'key': 1, 'key': 2}

def example():
    try:
        raise ValueError('probe')
    finally:
        return 0
