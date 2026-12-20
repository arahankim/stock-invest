#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
종합자산투자 시뮬레이터 — 실행 시점 실시간 경제지표 자동 업데이터
- 외부 패키지 설치 불필요 (Python 표준 라이브러리만 사용)
- API 키 불필요 (US Treasury, Yahoo Finance, DeFiLlama, open.er-api 공개 소스)
- 수집된 최신 수치를 index.html 내부 LIVE_SNAPSHOT에 자동 반영
"""

import csv
import datetime
import io
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(BASE_DIR, "index.html")
JSON_PATH = os.path.join(BASE_DIR, "latest_indicators.json")

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def fetch_text(url, timeout=10):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def fetch_yahoo(ticker):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range=5d&interval=1d"
    data = json.loads(fetch_text(url, timeout=10))
    meta = data["chart"]["result"][0]["meta"]
    price = meta.get("regularMarketPrice")
    ts = meta.get("regularMarketTime")
    dt = (
        datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
        if ts
        else datetime.date.today().strftime("%Y-%m-%d")
    )
    if price is None:
        raise ValueError(f"No price for {ticker}")
    return float(price), dt


def fetch_treasury_curve(curve_type):
    year = datetime.date.today().year
    for y in (year, year - 1):
        url = (
            f"https://home.treasury.gov/resource-center/data-chart-center/"
            f"interest-rates/daily-treasury-rates.csv/{y}/all"
            f"?type={curve_type}&field_tdr_date_value={y}&page&_format=csv"
        )
        try:
            text = fetch_text(url, timeout=12).strip()
            rows = list(csv.DictReader(io.StringIO(text)))
            if rows:
                return rows[0]
        except Exception:
            continue
    raise RuntimeError(f"Failed to fetch Treasury {curve_type}")


def parse_us_date(s):
    try:
        return datetime.datetime.strptime(s.strip(), "%m/%d/%Y").strftime("%Y-%m-%d")
    except Exception:
        return s.strip()


def fetch_fx_rates():
    data = json.loads(fetch_text("https://open.er-api.com/v6/latest/USD", timeout=10))
    rates = data["rates"]
    dt = datetime.date.today().strftime("%Y-%m-%d")
    return {
        "usdkrw": (round(float(rates["KRW"]), 1), dt, "open.er-api"),
        "usdjpy": (round(float(rates["JPY"]), 2), dt, "open.er-api"),
        "usd_brl": (round(float(rates["BRL"]), 2), dt, "open.er-api"),
    }


def fetch_stablecoin():
    data = json.loads(fetch_text("https://stablecoins.llama.fi/stablecoincharts/all", timeout=10))
    last = data[-1]
    val_b = round(float(last["totalCirculating"]["peggedUSD"]) / 1e9, 1)
    dt = datetime.datetime.fromtimestamp(int(last["date"])).strftime("%Y-%m-%d")
    return val_b, dt


BENCHMARK_TICKERS = {
    "kr_eq": ("069500.KS", "KODEX 200", "KRW"),
    "us_ai": ("QQQ", "Invesco QQQ", "USD"),
    "us_div": ("SCHD", "Schwab US Dividend", "USD"),
    "us_bond": ("TLT", "iShares 20+ Yr Treasury", "USD"),
    "kr_br_bond": ("148070.KS", "국고채 10년 ETF", "KRW"),
    "cash": ("SGOV", "iShares 0-3M Treasury", "USD"),
    "gold": ("GLDM", "SPDR Gold MiniShares", "USD"),
    "comm": ("XLE", "Energy Select SPDR", "USD"),
    "fx_alt": ("FXY", "Invesco Japanese Yen", "USD"),
}


def collect_all():
    results = {}     # indicator id -> { value, date, source }
    benchmarks = {}  # asset id -> { ticker, name, currency, price, date }
    errors = []

    def task_yahoo(ind_id, ticker, digits=2):
        val, dt = fetch_yahoo(ticker)
        return [(ind_id, round(val, digits), dt, f"Yahoo({ticker})")]

    def task_treasury():
        out = []
        nom = fetch_treasury_curve("daily_treasury_yield_curve")
        nom_dt = parse_us_date(nom.get("Date", ""))
        y10 = float(nom["10 Yr"])
        y2 = float(nom["2 Yr"])
        out.append(("us10y", round(y10, 2), nom_dt, "US Treasury"))
        out.append(("us2y", round(y2, 2), nom_dt, "US Treasury"))
        out.append(("us_spread", round(y10 - y2, 2), nom_dt, "US Treasury (10Y-2Y)"))

        try:
            real = fetch_treasury_curve("daily_treasury_real_yield_curve")
            real_dt = parse_us_date(real.get("Date", ""))
            tips10 = float(real["10 YR"])
            bei10 = round(y10 - tips10, 2)
            out.append(("bei10", bei10, real_dt, "US Treasury (10Y-TIPS)"))
        except Exception as e:
            errors.append(f"BEI10: {e}")
        return out

    def task_fx():
        fx = fetch_fx_rates()
        return [(k, v[0], v[1], v[2]) for k, v in fx.items()]

    def task_stable():
        val, dt = fetch_stablecoin()
        return [("stablecoin", val, dt, "DeFiLlama")]

    def task_benchmark(asset_id, ticker, name, currency):
        val, dt = fetch_yahoo(ticker)
        digits = 0 if currency == "KRW" else 2
        return ("BENCH", asset_id, {"ticker": ticker, "name": name, "currency": currency, "price": round(val, digits), "date": dt})

    jobs = [
        ("WTI 유가", lambda: task_yahoo("wti", "CL=F", 2)),
        ("국제 금", lambda: task_yahoo("gold", "GC=F", 1)),
        ("구리 선물", lambda: task_yahoo("copper", "HG=F", 2)),
        ("CBOE VIX", lambda: task_yahoo("vix", "^VIX", 2)),
        ("달러 인덱스 DXY", lambda: task_yahoo("dxy", "DX-Y.NYB", 2)),
        ("미 국채 금리·BEI", task_treasury),
        ("글로벌 환율 (KRW·JPY·BRL)", task_fx),
        ("스테이블코인 시총", task_stable),
    ]
    for aid, (tk, nm, cur) in BENCHMARK_TICKERS.items():
        jobs.append((f"ETF {tk}", lambda a=aid, t=tk, n=nm, c=cur: task_benchmark(a, t, n, c)))

    print("=" * 56)
    print("  종합자산투자 시뮬레이터 — 실시간 지표·ETF 자동 업데이트")
    print("=" * 56)

    with ThreadPoolExecutor(max_workers=10) as ex:
        fut_map = {ex.submit(fn): label for label, fn in jobs}
        for fut in as_completed(fut_map):
            label = fut_map[fut]
            try:
                res = fut.result()
                if isinstance(res, tuple) and res[0] == "BENCH":
                    _, aid, binfo = res
                    benchmarks[aid] = binfo
                    print(f"  [OK] {label}: {binfo['price']} {binfo['currency']}")
                else:
                    for ind_id, val, dt, src in res:
                        results[ind_id] = {"value": val, "date": dt, "source": src}
                    print(f"  [OK] {label}: " + ", ".join(f"{i[0]}={i[1]}" for i in res))
            except Exception as e:
                errors.append(f"{label}: {e}")
                print(f"  [WARN] {label} 수집 실패: {e}")

    return results, benchmarks, errors


def inject_into_html(snapshot):
    if not os.path.exists(HTML_PATH):
        raise FileNotFoundError(f"HTML 파일이 없습니다: {HTML_PATH}")

    with open(HTML_PATH, "r", encoding="utf-8") as f:
        html = f.read()

    pattern = r"(/\* LIVE_SNAPSHOT_START \*/)(.*?)(/\* LIVE_SNAPSHOT_END \*/)"
    if not re.search(pattern, html, re.S):
        raise RuntimeError("HTML 파일에서 LIVE_SNAPSHOT 마커를 찾을 수 없습니다.")

    payload = "\nconst LIVE_SNAPSHOT = " + json.dumps(snapshot, ensure_ascii=False, indent=2) + ";\n"
    new_html = re.sub(pattern, r"\1" + payload + r"\3", html, count=1, flags=re.S)

    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(new_html)


def main():
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results, benchmarks, errors = collect_all()

    snapshot = {
        "updatedAt": now_str,
        "autoCount": len(results),
        "benchCount": len(benchmarks),
        "items": results,
        "benchmarks": benchmarks,
    }

    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    inject_into_html(snapshot)
    print("-" * 56)
    print(f"  업데이트 완료! (지표 {len(results)}개 + 벤치마크 ETF {len(benchmarks)}개 반영 | {now_str})")
    if errors:
        print(f"  참고: {len(errors)}건 수집 실패 (기존 값 유지)")
    print("=" * 56)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[ERROR] 업데이트 중 오류 발생: {e}")
        sys.exit(1)
