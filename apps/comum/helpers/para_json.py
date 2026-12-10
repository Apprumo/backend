from datetime import date
from decimal import Decimal
from uuid import UUID


def para_json(valor):
    """Decimal e UUID viram texto; data vira ISO. O cliente nunca recebe float."""
    if isinstance(valor, dict):
        return {chave: para_json(item) for chave, item in valor.items()}
    if isinstance(valor, list | tuple):
        return [para_json(item) for item in valor]
    if isinstance(valor, Decimal | UUID):
        return str(valor)
    if isinstance(valor, date):
        return valor.isoformat()
    return valor
