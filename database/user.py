class User():
    def __init__(self, row):
        self.user_id = row[0] # user_id
        self.new_day_delay = row[1] # new_day_dealay

    def get_user_id(self) -> int:
        return self.user_id
    def get_new_day_delay(self) -> int:
        return self.new_day_delay
