import pytest
import asyncio
import sqlite3
import datetime as dt
from discord import Embed
from utils.database_utils import DataBase

from views.setup_view import SetupCommandView
from views.remove_course_view import RemoveCourseView
from cogs.schedule_commands import Schedule


def test_get_my_courses(cog):
    name = "user_test Name"
    user_id = 1001
    embed = cog.get_courses_embed(user_name=name, user_id= user_id)

    assert embed.title == "user_test Name courses:"
    for field in embed.fields:
        assert field.name in ["Algo I", "LA II"]
    assert "14:00" in embed.fields[0].value

def test_get_my_courses_from_user_with_no_courses(cog):
    name = "user_test Name"
    user_id = 1003
    embed = cog.get_courses_embed(user_name=name, user_id= user_id)

    assert embed.title == "user_test Name courses:"
    for field in embed.fields:
        assert field.name == "You currently are not enlisted in any course!"

def test_my_date(cog):
    # date: 09.05.2025 for matching schedule
    date = dt.datetime(2025,5,9).date()
    user_id = 1001

    embed = cog.my_date(user_id=user_id, date=date)

    assert embed.title == "Your schedule for Fri, 09.05.25"
    for field in embed.fields:
        assert field.name in ["0187000 - Lineare Algebra 2  für die Fachrichtung Informatik (V), Kühnlein, MATH", "0187100 - Übungen zu 0187000 (Lineare Algebra 2 für die Fachrichtung Informatik) (Ü), Kühnlein, MATH"]
        assert field.value in ["um 08:00\n 10.21 Gottlieb-Daimler-Hörsaal", "um 14:00\n 11.40 Johann-Gottfried-Tulla-Hörsaal"] 
    assert "08:00" in embed.fields[0].value
    assert "14:00" in embed.fields[1].value

def test_my_date_user_with_no_course(cog):
    # date: 09.05.2025 for matching schedule
    date = dt.datetime(2025,5,9).date()
    user_id = 1003

    embed = cog.my_date(user_id=user_id, date=date)

    assert embed.title == "Your schedule for Fri, 09.05.25"
    assert embed.fields[0].name == "Looks like there is nothing for Fri, 09.05.25"


def test_remove_course_embed(cog):
    user_id = 1001
    embed = cog.remove_course_embed(user_id=user_id)

    assert "LA II" in embed.fields[3].value

def test_remove_course_embed_user_with_no_course(cog):
    user_id = 1003
    embed = cog.remove_course_embed(user_id=user_id)

    assert "not enlisted" in embed.fields[2].value


# buttons

@pytest.mark.asyncio
async def test_add_course_to_user(setup_cog: SetupCommandView):
    user_id = 1001
    name = "user_test Name"

    embed = setup_cog.button_embed(label="HM", user_id=user_id, user_name=name)

    assert "Successfully" in embed.fields[0].name
    assert "HM" in embed.fields[0].name

@pytest.mark.asyncio
async def test_add_repeated_course_to_user(setup_cog: SetupCommandView):
    user_id = 1001
    name = "user_test Name"

    embed = setup_cog.button_embed(label="HM", user_id=user_id, user_name=name)

    assert "already" in embed.fields[0].name
    assert "HM" in embed.fields[0].name


@pytest.mark.asyncio
async def test_add_course_to_new_user(setup_cog: SetupCommandView):
    user_id = 1004
    name = "user_test Name"

    embed = setup_cog.button_embed(label="HM", user_id=user_id, user_name=name)

    assert "Added" in embed.fields[0].name
    assert "user_test Name" in embed.fields[0].name
    assert setup_cog.data_base.is_user_in_course(user_id=user_id, course_id=186800)

@pytest.mark.asyncio
async def test_remove_course(remove_course_cog: RemoveCourseView):
    
    user_id = 1004
    name = "user_test Name"
    embed = remove_course_cog.button_embed(label="HM", user_id=user_id, user_name=name)

    assert "Successfully" in embed.fields[0].name
    assert "HM" in embed.fields[0].name


@pytest.mark.asyncio
async def test_remove_course_with_not_course(remove_course_cog: RemoveCourseView):
    user_id = 1004
    name = "user_test Name"

    embed = remove_course_cog.button_embed(label="HM", user_id=user_id, user_name=name)

    assert "not registered" in embed.fields[0].name
    assert "HM" in embed.fields[0].name
    
def test_change_new_day_delay(cog: Schedule):
    user_id = 1001
    new_delay = 4

    embed = cog.my_new_day_embed(user_id=user_id, new_day_delay=new_delay)

    assert "0" in embed.fields[0].name
    assert "4" in embed.fields[0].name

def test_change_new_day_delay_to_invalid_value(cog: Schedule):
    user_id = 1001
    new_delay = 24

    embed = cog.my_new_day_embed(user_id=user_id, new_day_delay=new_delay)

    assert "invalid delay" in embed.fields[0].name

def test_changed_new_day_delay(cog:Schedule):
    user_id = 1001
    date = dt.datetime(2025,5,10,3,20)
    ajusted_time = cog.calculate_ajusted_time(time=date, user_id=user_id, command_delay=0)

    assert ajusted_time == dt.datetime(2025,5,9,3,20).date()
