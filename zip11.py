#!/usr/bin/env python3
"""
ZIP 11 Deriver — reads a CSV of street addresses and outputs ZIP+4 (9-digit)
and ZIP 11 (11-digit USPS Delivery Point Barcode) via the USPS Addresses v3 API.

Usage:
    python3 zip11.py --client-id YOUR_ID --client-secret YOUR_SECRET input.csv output.csv

    # Or use environment variables:
    export USPS_CLIENT_ID=YOUR_ID
    export USPS_CLIENT_SECRET=YOUR_SECRET
    python3 zip11.py input.csv output.csv

USPS Developer Portal registration (free):
    https://developers.usps.com/getting-started

CSV column detection (case-insensitive, flexible naming):
    address1 / street / street_address / address
    address2 / apt / suite / unit         (optional)
    city
    state / st
    zip5 / zip / zipcode / postal_code    (optional — helps accuracy)
"""

import argparse
import csv
import os
import sys
import time
import xml.etree.ElementTree as ET
from typing import Optional
import requests

PROD_BASE      = "https://apis.usps.com"
TEST_BASE      = "https://apis-tem.usps.com"
TOKEN_PATH     = "/oauth2/v3/token"
ADDRESS_PATH   = "/addresses/v3/address"

# USPS default quota is 60 requests/hour = 1 req/minute to be safe.
# Increase RATE_LIMIT_DELAY if you receive 429 errors.
RATE_LIMIT_DELAY = 1.1   # seconds between requests


# ---------------------------------------------------------------------------
# Column name normalisation
# ---------------------------------------------------------------------------

ADDRESS1_ALIASES = {"address1", "street", "street_address", "address",
                    "addr1", "addr", "streetaddress"}
ADDRESS2_ALIASES = {"address2", "apt", "suite", "unit", "addr2",
                    "address_line_2", "address_line2"}
CITY_ALIASES     = {"city", "town", "municipality"}
STATE_ALIASES    = {"state", "st", "state_code", "statecode"}
ZIP5_ALIASES     = {"zip5", "zip", "zipcode", "zip_code", "postal",
                    "postalcode", "postal_code"}


def _find_col(headers: list[str], aliases: set[str]) -> Optional[str]:
    normalized = {h.strip().lower().replace(" ", "_"): h for h in headers}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None


def detect_columns(headers: list[str]) -> dict[str, Optional[str]]:
    return {
        "address1": _find_col(headers, ADDRESS1_ALIASES),
        "address2": _find_col(headers, ADDRESS2_ALIASES),
        "city":     _find_col(headers, CITY_ALIASES),
        "state":    _find_col(headers, STATE_ALIASES),
        "zip5":     _find_col(headers, ZIP5_ALIASES),
    }


# ---------------------------------------------------------------------------
# USPS OAuth2 token management
# ---------------------------------------------------------------------------

class USPSClient:
    def __init__(self, client_id: str, client_secret: str,
                 test_mode: bool = False):
        self.client_id     = client_id
        self.client_secret = client_secret
        self.base_url      = TEST_BASE if test_mode else PROD_BASE
        self.session       = requests.Session()
        self._token: Optional[str] = None
        self._token_expiry: float  = 0.0

    def _refresh_token(self):
        """Fetch a new OAuth2 access token via client credentials grant."""
        resp = self.session.post(
            self.base_url + TOKEN_PATH,
            data={
                "grant_type":    "client_credentials",
                "client_id":     self.client_id,
                "client_secret": self.client_secret,
            },
            timeout=15,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"Token request failed ({resp.status_code}): {resp.text}"
            )
        data = resp.json()
        self._token        = data["access_token"]
        # expire a minute early to avoid edge-case expiry mid-run
        self._token_expiry = time.time() + data.get("expires_in", 3600) - 60

    def _get_token(self) -> str:
        if self._token is None or time.time() >= self._token_expiry:
            self._refresh_token()
        return self._token

    def validate_address(self, address1: str, address2: str,
                         city: str, state: str,
                         zip5: str = "") -> dict:
        """
        Call the USPS Addresses v3 API for a single address.
        Returns a dict with zip5, zip4, zip9, zip11, delivery_point,
        check_digit, and standardized address fields — or an 'error' key.
        """
        params = {
            "streetAddress":    address1,
            "city":             city,
            "state":            state,
        }
        if address2:
            params["secondaryAddress"] = address2
        if zip5:
            params["ZIPCode"] = zip5

        headers = {"Authorization": f"Bearer {self._get_token()}"}

        try:
            resp = self.session.get(
                self.base_url + ADDRESS_PATH,
                params=params,
                headers=headers,
                timeout=15,
            )
        except requests.RequestException as exc:
            return {"error": str(exc)}

        if resp.status_code == 429:
            return {"error": "Rate limit exceeded (429). "
                             "Increase RATE_LIMIT_DELAY or request a higher quota."}
        if resp.status_code == 401:
            # Token may have been invalidated server-side; force refresh once
            self._token = None
            headers = {"Authorization": f"Bearer {self._get_token()}"}
            try:
                resp = self.session.get(
                    self.base_url + ADDRESS_PATH,
                    params=params,
                    headers=headers,
                    timeout=15,
                )
            except requests.RequestException as exc:
                return {"error": str(exc)}

        if resp.status_code != 200:
            try:
                msg = resp.json().get("message", resp.text)
            except Exception:
                msg = resp.text
            return {"error": f"HTTP {resp.status_code}: {msg}"}

        data = resp.json()

        z5   = data.get("ZIPCode", "")
        z4   = data.get("ZIPPlus4", "")
        info = data.get("additionalInfo", {})
        dp   = info.get("deliveryPoint", "")
        # The new API does not always return a separate check digit;
        # compute it from the 11-digit barcode spec when possible.
        chk  = _compute_check_digit(z5 + z4 + dp) if (z5 and z4 and dp) else ""

        zip9  = f"{z5}-{z4}" if z4 else z5
        zip11 = f"{z5}{z4}{dp}{chk}" if (z5 and z4 and len(dp) == 2) else ""

        return {
            "usps_address1":  data.get("streetAddress", ""),
            "usps_address2":  data.get("secondaryAddress", ""),
            "usps_city":      data.get("city", ""),
            "usps_state":     data.get("state", ""),
            "zip5":           z5,
            "zip4":           z4,
            "zip9":           zip9,
            "delivery_point": dp,
            "check_digit":    chk,
            "zip11":          zip11,
            "dpv_confirmation": info.get("DPVConfirmation", ""),
            "carrier_route":  info.get("carrierRoute", ""),
            "vacant":         info.get("vacant", ""),
            "business":       info.get("business", ""),
            "error":          "",
        }


