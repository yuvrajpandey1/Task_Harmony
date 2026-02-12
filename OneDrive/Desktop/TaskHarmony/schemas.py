from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ShipmentExtraction(BaseModel):
    id: str = Field(description="Email identifier")
    product_line: Optional[str] = Field(
        default=None,
        description="Product line: pl_sea_import_lcl or pl_sea_export_lcl"
    )
    origin_port_code: Optional[str] = Field(
        default=None,
        description="5-letter UN/LOCODE for origin port"
    )
    origin_port_name: Optional[str] = Field(
        default=None,
        description="Canonical port name for origin"
    )
    destination_port_code: Optional[str] = Field(
        default=None,
        description="5-letter UN/LOCODE for destination port"
    )
    destination_port_name: Optional[str] = Field(
        default=None,
        description="Canonical port name for destination"
    )
    incoterm: Optional[str] = Field(
        default=None,
        description="Incoterm: FOB, CIF, CFR, EXW, DDP, DAP, FCA, CPT, CIP, DPU"
    )
    cargo_weight_kg: Optional[float] = Field(
        default=None,
        description="Cargo weight in kilograms"
    )
    cargo_cbm: Optional[float] = Field(
        default=None,
        description="Cargo volume in cubic meters"
    )
    is_dangerous: bool = Field(
        default=False,
        description="Whether shipment contains dangerous goods"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "EMAIL_001",
                "product_line": "pl_sea_import_lcl",
                "origin_port_code": "HKHKG",
                "origin_port_name": "Hong Kong",
                "destination_port_code": "INMAA",
                "destination_port_name": "Chennai",
                "incoterm": "FOB",
                "cargo_weight_kg": None,
                "cargo_cbm": 5.0,
                "is_dangerous": False
            }
        }
    )


class PortReference(BaseModel):
    code: str = Field(description="UN/LOCODE")
    name: str = Field(description="Port name")
