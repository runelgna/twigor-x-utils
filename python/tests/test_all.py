import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

import twigor_x_utils as x
from twigor_x_utils.cli import main

SHARED = Path(__file__).resolve().parents[2] / "shared"


@pytest.mark.parametrize("v", json.loads((SHARED / "vectors.json").read_text("utf-8")), ids=lambda v: ascii(v["text"])[:30])
def test_same_as_twitter_text(v):
    t = v["text"]
    assert x.weighted_length(t) == v["length"]
    assert x.extract_urls(t) == v["urls"]
    assert x.extract_mentions(t) == v["mentions"]
    assert x.extract_hashtags(t) == v["hashtags"]


@pytest.mark.parametrize("v", json.loads((SHARED / "threads.json").read_text("utf-8")))
def test_threads(v):
    posts = x.split_thread(v["text"], **v["options"])
    assert posts == v["posts"]
    assert all(x.weighted_length(p) <= v["options"].get("limit", 280) for p in posts)


def test_dates():
    assert x.snowflake_to_datetime("1212092628029698048").isoformat(timespec="milliseconds") == "2019-12-31T19:26:16.771+00:00"
    assert x.snowflake_to_datetime(20) is None
    assert x.snowflake_to_datetime("abc") is None
    day = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert x.snowflake_to_datetime(x.datetime_to_snowflake(day)) == day
    with pytest.raises(ValueError):
        x.datetime_to_snowflake(datetime(2009, 1, 1))


def test_links():
    assert x.parse_post_url("https://twitter.com/jack/status/20?s=46") == ("20", "jack", "https://x.com/jack/status/20")
    assert x.parse_post_url("x.com/i/web/status/123/photo/1") == ("123", None, "https://x.com/i/status/123")
    assert x.parse_post_url("https://example.com/a/status/1") is None
    assert x.parse_post_url("https://notx.com/a/status/1") is None
    assert x.parse_username("https://x.com/jack/with_replies") == "jack"
    assert x.parse_username("x.com/home") is None
    assert x.intent_url("a & b", "https://x.y/?a=1", "@me", ["#one", "two"]) == (
        "https://x.com/intent/tweet?text=a%20%26%20b&url=https%3A%2F%2Fx.y%2F%3Fa%3D1&via=me&hashtags=one%2Ctwo")


def test_engagement():
    assert x.engagement_rate(likes=8, replies=2, impressions=1000) == pytest.approx(1)
    assert x.engagement_rate(likes=8, impressions=0) is None


def test_cli(capsys, tmp_path):
    f = tmp_path / "ids.txt"
    f.write_text("1212092628029698048\nhttps://x.com/a/status/1212092628029698048\n", "utf-8")
    assert main(["date", "-f", str(f), "--format", "csv"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "input,id,utc" and len(out) == 3 and out[1].endswith("2019-12-31T19:26:16.771Z")
    assert main(["date", "20"]) == 1
    assert main(["count", "a" * 281]) == 1
    assert main(["id", "2009-01-01"]) == 2
    assert main(["count", "-f", str(tmp_path / "missing")]) == 2


def test_cli_stdin():
    r = subprocess.run([sys.executable, "-m", "twigor_x_utils", "extract", "hashtags", "--unique"],
                       input="#a #b #a".encode(), capture_output=True, check=True)
    assert r.stdout.decode().split() == ["a", "b"]
