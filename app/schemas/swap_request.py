from pydantic import BaseModel

class SwapRequest(BaseModel):
    msisdn: str
    request_city: str
    request_circle: str
    device_id: str
    request_source: str
