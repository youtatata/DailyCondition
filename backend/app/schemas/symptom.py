from pydantic import BaseModel, ConfigDict


class SymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    sort_order: int
    requires_note: bool


class SymptomListOut(BaseModel):
    items: list[SymptomOut]
