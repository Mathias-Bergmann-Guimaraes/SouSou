class Course():
    '''
    A course object to represent one tuple of the course table
    '''
    def __init__(self, row):#course_id: int, name: str, ics_file_path: str):
        self.course_id = row[0] # course_id
        self.name = row[1] #name
        self.ics_file_path = row[2] #ics_file_path
    
    def get_course_id(self) -> int:
        '''
        returns course id
        '''
        return self.course_id
    
    def get_course_name(self) -> str:
        '''
        returns course name
        '''
        return self.name
    
    def get_ics_file_path(self) -> str:
        '''
        returns course ics file path 
        '''
        return self.ics_file_path