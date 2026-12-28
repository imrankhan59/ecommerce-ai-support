"""HTTP client for communicating with the backend."""

import httpx

from frontend.config import settings


class APIClient:

    async def request(
        self,
        method: str,
        path: str,
        token: str | None = None,
        payload: dict | None = None,
    ) -> dict:

        headers = {}

        if token:
            headers["Authorization"] = f"Bearer {token}"

        async with httpx.AsyncClient(
            base_url=settings.backend_api_url,
            timeout=settings.api_timeout,
        ) as client:

            response = await client.request(
                method=method,
                url=path,
                headers=headers,
                json=payload,
            )

            response.raise_for_status()

            return response.json()

    async def login(
        self,
        email: str,
        password: str,
    ) -> dict:

        return await self.request(
            method="POST",
            path="/auth/login",
            payload={
                "email": email,
                "password": password,
            },
        )

    async def get_history(self, token: str) -> dict:

        return await self.request(
            method="GET",
            path="/chat/history",
            token=token,
        )

    async def send_message(
        self,
        token: str,
        message: str,
    ) -> dict:

        return await self.request(
            method="POST",
            path="/chat/messages",
            token=token,
            payload={"message": message},
        )


api_client = APIClient()