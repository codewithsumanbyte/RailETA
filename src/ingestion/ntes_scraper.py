"""
Direct In-House NTES (National Train Enquiry System) Live Scraper
Extracts live train running status, current station, and delay minutes from CRIS NTES portal.
Features fault-tolerant session handshakes, regex parsing, and zero-crash fallback.
"""

import re
import datetime
import urllib.request
import urllib.parse
from typing import Dict, Any, Optional

NTES_BASE_URL = "https://enquiry.indianrail.gov.in/mntes/"
DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Referer': 'https://enquiry.indianrail.gov.in/mntes/'
}

class NTESDirectScraper:
    def __init__(self, timeout_sec: int = 3):
        self.timeout = timeout_sec

    def get_live_status(self, train_no: str) -> Optional[Dict[str, Any]]:
        """
        Queries official NTES mobile portal for real-time train running status.
        Returns extracted status dictionary or None if unreachable.
        """
        try:
            # 1. Establish session and get JSESSIONID
            req_init = urllib.request.Request(NTES_BASE_URL, headers=DEFAULT_HEADERS)
            with urllib.request.urlopen(req_init, timeout=self.timeout) as res_init:
                cookie_header = res_init.headers.get('Set-Cookie', '')

            # Extract JSESSIONID
            jsession_match = re.search(r'JSESSIONID=([^;]+)', cookie_header)
            session_cookie = f"JSESSIONID={jsession_match.group(1)}" if jsession_match else ""

            # 2. Formulate today's date in IST format (e.g. '27-Aug-2026')
            now_utc = datetime.datetime.utcnow()
            ist_now = now_utc + datetime.timedelta(hours=5, minutes=30)
            date_str = ist_now.strftime('%d-%b-%Y')

            # 3. Query Train Running Summary endpoint
            query_params = urllib.parse.urlencode({
                'opt': 'TrainRunningSummary',
                'subOpt': 'ShowRunC',
                'trainNo': train_no.strip(),
                'startDate': date_str
            })
            query_url = f"{NTES_BASE_URL}q?{query_params}"

            headers = dict(DEFAULT_HEADERS)
            if session_cookie:
                headers['Cookie'] = session_cookie

            req_query = urllib.request.Request(query_url, headers=headers)
            with urllib.request.urlopen(req_query, timeout=self.timeout) as res_query:
                html_content = res_query.read().decode('utf-8', errors='ignore')

            if not html_content or len(html_content) < 50:
                return None

            # 4. Parse Station Code and Running Delay from HTML
            # Pattern A: Look for standard NTES summary structure
            stn_match = re.search(r'\(([A-Z]{2,5})\)', html_content)
            delay_match = re.search(r'(?:Late by|Delay:?)\s*(\d+)\s*(?:min|m|hr)?', html_content, re.IGNORECASE)
            right_time_match = re.search(r'Right\s*Time|On\s*Time', html_content, re.IGNORECASE)

            station_code = stn_match.group(1).upper() if stn_match else None
            
            delay_min = 0.0
            if delay_match:
                delay_min = float(delay_match.group(1))
            elif right_time_match:
                delay_min = 0.0

            if station_code:
                return {
                    'train_no': train_no,
                    'current_station_code': station_code,
                    'current_delay_min': delay_min,
                    'status': 'RUNNING',
                    'source': 'NTES_LIVE_PORTAL',
                    'last_updated': ist_now.isoformat()
                }

        except Exception as e:
            # Silent graceful handling - never crash backend
            pass

        return None
