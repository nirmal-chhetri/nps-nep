"""Rebuild the audited, date-gated NRB economic context snapshot."""
import hashlib
import json
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
NPT = timezone(timedelta(hours=5, minutes=45))
LISTING = ("https://www.nrb.org.np/category/current-macroeconomic-situation/"
           "?department=red&fy=2083-84&subcategory=four-months")
REPORT = ("https://www.nrb.org.np/red/current-macroeconomic-and-financial-situation-"
          "english-based-on-four-months-data-of-2026-27/current-macroeconomic-and-"
          "financial-situation-englishbased-on-four-months-data-of-2026-27/")
PDF = ("https://www.nrb.org.np/contents/uploads/2026/12/"
       "Current-Macroeconomic-and-Financial-Situation-EnglishBased-on-Four-Months-data-of-2026.27.pdf")
SHA = "2f478614d0aef72a75e1dc9f86a3e2a96b017aac9f75bbe2cf2116fcb03e4c91"
RELEASE = date(2026, 12, 15)
# Each pattern targets the current observation, excluding prior-year comparisons.
FIELDS = [
    ("CPI inflation (YoY)", 2, "para. 1", r"y-o-y consumer price inflation stood at ([\d.]+) percent"),
    ("Private sector credit (YoY)", 8, "para. 47",
     r"y-o-y basis, credit to the private sector from the BFIs increased by ([\d.]+) percent"),
    ("Commercial bank lending rate", 9, "Table 5", r"Lending Rate Commercial Banks [\d.]+ ([\d.]+)"),
    ("Commercial bank deposit rate", 9, "Table 5", r"Deposit Rate Commercial Banks [\d.]+ ([\d.]+)"),
    ("Interbank rate", 9, "Table 5", r"Interbank rate of BFIs [\d.]+ ([\d.]+)"),
    ("Commercial bank base rate", 9, "Table 5", r"Base Rate Commercial Banks [\d.]+ ([\d.]+)"),
]


def verify_listing(html):
    anchor = 'href="' + REPORT + '"'
    if html.count(anchor) != 1:
        raise ValueError("NRB release link changed")
    entry = html.split(anchor, 1)[1].split('<a ', 1)[0]
    stamp = re.search(r'<span class="mr-3 text-muted">([^<]+)</span>', entry)
    if not stamp or datetime.strptime(stamp[1], "%B %d, %Y").date() != RELEASE:
        raise ValueError("NRB listing date needs review")


def extract(pdf):
    if hashlib.sha256(pdf).hexdigest() != SHA:
        raise ValueError("NRB publication changed. Recheck the date and figures.")
    raw = subprocess.run(["pdftotext", "-raw", "-", "-"], input=pdf,
                         check=True, stdout=subprocess.PIPE).stdout.decode()
    pages = [" ".join(page.split()) for page in raw.split("\f")]
    if "2026 December 15" not in pages[0] or "Mid- November 2026" not in pages[8]:
        raise ValueError("Unexpected NRB period")
    rows = []
    for label, page, section, pattern in FIELDS:
        matches = re.findall(pattern, pages[page - 1])
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous NRB observation for " + label)
        rows.append(dict(label=label, value=float(matches[0]), unit="%", date=RELEASE.isoformat(),
                         period="Mid-November 2026", source=PDF, page=page, section=section))
    return rows


def snapshot(asof, fetch):
    cutoff = date.fromisoformat(asof)
    out = dict(asof=asof, indicators=[], publisher="Nepal Rastra Bank",
               timezone="Asia/Kathmandu", precision="publication day",
               scope="Single reviewed NRB release. Descriptive context only.")
    if cutoff <= RELEASE:
        return out
    verify_listing(fetch(LISTING).decode())
    out.update(indicators=extract(fetch(PDF)), listing=LISTING, sha256=SHA,
               published=RELEASE.isoformat(), available_from=(RELEASE + timedelta(days=1)).isoformat(),
               retrieved_at=datetime.now(NPT).isoformat(timespec="seconds"))
    return out


def download(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


if __name__ == "__main__":
    end = json.loads((ROOT / "vintage.json").read_text())["end"]
    data = snapshot(end, download)
    (ROOT / "macro.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(end, *(row["value"] for row in data["indicators"]))
