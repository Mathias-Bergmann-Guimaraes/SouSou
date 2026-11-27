import pytest
from utils.icsUtils import ICSUtils
from datetime import datetime

class TestICSUtils():
    file_path = "courses/mint.ics"
    ics_utils = ICSUtils(file_path)

    def test_get_event_by_date(self):
       # expected_resoult = [datetime(2025,)]
        assert self.ics_utils.get_event_by_date(datetime(2025, 5, 6,0,0).date()).__len__() == 2

    def test_get_event_by_date_no_result(self):
        assert self.ics_utils.get_event_by_date(datetime(2025, 5, 4,0,0).date()).__len__() == 0

    def test_get_schedule(self):
        assert "14:00" in "".join(self.ics_utils.get_schedule())

