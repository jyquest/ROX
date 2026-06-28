import warnings
warnings.simplefilter("ignore", FutureWarning)
import yfinance as yf

STOCK_MAP = {
    '삼성전자': '005930.KS',
    '하이닉스': '000660.KS',
    'sk하이닉스': '000660.KS',
    '카카오': '035720.KS',
    '네이버': '035420.KS',
    '현대차': '005380.KS',
    '애플': 'AAPL',
    '구글': 'GOOGL',
    '테슬라': 'TSLA',
    '엔비디아': 'NVDA',
    '마이크로소프트': 'MSFT',
    '아마존': 'AMZN',
    '메타': 'META',
    '비트코인': 'BTC-KRW',
    '이더리움': 'ETH-KRW',
}

def get_stock_price(query):
    try:
        ticker = None
        name = None
        for k, v in STOCK_MAP.items():
            if k in query.lower():
                ticker = v
                name = k
                break
        if not ticker:
            return None
        stock = yf.Ticker(ticker)
        price = stock.fast_info.last_price
        currency = stock.fast_info.currency
        if currency == 'KRW':
            prev = stock.fast_info.previous_close
            change = price - prev
            change_pct = (change / prev) * 100
            direction = "상승" if change > 0 else "하락"
            price_int = int(price)
            pct = round(abs(change_pct), 1)
            pct_str = str(pct).replace(".", "점")
            return f"{name} 현재가 {price_int}원 전일 대비 {direction} {pct_str}퍼센트"
        else:
            prev = stock.fast_info.previous_close
            change = price - prev
            change_pct = (change / prev) * 100
            direction = "상승" if change > 0 else "하락"
            pct = round(abs(change_pct), 1)
            pct_str = str(pct).replace(".", "점")
            price_str = str(round(price, 2)).replace(".", "점")
            return f"{name} 현재가 {price_str}달러 전일 대비 {direction} {pct_str}퍼센트"
    except Exception as e:
        return f'주가 조회 오류: {e}'
