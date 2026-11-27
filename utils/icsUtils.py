import icalendar 
from pathlib import Path
import recurring_ical_events

class ICSUtils:
    """small utility class to facilitate the parsing of ics recurring files
    """
    def __init__(self, filePath: str):
        self.filePath = Path(__file__).parent.parent / filePath
        self.calendar = self._load_calendar()
        
    def _load_calendar(self) -> icalendar.Calendar:
        """opens given file/Path and extracts calandar from it

        Returns:
            icalendar.Calendar: Calendar
        """
        with self.filePath.open("rb") as file:
            return icalendar.Calendar.from_ical(file.read())
        
    def get_event_by_date(self, date):
        """gets all events for given day from the calendar

        Args:
            date (_Date): date where events should be

        Returns:
            List: all events in given date
        """
        events_in_range = recurring_ical_events.of(self.calendar).at(date)
        return events_in_range
    
    def get_schedule(self):
        events_in_range = recurring_ical_events.of(self.calendar).between(2024,2026)
        
        # sorts events my weekday
        events_in_range.sort(key=lambda x: x.get("dtstart").dt.weekday())

        unique_dtstart = []
        for event in events_in_range:
            unique_dtstart_time = event.get("dtstart").dt.strftime("%a - %H:%M")
            unique_dtstart_location = event.get("location")
            unique_dtstart.append(f"{unique_dtstart_time}  ({unique_dtstart_location})")
        # removes all duplicate events
        unique_dtstart = list(dict.fromkeys(unique_dtstart))
        return unique_dtstart
                
        