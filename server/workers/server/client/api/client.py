from dataclasses import dataclass
import httpx


@dataclass
class MngErpClient:
    base_url: str
    token: str | None = None
    timeout: float = 15.0

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def health(self) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
            res = client.get("/health", headers=self._headers())
            res.raise_for_status()
            return res.json()

    def post_journal(self, payload: dict) -> dict:
        with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
            res = client.post("/api/v1/finance/journals", json=payload, headers=self._headers())
            res.raise_for_status()
            return res.json()
