import datetime

class Evnt():
    def __init__(self, time:datetime.datetime, summary: str, location: str):
        self.time = time
        self.summary = summary
        self.location = location
        
    def get_time(self) -> datetime.datetime:
        return self.time

    def get_summary(self) -> str:
        return self.summary

    def get_location(self) -> str:
        return self.location