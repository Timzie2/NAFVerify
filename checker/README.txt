GROUP B - CHECKING LOGIC  (B1 + B2 combined)
============================================
NAFDAC Barcode Verification, Group 4.
Takes the text read from a pack photo, finds the NAFDAC number, looks it up on
Greenbook, and gives one of four answers:

  Verified      the product is registered and the pack matches the record
  Mismatch      a known fake number, an expired/suspended registration, or the
                pack shows a different product
  Not found     the number is not on Greenbook
  Unverifiable  we can't be sure (no number read, bad photo, Greenbook down)

Rule: when in doubt, the app never says Verified.


WHAT'S INSIDE
-------------
  checker/extract.py     extract_nrn(text)      finds the NAFDAC number      (B1)
  checker/greenbook.py   lookup(nrn)            checks it on Greenbook       (B1)
  checker/verdict.py     verdict(record, text)  decides the answer           (B2)
  checker/read_text.py   read_text(photo)       reads a photo (OCR)          (B1)
  tests/                 145 tests, no internet needed
  photos/                our 8 shop photos
  run_chain.py           try the whole thing on a photo or on text
  check_photo.py         check that the right number is read from photos
  try_it.py              type text, see what number is found
  tune_thresholds.py     set the matching cut-offs from Group A's photos


SET UP (once)
-------------
  py -3.12 -m pip install -r requirements.txt
  py -3.12 -m pip install paddlepaddle paddleocr      (only for photos)
On Mac use  python3  instead of  py -3.12


TRY IT
------
  Run all tests:        py -3.12 -m pytest -q                     -> 145 passed
  A photo:              py -3.12 run_chain.py --photo photos/pack1.jpeg
  Some text:            py -3.12 run_chain.py "NAFDAC REG.NO.:A4-100811 CHEMAL"
  A typed number:       py -3.12 run_chain.py --typed 04-6433
  Numbers from photos:  py -3.12 check_photo.py

run_chain.py asks the real Greenbook once per number, then remembers the answer.
Please don't run it in a loop over many numbers: Greenbook is not an official API.


FOR GROUP C (the app)
---------------------
  from checker.read_text import read_text
  from checker.extract import extract_nrn
  from checker.greenbook import lookup
  from checker.verdict import verdict

  Photo:          text = read_text(photo_path)
                  result = verdict(lookup(extract_nrn(text)), text)
  Typed number:   result = verdict(lookup(typed_number), "")

  result["verdict"]   Verified / Mismatch / Not found / Unverifiable
  result["reason"]    one plain sentence: show it on the result screen
  result["compared"]  False when the pack text was not checked (typed number):
                      show the Greenbook record and say the pack was not checked
  result["nrn"], result["name_score"], result["maker_score"] are also there.
  The Greenbook record (product name, maker, status, expiry) is what lookup() returns.
  Full details: the comment at the top of checker/verdict.py.


TESTED ON OUR 8 REAL PHOTOS (7 Dec 2026)
----------------------------------------
  The NAFDAC number was read correctly on all 8.
  Chemal tablets (A4-100811)        Verified
  Nasodyne syrup (A11-1162)         Verified (Greenbook says renewal in progress)
  The other 6                       Not found (they are not on Greenbook)


IMPORTANT FOR EVERYONE: GREENBOOK DOES NOT HAVE MOST PRODUCTS
-------------------------------------------------------------
Greenbook has only about 9,200 products. Only 2 of our 8 genuine shop products
are on it. Missing: Quaker oat flour, Aquafina water, Viju yoghurt, Golden Penny
pasta, Fidson pack, and even Avrocof cough syrup (a medicine).
So "Not found" will be common. The app says this does NOT prove a product is fake.
Group leader: please decide if the project covers medicines only, and say so in
the slides and the demo (use medicines that are on Greenbook for the demo).


CHANGES MADE TO B1's CODE (with B1's OK)
----------------------------------------
  - Finds the number even when the dash is lost or read as a dot ("A4 9566").
    Doses like "B12 1000 MCG" are not mistaken for a number.
  - lookup() now includes the number in its answer, so a typed fake number is
    caught as fake instead of showing "Not found".
  - Checks more Greenbook rows (50, plus the next page) so the right one isn't missed.
  - Works with Streamlit; one cache file next to greenbook.py.
  - "Not found" is remembered for 1 day (was 7), so new products aren't blocked.
  - Cleans names from Greenbook ("&amp;" becomes "&").
  - Added tests for the Greenbook lookup (with a fake Greenbook, no internet).


STILL TO DO
-----------
  - Group A: when more photos are ready, send the OCR text with the correct
    product name and maker, to check the matching cut-offs (tune_thresholds.py).
  - Group decision: a product Greenbook marks "Ongoing Renewal" is treated as
    still registered (it can be Verified). OK, or should it be Unverifiable?
  - Known fake numbers used: 04-6433, A4-9566, A11-100025. Tell B2 if there are more.
