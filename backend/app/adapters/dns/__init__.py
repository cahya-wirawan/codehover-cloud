"""DNS lookups for custom domains (T25): the TXT record that proves control of a hostname, and whether
the hostname points at the operator's CUSTOM_DOMAIN_TARGET.

Only names the product builds are queried (`_codehover-challenge.<hostname>`, the hostname and the
target), never a URL a user supplies. Lookups use the system's recursive resolver with short timeouts and
run with no database transaction open. A lookup that cannot be answered raises `DnsUnavailable`, which
callers keep apart from a record that does not exist.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

LOOKUP_SECONDS = 5.0


class DnsUnavailable(Exception):
    """The resolver did not answer (timeout, SERVFAIL, no nameservers)."""


class Resolver(Protocol):
    async def txt(self, name: str) -> list[str]: ...
    async def cname(self, name: str) -> str | None: ...
    async def addresses(self, name: str) -> set[str]: ...


def _name(value: str) -> str:
    return value.rstrip(".").lower()


class SystemResolver:
    """dnspython's async resolver over the system configuration."""

    def __init__(self, timeout: float = LOOKUP_SECONDS) -> None:
        import dns.asyncresolver

        self._resolver = dns.asyncresolver.Resolver()
        self._resolver.lifetime = timeout
        self._resolver.timeout = timeout

    async def _query(self, name: str, kind: str) -> list[object]:
        import dns.exception
        import dns.resolver

        try:
            answer = await self._resolver.resolve(name, kind, raise_on_no_answer=False)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return []
        except (dns.resolver.NoNameservers, dns.exception.Timeout, dns.resolver.LifetimeTimeout) as error:
            raise DnsUnavailable(kind) from error
        except dns.exception.DNSException as error:
            raise DnsUnavailable(kind) from error
        if answer.rrset is None:
            return []
        return list(answer.rrset)

    async def txt(self, name: str) -> list[str]:
        values = []
        for record in await self._query(name, "TXT"):
            strings = getattr(record, "strings", ())
            values.append(b"".join(strings).decode("utf-8", "replace"))
        return values

    async def cname(self, name: str) -> str | None:
        for record in await self._query(name, "CNAME"):
            return _name(str(getattr(record, "target", "")))
        return None

    async def addresses(self, name: str) -> set[str]:
        found: set[str] = set()
        for kind in ("A", "AAAA"):
            found |= {str(getattr(r, "address", "")) for r in await self._query(name, kind)}
        return {a for a in found if a}


@dataclass
class FakeDns:
    """Recorded zone data for tests: names map to TXT values, a CNAME target and addresses. Names in
    `unavailable` raise `DnsUnavailable`."""

    txt_records: dict[str, list[str]] = field(default_factory=dict)
    cnames: dict[str, str] = field(default_factory=dict)
    a_records: dict[str, set[str]] = field(default_factory=dict)
    unavailable: set[str] = field(default_factory=set)
    queries: list[tuple[str, str]] = field(default_factory=list)

    def _check(self, name: str, kind: str) -> str:
        name = _name(name)
        self.queries.append((kind, name))
        if name in self.unavailable:
            raise DnsUnavailable(kind)
        return name

    async def txt(self, name: str) -> list[str]:
        return list(self.txt_records.get(self._check(name, "TXT"), []))

    async def cname(self, name: str) -> str | None:
        target = self.cnames.get(self._check(name, "CNAME"))
        return _name(target) if target else None

    async def addresses(self, name: str) -> set[str]:
        name = self._check(name, "A")
        target = self.cnames.get(name)
        return set(self.a_records.get(_name(target) if target else name, set()))