def _compute_check_digit(ten_digits: str) -> str:
    """
    Compute the USPS POSTNET / Delivery Point Barcode check digit.
    The check digit makes the sum of all 11 digits a multiple of 10.
    Returns '' if input is not exactly 10 numeric digits.
    """
    if len(ten_digits) != 10 or not ten_digits.isdigit():
        return ""
    total = sum(int(d) for d in ten_digits)
    remainder = total % 10
    return str((10 - remainder) % 10)


# ---------------------------------------------------------------------------
# Core processing
# ---------------------------------------------------------------------------

def process(input_path: str, output_path: str,
            client_id: str, client_secret: str,
            test_mode: bool = False, quiet: bool = False) -> int:

    with open(input_path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            print("ERROR: CSV appears to be empty.", file=sys.stderr)
            return 0
        headers = list(reader.fieldnames)
        rows = list(reader)

    cols = detect_columns(headers)

    missing = [k for k in ("address1", "city", "state") if cols[k] is None]
    if missing:
        print(
            f"ERROR: Could not find required column(s): {missing}\n"
            f"       Detected headers: {headers}",
            file=sys.stderr,
        )
        sys.exit(1)

    if not quiet:
        env = "TEST" if test_mode else "PRODUCTION"
        print(f"Environment : {env}")
        print(f"Columns     : { {k: v for k, v in cols.items() if v} }")
        print(f"Rows        : {len(rows)}")
        print()

    output_extra = [
        "usps_address1", "usps_address2", "usps_city", "usps_state",
        "zip5", "zip4", "zip9", "delivery_point", "check_digit", "zip11",
        "dpv_confirmation", "carrier_route", "vacant", "business",
        "usps_error",
    ]
    out_headers = headers + [f for f in output_extra if f not in headers]

    success = 0
    client  = USPSClient(client_id, client_secret, test_mode=test_mode)

    with open(output_path, "w", newline="", encoding="utf-8") as out_fh:
        writer = csv.DictWriter(out_fh, fieldnames=out_headers,
                                extrasaction="ignore")
        writer.writeheader()

        for i, row in enumerate(rows):
            result = client.validate_address(
                address1=row.get(cols["address1"], ""),
                address2=row.get(cols["address2"], "") if cols["address2"] else "",
                city=row.get(cols["city"], ""),
                state=row.get(cols["state"], ""),
                zip5=row.get(cols["zip5"], "") if cols["zip5"] else "",
            )

            out_row = dict(row)
            if result.get("error"):
                out_row["usps_error"] = result["error"]
            else:
                out_row.update({k: result.get(k, "") for k in output_extra})
                out_row["usps_error"] = ""
                if result.get("zip11"):
                    success += 1

            writer.writerow(out_row)

            if not quiet:
                status = result.get("zip11") or result.get("error", "no ZIP 11")
                print(f"  [{i+1}/{len(rows)}] {status}")

            # Respect rate limit between requests (not needed after last row)
            if i < len(rows) - 1:
                time.sleep(RATE_LIMIT_DELAY)

    if not quiet:
        print(f"\nDone. {success}/{len(rows)} addresses resolved to ZIP 11.")
        print(f"Output: {output_path}")

    return success


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Derive ZIP+4 / ZIP 11 from street addresses in a CSV "
                    "using the USPS Addresses v3 API.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input",  help="Input CSV file path")
    parser.add_argument("output", help="Output CSV file path")
    parser.add_argument(
        "--client-id", "-i",
        default=os.environ.get("USPS_CLIENT_ID", ""),
        help="USPS API Consumer Key (or set USPS_CLIENT_ID env var)",
    )
    parser.add_argument(
        "--client-secret", "-s",
        default=os.environ.get("USPS_CLIENT_SECRET", ""),
        help="USPS API Consumer Secret (or set USPS_CLIENT_SECRET env var)",
    )
    parser.add_argument(
        "--test", "-t", action="store_true",
        help="Use the USPS test environment (apis-tem.usps.com)",
    )
    parser.add_argument(
        "--quiet", "-q", action="store_true",
        help="Suppress per-row progress output",
    )
    args = parser.parse_args()

    if not args.client_id or not args.client_secret:
        parser.error(
            "USPS API credentials required.\n"
            "  --client-id  / USPS_CLIENT_ID env var  (Consumer Key)\n"
            "  --client-secret / USPS_CLIENT_SECRET env var  (Consumer Secret)\n"
            "Register at: https://developers.usps.com/getting-started"
        )

    if not os.path.isfile(args.input):
        parser.error(f"Input file not found: {args.input}")

    process(
        args.input, args.output,
        args.client_id, args.client_secret,
        test_mode=args.test,
        quiet=args.quiet,
    )


if __name__ == "__main__":
    main()
