import pytest

from attendance_core import (
    AttendanceStore,
    FaceMatcher,
    ValidationError,
    cosine,
    parse_person_id,
    person_dir_name,
    validate_name_roll,
)


def test_parse_person_id():
    assert parse_person_id("Gaurav_12") == ("Gaurav", "12")
    assert parse_person_id("Akshay-2_123") == ("Akshay-2", "123")

@pytest.mark.parametrize("bad", ["../etc_1", "a/b_1", "NoUnderscore", "_12", "Name_", "a\\b_1", "X_../1"])
def test_parse_rejects_traversal_and_malformed(bad):
    with pytest.raises(ValidationError):
        parse_person_id(bad)

def test_validate_name_roll():
    assert validate_name_roll(" Gaurav ", "12") == ("Gaurav", "12")
    assert person_dir_name("Gaurav", "12") == "Gaurav_12"
    with pytest.raises(ValidationError): validate_name_roll("../evil", "1")

def test_store_idempotent_per_roll(tmp_path):
    st = AttendanceStore(tmp_path)
    assert st.mark("Gaurav_12") is True
    assert st.mark("Gaurav_12") is False  # duplicate same day ignored
    assert st.mark("Akshay_89") is True
    recs = st.records()
    assert [(r.name, r.roll) for r in recs] == [("Gaurav", "12"), ("Akshay", "89")]

def test_store_rejects_bad_id(tmp_path):
    with pytest.raises(ValidationError):
        AttendanceStore(tmp_path).mark("../../etc_1")

def test_matcher_nearest_centroid_and_threshold():
    m = FaceMatcher.from_samples({"A_1": [[1.0, 0.0], [0.9, 0.1]], "B_2": [[0.0, 1.0], [0.1, 0.9]]})
    assert m.identify([0.95, 0.05])[0] == "A_1"
    assert m.identify([0.05, 0.95])[0] == "B_2"
    assert m.identify([-1.0, -1.0]) is None  # below threshold -> unknown

def test_matcher_empty_and_cosine():
    assert FaceMatcher().identify([1.0, 2.0]) is None
    assert cosine([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
