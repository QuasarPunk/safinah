from typing import Literal

from fastapi import HTTPException
from pydantic import Field, TypeAdapter, ValidationError, model_validator

from app.models import Category
from app.repositories.inventory import get
from app.schemas import Input, Text


class Attribute(Input):
    label: Text
    type: Literal["text", "integer", "decimal", "boolean", "select", "list"] = "text"
    unit: Text | None = None
    description: Text | None = None
    values: list[Text] = Field(default_factory=list)
    required: bool = False

    @model_validator(mode="after")
    def choices(self):
        if self.type == "select" and not self.values:
            raise ValueError("Faltan las opciones")
        return self


def field(label, kind="text", unit=None, **kwargs):
    return Attribute(label=label, type=kind, unit=unit, **kwargs).model_dump()


capacity = field("Capacidad", "integer", "GB")
templates = {
    "computadoras": {
        "cpu": field("Procesador"),
        "ram": field("Memoria", "integer", "GB"),
        "os": field("Sistema operativo"),
    },
    "procesadores": {"cores": field("Núcleos", "integer"), "socket": field("Zócalo")},
    "memorias-ram": {
        "capacity": capacity,
        "speed": field("Velocidad", "integer", "MT/s"),
    },
    "almacenamiento": {"capacity": capacity, "interface": field("Interfaz")},
    "sbc": {"soc": field("SoC"), "wifi": field("Wi-Fi", "boolean")},
    "dispositivos-moviles": {"os": field("Sistema operativo"), "storage": capacity},
    "impresoras-3d": {
        "technology": field(
            "Tecnología", "select", values=["FDM", "SLA", "SLS", "Otra"]
        ),
        "nozzle": field("Boquilla", "decimal", "mm"),
    },
    "filamentos": {
        "material": field("Material"),
        "diameter": field("Diámetro", "decimal", "mm"),
    },
    "resistencias": {
        "resistance": field("Resistencia", "decimal", "Ω"),
        "tolerance": field("Tolerancia", "decimal", "%"),
    },
    "microcontroladores": {
        "architecture": field("Arquitectura"),
        "pins": field("Pines", "integer"),
    },
    "sensores": {
        "variable": field("Magnitud"),
        "interfaces": field("Interfaces", "list"),
    },
    "actuadores": {"voltage": field("Tensión", "decimal", "V"), "type": field("Tipo")},
    "fuentes-de-alimentacion": {
        "power": field("Potencia", "decimal", "W"),
        "voltage": field("Salida", "decimal", "V"),
    },
    "herramientas-electronicas": {
        "functions": field("Funciones", "list"),
        "precision": field("Precisión"),
    },
}


def definitions(schema):
    try:
        return TypeAdapter(dict[Text, Attribute]).validate_python(schema or {})
    except ValidationError as exc:
        raise HTTPException(
            422, "Definición de atributo inválida. Revisá tipos y opciones"
        ) from exc


def check_specs(db, data, previous=None):
    category = get(db, Category, data.category_id)
    validate_specs(category, data, previous)


def validate_specs(category, data, previous=None):
    schema = category.attribute_schema
    if schema is None:
        schema = templates.get(category.slug)
    for key, a in definitions(schema).items():
        if (
            previous is not None
            and key in previous
            and key in data.specifications
            and type(previous[key]) is type(data.specifications[key])
            and previous[key] == data.specifications[key]
        ):
            continue
        v = data.specifications.get(key)
        if v is None or v == "":
            if a.required:
                raise HTTPException(422, "Falta " + a.label)
            continue
        if type(v) not in {
            "text": (str,),
            "integer": (int,),
            "decimal": (int, float),
            "boolean": (bool,),
            "select": (str,),
            "list": (list,),
        }[a.type] or (
            a.values
            and any(str(x) not in a.values for x in (v if type(v) is list else [v]))
        ):
            raise HTTPException(422, "Valor inválido para " + a.label)
