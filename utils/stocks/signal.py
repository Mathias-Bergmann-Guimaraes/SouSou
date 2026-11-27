import datetime as dt

class Signal():
    def __init__(self, name:str, is_buy:bool, is_active:bool):
        self.name = name
        self.buy = is_buy
        self.active = is_active

    def is_buy(self) -> bool:
        return self.buy
    
    def get_name(self) -> str:
        return self.name
    
    def is_active(self) -> bool:
        return self.active