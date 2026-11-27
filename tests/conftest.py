import pytest_asyncio
import pytest
from views.setup_view import SetupCommandView
from views.remove_course_view import RemoveCourseView
import sqlite3
from utils.database_utils import DataBase
from cogs.schedule_commands import Schedule

conn = sqlite3.connect(":memory:")
dummy_database = DataBase(conn=conn)
dummy_database.insert_dummy_data()

@pytest_asyncio.fixture
async def setup_cog():
    return SetupCommandView(data_base=dummy_database)

@pytest_asyncio.fixture
async def remove_course_cog():
    return RemoveCourseView(data_base=dummy_database)

@pytest.fixture
def cog():
    return Schedule(bot=None, data_base=dummy_database)