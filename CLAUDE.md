# ZIP 11 Deriver

A Python CLI that reads a CSV of US street addresses, looks each one up with
the USPS Addresses v3 API (OAuth2 client credentials), and writes a CSV with
ZIP+4 and the 11-digit delivery-point ZIP. The 11th digit is a check digit
computed locally, so that all 11 digits sum to a multiple of 10.

## Layout

- `zip11.py`: the whole tool (column detection, USPS token and address calls, check digit, CSV output)
- `sample_input.csv`: example input (`address1,address2,city,state,zip5`)
- `make_pdf.py`: generates `ZIP11_User_Guide.pdf` with reportlab
- `ZIP11_User_Guide.pdf`: the user guide

## Run

```
pip install requests                 # reportlab too, only for make_pdf.py
export USPS_CLIENT_ID=...  USPS_CLIENT_SECRET=...
python3 zip11.py sample_input.csv out.csv          # production API
python3 zip11.py --test sample_input.csv out.csv   # USPS test environment (apis-tem.usps.com)
python3 make_pdf.py                                # rebuild the user guide
```

## Working rules

- Input columns are detected by alias, ignoring case (`street`, `apt`, `st`,
  `zipcode`, and so on). Add new aliases to the `*_ALIASES` sets rather than requiring exact headers.
- USPS's default quota is low (60 requests an hour). `RATE_LIMIT_DELAY` sets the
  spacing between requests; raise it on 429s rather than adding retries that hammer the API.
- If CLI options or output columns change, update `make_pdf.py` and regenerate the PDF so the guide stays accurate.
- Never write USPS credentials into files. Use the env vars or flags.
