from pydantic import BaseModel


class RegisterCustomerRequest(BaseModel):
    email: str
    name: str
    surname: str
    district: str
    street: str
class CustomerResponse(BaseModel):
    email: str
    name: str
    surname: str
    district: str
    street: str
