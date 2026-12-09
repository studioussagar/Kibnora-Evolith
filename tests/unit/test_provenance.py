from app.events.provenance import identify_provenance
from app.events.models import Provenance

def test_ck_prov():
    origin = "CK"
    res = identify_provenance(origin)
    assert res == Provenance.CK

def test_human_prov():
    origin = "Human"
    res = identify_provenance(origin)
    assert res == Provenance.Human

def test_other_prov():
    origin = "Other"
    res = identify_provenance(origin)
    assert res == Provenance.Other

def test_none_prov():
    origin = None
    res = identify_provenance(origin)
    assert res == Provenance.Other

def test_random_prov():
    origin = "Random"
    res = identify_provenance(origin)
    assert res == Provenance.Other
