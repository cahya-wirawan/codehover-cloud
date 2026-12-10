"""Custom domain names and DNS checks (T25), without a database."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.adapters.dns import FakeDns
from app.core.errors import ApiError
from app.modules.projects import domains
from tests.conftest import make_settings

TARGET = "sites.codehover.test"
SETTINGS = make_settings(public_origin="https://app.codehover.test", custom_domain_target=TARGET)


def test_target_setting_is_a_dns_name_and_blank_is_off() -> None:
    assert make_settings(custom_domain_target="").custom_domain_target is None
    assert (
        make_settings(custom_domain_target="Sites.Example.COM.").custom_domain_target == "sites.example.com"
    )
    for bad in ("https://sites.example.com", "sites example.com", "-x.example.com"):
        with pytest.raises(ValidationError):
            make_settings(custom_domain_target=bad)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("docs.example.org", "docs.example.org"),
        ("  Docs.Example.ORG. ", "docs.example.org"),
        ("dokumentation.bücher.example", "dokumentation.xn--bcher-kva.example"),
        ("a.b.c.example.co.uk", "a.b.c.example.co.uk"),
    ],
)
def test_hostnames_are_normalized(raw: str, expected: str) -> None:
    assert domains.normalize(raw, SETTINGS) == expected


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ("example.org", "INVALID_DOMAIN"),  # a top-level domain cannot carry a CNAME
        ("docs.example", "INVALID_DOMAIN"),
        ("10.0.0.1", "INVALID_DOMAIN"),
        ("docs.example.org/path", "INVALID_DOMAIN"),
        ("docs_x.example.org", "INVALID_DOMAIN"),
        ("*.example.org", "INVALID_DOMAIN"),
        ("app.codehover.test", "DOMAIN_NOT_ALLOWED"),
        ("x.app.codehover.test", "DOMAIN_NOT_ALLOWED"),
        ("evil.sites.codehover.test", "DOMAIN_NOT_ALLOWED"),
    ],
)
def test_hostnames_are_refused(raw: str, code: str) -> None:
    with pytest.raises(ApiError) as caught:
        domains.normalize(raw, SETTINGS)
    assert caught.value.code == code


async def test_records_are_checked_txt_first_then_cname_or_flattened_addresses() -> None:
    host, token = "docs.example.org", "t" * 32
    dns = FakeDns(a_records={TARGET: {"192.0.2.10", "192.0.2.11"}})
    assert await domains.check_records(dns, host, token, TARGET) == "txt_missing"
    dns.txt_records[f"_codehover-challenge.{host}"] = [f"codehover-verify={token} "]
    assert await domains.check_records(dns, host, token, TARGET) == "target_missing"
    dns.a_records[host] = {"192.0.2.10", "198.51.100.1"}  # partly elsewhere
    assert await domains.check_records(dns, host, token, TARGET) == "target_missing"
    dns.a_records[host] = {"192.0.2.11"}  # flattened by the DNS host
    assert await domains.check_records(dns, host, token, TARGET) is None
    del dns.a_records[host]
    dns.cnames[host] = "SITES.codehover.test."
    assert await domains.check_records(dns, host, token, TARGET) is None
    dns.unavailable.add(host)
    assert await domains.check_records(dns, host, token, TARGET) == "dns_unavailable"
    # Only names the product builds are queried.
    assert {name for _kind, name in dns.queries} <= {host, f"_codehover-challenge.{host}", TARGET}
