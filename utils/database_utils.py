import sqlite3
from database.course import Course
from database.user import User

class DataBase():
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.cursor = conn.cursor()
        self.create_database_tables()


    def create_database_tables(self):
        """Creats database if it doesnt already exsits

        - user
            - user_id
        - course
            - course_id
            - name
            - ics_file_path
        - course_user
            - course_id
            - user_id
        """

        # Creates tables if it doesn't exist
        # user
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS user (
                user_id INTEGER PRIMARY KEY,
                new_day_delay INTEGER DEFAULT 0
            )
        ''')

        # course
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS course (
                course_id INTEGER PRIMARY KEY,
                name TEXT,
                ics_file_name TEXT
            )
        ''')
        # course user 
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS course_user (
                course_id INTEGER,
                user_id INTEGER,
                PRIMARY KEY (course_id, user_id),
                FOREIGN KEY (course_id) REFERENCES course(course_id),
                FOREIGN KEY (user_id) REFERENCES user(user_id)
            )

        ''')

        # TODO: assignments

        # TODO room

        # saves changes
        self.conn.commit()


    def insert_dummy_data(self):
        # user
        self.insert_data_to_user(user_id=1001)
        self.insert_data_to_user(user_id=1002)
        self.insert_data_to_user(user_id=1000)


        # course
        self.insert_data_to_course(course_id=1111, name="Algo I", ics_file_name="Algorithmen_I")
        self.insert_data_to_course(course_id=2222, name="Mint", ics_file_name="mint")
        self.insert_data_to_course(course_id=3333, name="LA II", ics_file_name="Lineare_Algebra_II")
        self.insert_data_to_course(course_id=186800, name="HM", ics_file_name="Hoehere_Mathematik_II")

        # course_user
        self.insert_data_to_course_user(course_id=1111, user_id=1001)
        self.insert_data_to_course_user(course_id=3333, user_id=1001)
        self.insert_data_to_course_user(course_id=1111, user_id=1002)
        self.insert_data_to_course_user(course_id=2222, user_id=1002)
        self.insert_data_to_course_user(course_id=3333, user_id=1002)

    def insert_data_to_user(self, user_id: int):
        """inserts data to user table

        Args:
            user_id (int): data to be insereted
        """
        self.cursor.execute("INSERT INTO user (user_id) VALUES(?)", (user_id,))
        self.conn.commit()
        
    def insert_data_to_course(self, course_id: int, name: str, ics_file_name: str):
        """inserts data to course table 

        Args:
            course_id (int): course id
            name (str): course name
            ics_filename (_type_): ics file name
        """
        self.cursor.execute("INSERT INTO course (course_id, name, ics_file_name) VALUES(?,?,?)", (course_id, name, ics_file_name))
        self.conn.commit()
        return self.get_course_by_id(course_id=course_id)

    def insert_data_to_course_user(self, course_id:int, user_id: int) -> Course:
        """inserts data to course_user table

        Args:
            course_id (int): course id
            user_id (int): user id
        """
        self.cursor.execute("INSERT INTO course_user (course_id, user_id) VALUES(?,?)", (course_id, user_id))
        self.conn.commit()
        return self.get_course_by_id(course_id=course_id)

    def get_all_courses_from_user(self, user_id: int) -> list[int]:
        """returns all course ids that are linked to user id given

        Args:
            user_id (int): user id to be checked

        Returns:
            list[int]: list of course id from user
        """
        self.cursor.execute("SELECT course_id FROM course_user WHERE user_id=?", (user_id,))
        rows = self.cursor.fetchall()
        course_ids = []
        for row in rows:
            course_ids.append(row[0]) # 0 -> course_id, 1 -> user_id
        return course_ids
    
    def user_exists(self, user_id: int) -> bool:
        self.cursor.execute("SELECT user_id FROM user WHERE user_id=?", (user_id,))
        if self.cursor.fetchone():
            return True
        return False
    
    def get_course_by_id(self, course_id: int) -> Course:
        self.cursor.execute("SELECT * FROM course WHERE course_id=?", (course_id,))
        row = self.cursor.fetchone()
        course = Course(row)
        return course
    
    def delete_user_from_course(self, course_id:int, user_id: int):
        self.cursor.execute("DELETE FROM course_user WHERE user_id=? AND course_id=?", (user_id, course_id))
        self.conn.commit()
        return self.get_course_by_id(course_id=course_id)
    
    def is_user_in_course(self, user_id: int, course_id: int) -> bool:
        self.cursor.execute("SELECT 1 FROM course_user WHERE user_id=? AND course_id=?", (user_id, course_id))
        if self.cursor.fetchone():
            return True
        return False
    
    def change_user_new_day_delay(self, user_id: int, new_day_delay: int) -> User:
        if new_day_delay >= 24 or new_day_delay < 0:
            raise ValueError("new day delay must be an Integer between 0 - 23")
        self.cursor.execute("UPDATE user SET new_day_delay=? WHERE user_id=?", (new_day_delay, user_id))
        self.conn.commit()
        return self.get_user_by_id(user_id=user_id)

    def get_user_by_id(self, user_id: int) -> User:
        self.cursor.execute("SELECT * FROM user WHERE user_id=?", (user_id,))
        row = self.cursor.fetchone()
        if len(row) < 2:
            self.cursor.execute("ALTER TABLE user ADD new_day_delay DEFAULT 0")
        return User(row=row)