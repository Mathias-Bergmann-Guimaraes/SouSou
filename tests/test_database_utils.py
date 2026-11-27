import pytest
import sqlite3
from utils.database_utils import DataBase

conn = sqlite3.connect(":memory:")
dummy_database = DataBase(conn=conn)
dummy_database.insert_dummy_data()

def test_get_all_courses_from_user_wit_no_courses():
    # no courses
    assert dummy_database.get_all_courses_from_user(1000) == []

def test_get_all_courses_from_user():
    # right courses
    coures_from_1001 = [1111, 3333]
    assert dummy_database.get_all_courses_from_user(1001) == coures_from_1001

def test_get_all_courses_from_invalid_user():
    # invalid user_id
    assert dummy_database.get_all_courses_from_user(0000) == []

def test_user_exsists_true():
    assert dummy_database.user_exists(1001)

def test_user_exsists_false():
    assert not dummy_database.user_exists(6969)

def test_course_by_valid_id():
    assert dummy_database.get_course_by_id(1111).get_course_id() == 1111

def test_course_by_invalid_id():
    with pytest.raises(TypeError):
        dummy_database.get_course_by_id(6969).get_course_id()

def test_add_course():
    assert dummy_database.insert_data_to_course(6969, "test Course", "test").get_course_id() == 6969

def test_add_course_twice():
    with pytest.raises(sqlite3.IntegrityError):
        dummy_database.insert_data_to_course(6969, "test Course", "test")

def test_add_user_to_course():
    coures_from_1002 = [1111, 2222, 3333, 6969]
    dummy_database.insert_data_to_course_user(6969, 1002).get_course_id()
    assert dummy_database.get_all_courses_from_user(1002) == coures_from_1002

def test_add_user_to_course_twice():
    with pytest.raises(sqlite3.IntegrityError):
        dummy_database.insert_data_to_course_user(6969, 1002)

def test_is_user_in_course():
    user_id = 1001
    course_id = 1111
    assert dummy_database.is_user_in_course(user_id=user_id, course_id=course_id)

def test_is_user_in_course_not_in_course():
    user_id = 1001
    course_id = 2222
    assert not dummy_database.is_user_in_course(user_id=user_id, course_id=course_id)

def test_remove_user_from_course():
    user_id = 1002
    course_id = 6969
    dummy_database.delete_user_from_course(course_id=course_id, user_id=user_id)
    assert not dummy_database.is_user_in_course(user_id=user_id, course_id=course_id)

def test_get_user_info():
    user_id = 1001
    user = dummy_database.get_user_by_id(user_id=user_id)
    assert user.get_new_day_delay() == 0
    assert user.get_user_id() == 1001 

def test_change_user_new_day_delay():
    user_id = 1001
    user = dummy_database.change_user_new_day_delay(user_id=user_id, new_day_delay=4)
    assert user.get_new_day_delay() == 4
    
def test_change_user_new_day_delay_to_invalid_value():
    user_id = 1001
    with pytest.raises(ValueError):
        dummy_database.change_user_new_day_delay(user_id=user_id, new_day_delay=24)
    with pytest.raises(ValueError):
        dummy_database.change_user_new_day_delay(user_id=user_id, new_day_delay=-4)
    