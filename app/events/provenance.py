from app.events.models import Provenance

def identify_provenance(origin:str) -> Provenance:
    if origin == "CK":
        return Provenance.CK
    elif origin == "Human":
        return Provenance.Human
    else:
        return Provenance.Other
