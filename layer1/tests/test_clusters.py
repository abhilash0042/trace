from layer1.identity.clusters import assign_clusters
from layer1.normalize import parse_dob


def _profile(dob=None, suffix=None, hash_=None):
    return {"dob": dob, "suffix": suffix, "hash": hash_}


def test_same_hash_merges_when_birth_dates_agree():
    profiles = {
        "A": _profile(dob="1990-01-01", hash_="h1"),
        "B": _profile(dob="1990-01-01", hash_="h1"),
    }
    anchors, refused = assign_clusters([("A", "B", "national_id_hash")], profiles)
    assert refused == []
    assert anchors["A"] == anchors["B"] == "A"


def test_conflicting_birth_dates_stay_apart():
    profiles = {
        "A": _profile(dob="1990-01-01", hash_="h1"),
        "B": _profile(dob="1991-01-01", hash_="h1"),
    }
    anchors, refused = assign_clusters([("A", "B", "national_id_hash")], profiles)
    assert refused == [("A", "B", "national_id_hash")]
    assert anchors["A"] == "A"
    assert anchors["B"] == "B"


def test_jr_and_sr_are_not_merged():
    profiles = {
        "A": _profile(dob="1990-01-01", suffix="JR"),
        "B": _profile(dob="1990-01-01", suffix="Sr."),
    }
    _anchors, refused = assign_clusters([("A", "B", "crm_duplicate_hint")], profiles)
    assert refused == [("A", "B", "crm_duplicate_hint")]


def test_ambiguous_dob_is_not_a_parsed_date():
    assert parse_dob("07-02-1990") == (None, True)
    assert parse_dob("1987/04/02") == ("1987-04-02", False)
    assert parse_dob("19870402") == ("1987-04-02", False)
    assert parse_dob("31/03/1987") == ("1987-03-31", False)
