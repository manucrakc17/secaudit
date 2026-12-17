import hashlib
import hmac
from typing import Protocol

import dns.asyncresolver
import dns.exception
import httpx

from app.models.domain import Domain
from app.models.verification import (
    VerificationChallengeResponse,
    VerificationCheckResponse,
    VerificationMethod,
)


class DnsTxtResolver(Protocol):
    async def resolve_txt(self, host: str) -> list[str]: ...


class HttpTextFetcher(Protocol):
    async def fetch_text(self, url: str) -> str | None: ...


class DnspythonTxtResolver:
    async def resolve_txt(self, host: str) -> list[str]:
        resolver = dns.asyncresolver.Resolver()
        resolver.lifetime = 5.0
        try:
            answers = await resolver.resolve(host, "TXT")
        except dns.exception.DNSException:
            return []

        records: list[str] = []
        for rdata in answers:
            text = b"".join(rdata.strings).decode("utf-8", errors="ignore")
            records.append(text.strip())
        return records


class HttpxTextFetcher:
    async def fetch_text(self, url: str) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=5.0, follow_redirects=False) as client:
                response = await client.get(url)
        except httpx.HTTPError:
            return None

        if response.status_code != 200:
            return None
        return response.text.strip()


class VerificationService:
    def __init__(
        self,
        secret: str,
        dns_resolver: DnsTxtResolver | None = None,
        http_fetcher: HttpTextFetcher | None = None,
    ) -> None:
        self._secret = secret
        self._dns_resolver: DnsTxtResolver = dns_resolver or DnspythonTxtResolver()
        self._http_fetcher: HttpTextFetcher = http_fetcher or HttpxTextFetcher()
        self._verified_domains: set[str] = set()

    def generate_token(self, domain: Domain) -> str:
        return hmac.new(
            self._secret.encode("utf-8"),
            domain.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def create_challenge(self, domain: Domain) -> VerificationChallengeResponse:
        token = self.generate_token(domain)
        expected = f"secaudit-verification={token}"
        return VerificationChallengeResponse(
            domain=domain,
            token=token,
            txt_host=f"_secaudit.{domain}",
            txt_value=expected,
            well_known_url=f"https://{domain}/.well-known/secaudit-verification.txt",
            well_known_content=expected,
        )

    def is_verified(self, domain: Domain) -> bool:
        return domain in self._verified_domains

    def mark_verified(self, domain: Domain) -> None:
        self._verified_domains.add(domain)

    async def check_verification(
        self,
        domain: Domain,
        method: VerificationMethod | None = None,
    ) -> VerificationCheckResponse:
        expected = f"secaudit-verification={self.generate_token(domain)}"
        methods = (
            [method]
            if method is not None
            else [VerificationMethod.DNS_TXT, VerificationMethod.WELL_KNOWN]
        )

        for current_method in methods:
            if current_method is VerificationMethod.DNS_TXT:
                records = await self._dns_resolver.resolve_txt(f"_secaudit.{domain}")
                if any(hmac.compare_digest(record.strip(), expected) for record in records):
                    self.mark_verified(domain)
                    return VerificationCheckResponse(
                        domain=domain,
                        verified=True,
                        method=VerificationMethod.DNS_TXT,
                        detail="Dominio verificado correctamente mediante registro DNS TXT.",
                    )

            if current_method is VerificationMethod.WELL_KNOWN:
                url = f"https://{domain}/.well-known/secaudit-verification.txt"
                content = await self._http_fetcher.fetch_text(url)
                if content is not None and hmac.compare_digest(content.strip(), expected):
                    self.mark_verified(domain)
                    return VerificationCheckResponse(
                        domain=domain,
                        verified=True,
                        method=VerificationMethod.WELL_KNOWN,
                        detail="Dominio verificado correctamente mediante archivo /.well-known.",
                    )

        return VerificationCheckResponse(
            domain=domain,
            verified=False,
            method=method,
            detail="No se encontró el token de verificación esperado para este dominio.",
        )
