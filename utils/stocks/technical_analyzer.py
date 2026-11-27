import pandas as pd
import pandas_ta as ta
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
from utils.stocks_utils import StocksUtils as su
from utils.stocks.signal import Signal
from utils.stocks.technical_analysis import TechnicalAnalysis

class TechnicalAlayzer:
    SLOW_STOCH_LENGTH = 35
    SLOW_STOCH_SMOOTH = 10
    FAST_STOCH_LENGTH = 14
    FAST_STOCH_SMOOTH = 3
    EMA_SLOW_LENGTH = 20
    EMA_FAST_LENGTH = 10
    MACD_FAST_LENGTH = 12
    MACD_SLOW_LENGTH = 26
    MACD_SMOOTH = 9
    RSI_LENGTH = 14
    MFI_LENGTH = 20
    
    def __init__(self, ticker:str, period:int | None = 7):
        data = su.get_ticker_data(ticker)
        self.ticker = ticker
        self.data = data
        self.period = period
        self.latest_price = self.calculate_latest_price(su.get_ticker_data(ticker, "1d", "15m"))
        self.action = 2 # 0 = sell, 1 = weak sell, 2 = do nothing, 3 = weak buy, 4 = buy
        # =======INDICATORS=======
        self.calculate_indicators(data)
        # =======SIGNALS=======
        self.buy_signals:list[Signal] = []
        self.sell_signals:list[Signal] = []
        self.calculate_signals(period=period)
        self.separate_signals(signals=self.signals)
        self.update_action()

        
    def calculate_indicators(self, data:pd.DataFrame):
        self.ema_slow = self.calculate_ema(data, self.EMA_SLOW_LENGTH)
        self.ema_fast = self.calculate_ema(data, self.EMA_FAST_LENGTH)
        self.stoch_slow = self.calculate_stoch(data, self.SLOW_STOCH_LENGTH, self.SLOW_STOCH_SMOOTH)
        self.stoch_fast = self.calculate_stoch(data, self.FAST_STOCH_LENGTH, self.FAST_STOCH_SMOOTH)
        self.macd = self.calculate_macd(data, self.MACD_FAST_LENGTH, self.MACD_SLOW_LENGTH, self.MACD_SMOOTH)
        self.rsi = self.calculate_rsi(data, self.RSI_LENGTH)
        self.mfi = self.calculate_mfi(data, self.MFI_LENGTH)
        
    def calculate_signals(self, period:int):
        self.signals:list[Signal] = []
        self.signals.append(self.buy_signal_rise_over_bound("fast stoch", self.stoch_fast, period=period))
        self.signals.append(self.buy_signal_rise_over_bound("slow stoch",self.stoch_slow, period=period))
        self.signals.append(self.sell_signal_fall_below_bound("fast stoch",self.stoch_fast, period=period))
        self.signals.append(self.sell_signal_fall_below_bound("slow stoch",self.stoch_slow, period=period))
        self.signals.append(self.buy_signal_ema(self.ema_slow, self.ema_fast, period=period))
        self.signals.append(self.sell_signal_ema(self.ema_slow, self.ema_fast, period=period))
        self.signals.append(self.buy_signal_macd(self.macd, period=int(period*4/7)))
        self.signals.append(self.sell_signal_macd(self.macd, period=int(period*4/7)))
        self.signals.append(self.buy_signal_rise_over_bound("rsi", self.rsi, 30, period=period))
        self.signals.append(self.sell_signal_fall_below_bound("rsi", self.rsi, 70, period=period))
        self.signals.append(self.buy_signal_rise_over_bound("mfi", self.mfi, period=period))
        self.signals.append(self.sell_signal_fall_below_bound("mfi", self.mfi, period=period))

    def calculate_latest_price(self, data:pd.DataFrame) -> float:
       return data.tail(1)["Close"].iloc[0]
   
    def calculate_ema(self, data:pd.DataFrame, length:int) -> pd.DataFrame:
        ema = ta.ema(close=data["Close"], length=length)
        return ema
    
    def calculate_stoch(self, data:pd.DataFrame, length:int, smooth:int) -> pd.DataFrame:
        # calculates stoch
        stoch = ta.stoch(close=data["Close"], high=data["High"], low=data["Low"], k=length, smooth_k=smooth)
        # only K column (not D)
        stoch = stoch.iloc[:,0]
        return stoch
        
    def calculate_macd(self, data:pd.DataFrame, length_fast:int, length_slow:int, smooth:int):
        fast_ema = ta.ema(close=data["Close"], length=length_fast)
        slow_ema = ta.ema(close=data["Close"], length=length_slow)
        macd = fast_ema - slow_ema
        signal = ta.ema(macd, smooth)
        hist = macd - signal
        return hist
    
    def calculate_rsi(self, data:pd.DataFrame, length:int):
        # calclulates RSI
        rsi = ta.rsi(close=data["Close"], length=length)
        return rsi 
    
    def calculate_mfi(self, data:pd.DataFrame, length:int):
        # calculates MFI
        mfi = ta.mfi(close=data["Close"], high=data["High"], low=data["Low"], volume=data["Volume"], length=length)
        return mfi
        
    def buy_signal_rise_over_bound(self, signal_name:str, df:pd.DataFrame, lower_bound:int|None = 20, period:int | None = 5) -> Signal:
        tail = df.tail(period)
        # looks for any crossing low to high in period
        active = False
        for i in range(period-1):
            previous = tail.iloc[i]
            current = tail.iloc[i+1]
            #      /
            #----------
            #  __/
            if previous < lower_bound and current > lower_bound: 
                active =  True
                break
        return Signal(signal_name, True, active)
    
    def sell_signal_fall_below_bound(self, signal_name:str, df:pd.DataFrame, upper_bound:int|None = 80, period:int | None = 5) -> Signal:
        tail = df.tail(period)
        # looks for any crossing high to low in period
        active = False
        for i in range(period-1):
            previous = tail.iloc[i]
            current = tail.iloc[i+1]
            #  \
            #----------
            #    \___
            if previous > upper_bound and current < upper_bound:
                active =  True
                break
        return Signal(signal_name, False, active)
        
    def buy_signal_ema(self, ema_slow:pd.DataFrame, ema_fast:pd.DataFrame, signal_name:str | None = "ema", period:int | None = 5) -> Signal:
        tail_slow = ema_slow.tail(period)
        tail_fast = ema_fast.tail(period)
        # looks for any crossing from emas in period
        # ema slow from top to bottom
        # ema fast from bottom to top
        active =  False
        for i in range(period-1):
            previous_slow = tail_slow.iloc[i]
            previous_fast = tail_fast.iloc[i]
            current_slow = tail_slow.iloc[i+1]
            current_fast = tail_fast.iloc[i+1]
            #    \ /
            #     X
            #  __/ \__
            if previous_fast < previous_slow and current_fast > current_slow: 
                active =  True 
                break
        return Signal(signal_name, True, active)


    def sell_signal_ema(self, ema_slow:pd.DataFrame, ema_fast:pd.DataFrame, signal_name:str | None = "ema", period:int | None = 5) -> Signal:
        data_slow = ema_slow.tail(period)
        data_fast = ema_fast.tail(period)
        # looks for any crossing from emas in period
        # ema fast from top to bottom
        # ema slow from bottom to top
        active = False
        for i in range(period-1):
            previous_slow = data_slow.iloc[i]
            previous_fast = data_fast.iloc[i]
            current_slow = data_slow.iloc[i+1]
            current_fast = data_fast.iloc[i+1]
            #    \ /
            #     X
            #  __/ \__
            if previous_fast > previous_slow and current_fast < current_slow: 
                active = True
                break
        return Signal(signal_name, False, active)
    
    def buy_signal_macd(self, hist:pd.Series, signal_name:str | None = "macd", period:int | None = 4) -> Signal:
        # when MACD is constantly growing
        tail = hist.tail(period)
        active = True
        prev = -100 # imposibly low value for first comparison
        for point in tail:
            if prev > point:
                active = False
                break
            prev = point
        return Signal(signal_name, True, active)    

        
    def sell_signal_macd(self, hist:pd.Series, signal_name:str | None = "macd", period:int | None = 4) -> Signal:
        # when MACD is constantly growing
        tail = hist.tail(period)
        active = True
        prev = 100 # imposibly high value for first comparison
        for point in tail:
            if prev < point:
                active = False
            prev = point
        return Signal(signal_name, False, active)
    
    def separate_signals(self, signals:list[Signal]):
        for signal in signals:
            if signal.is_active() == True:
                if signal.is_buy() == True:
                    self.buy_signals.append(signal)
                else:
                    self.sell_signals.append(signal)

    def is_valid_ticker(self):
        self.data.i

    def update_action(self):
        """
        0=Strong Sell, 
        1=Weak Sell, 
        2=Neutral, 
        3=Weak Buy, 
        4=Strong Buy
        """
        if len(self.sell_signals)>= 4:
            self.action = 0
        elif len(self.buy_signals) >= 4:
            self.action = 4
        elif len(self.sell_signals) > 2:
            self.action = 1
        elif len(self.buy_signals) > 2:
            self.action = 3
        else:
            self.action = 2
    
    def results(self) -> TechnicalAnalysis:
        return TechnicalAnalysis(ticker=self.ticker, price=self.latest_price, all_signals=self.signals, buy_signals=self.buy_signals, sell_signals=self.sell_signals, recommended_action=self.action)

    
    