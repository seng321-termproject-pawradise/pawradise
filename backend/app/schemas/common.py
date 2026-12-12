from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,   # full_name <-> fullName
        populate_by_name=True,      # Python tarafında full_name ile de oluşturulabilsin
        from_attributes=True,       # SQLAlchemy nesnesinden doğrudan okuyabilsin
    )


class ErrorResponse(BaseModel):
    status: int
    error: str
    message: str