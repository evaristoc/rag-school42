from typing import Dict, Any, Optional
from fake_httpclient_response import FakeHttpResponse


class FakeHttpClient:
    def __init__(
        self, 
        status_code: int = 200, 
        payload: Optional[Dict[str, Any]] = None,
        exception_to_raise: Optional[Exception] = None
    ) -> None:
        self.status_code = status_code
        self.payload = payload or {"response": "mocked model generation"}
        self.exception_to_raise = exception_to_raise
        self.last_url: Optional[str] = None
        self.last_json: Optional[Dict[str, Any]] = None

    def post(
        self, 
        url: str, 
        json_data: Dict[str, Any], 
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None
    ) -> FakeHttpResponse:
        if self.exception_to_raise:
            raise self.exception_to_raise
        
        self.last_url = url
        self.last_json = json_data
        return FakeHttpResponse(self.status_code, self.payload)
