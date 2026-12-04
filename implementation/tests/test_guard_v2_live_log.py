import pytest
from research import guard_v2_live_log as live

HEAD, BASE, CHECKOUT = "a"*40, "b"*40, "c"*40

def sample():
    lines = [
        "[command]/usr/bin/git fetch --depth=1 origin +" + CHECKOUT + ":refs/remotes/pull/7/merge",
        "HEAD is now at ccccccc Merge " + HEAD + " into " + BASE,
        "[command]/usr/bin/git log -1 --format=%H", CHECKOUT,
        live.COMMAND, "2938 passed, 7 skipped, 2 xfailed, 2 warnings, 390 subtests passed in 35.74s",
    ]
    return ("\n".join("2026-11-28T21:52:05.123Z " + x for x in lines) + "\n").encode()

def test_consistent():
    out = live.observe(lambda _: sample(), 1, 7, HEAD, BASE)
    assert out["status"] == "SAMPLED_LOG_TEXT_CONSISTENT"
    assert out["reported_passed"] == 2938
    assert out["merge_authorized"] is False

def test_changed():
    it = iter([sample(), sample() + b"x"])
    assert live.observe(lambda _: next(it), 1, 7, HEAD, BASE)["status"] == "SAMPLED_LOG_BYTES_DIFFER"

def test_wrong_base():
    assert live.observe(lambda _: sample(), 1, 7, HEAD, "d"*40)["status"] == "UNKNOWN"

def test_unavailable():
    def unavailable(_):
        raise OSError()
    assert live.observe(unavailable, 1, 7, HEAD, BASE)["status"] == "UNKNOWN"

@pytest.mark.parametrize("url", ["http://x.blob.core.windows.net/a", "https://x.blob.core.windows.net.evil.com/a", "https://user@x.blob.core.windows.net/a", "https://x.blob.core.windows.net:123/a"])
def test_bad_redirect(url):
    with pytest.raises(ValueError):
        live.storage_url(url)

def test_good_redirect():
    assert live.storage_url("https://x.blob.core.windows.net/a?sig=abc").startswith("https://")
