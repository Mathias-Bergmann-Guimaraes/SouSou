from utils.stocks.signal import Signal

class TechnicalAnalysis():
    def __init__(self, ticker:str, price:float, all_signals:list[Signal], buy_signals:list[Signal], sell_signals:list[Signal], recommended_action:int ):
        self.ticker = ticker
        self.price = price
        self.action = recommended_action
        # ======SIGNALS======
        self.all_signals = all_signals
        self.buy_signals = buy_signals
        self.sell_signals = sell_signals

    def get_buy_signals(self) -> list[Signal]:
        return self.buy_signals
    
    def get_sell_signals(self) -> list[Signal]:
        return self.sell_signals
    
    def get_ticker(self) -> str:
        return self.ticker
    
    def get_price(self) -> float:
        return self.price
    
    def get_action(self) -> int:
        """
        0=Strong Sell, 
        1=Weak Sell, 
        2=Neutral, 
        3=Weak Buy, 
        4=Strong Buy
        """
        return self.action