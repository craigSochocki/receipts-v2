# ZIP areas for the 120th Congress

From the repo root, run `PYTHONPATH=pipeline python3 -m districts.zip_districts --out site/public/zip-districts`.
Only commit the generated prefix files and this source record. For a new map,
generate in an empty folder and compare before replacing any files.

The Census Bureau sources used for this edition are

- [120th Congress block assignments](https://www2.census.gov/programs-surveys/decennial/rdo/mapping-files/2027/120-congressional-district-befs/cd120.zip)
  (`NationalCD120.txt`, GEOID to CDFP). Archive SHA-256
  `bc9a4fc543b8b279ce3663642a5cc4e19e32a8ef84f12371e26f754e5b8cc8a5`.
- [2020 ZIP Code Tabulation Areas to blocks](https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/tab20_zcta520_tabblock20_natl.txt).
  File SHA-256
  `7f077624d252fc1cc5a2d1100be07cfe038ffc152bfe193561d068b4def6bbbf`.

The join matches 33,774 Census ZIP areas. Of these, 5,842 touch multiple
districts and 137 cross state lines. The 894 files cover all 435 voting
House districts plus DC and Puerto Rico. The app roster can omit delegates.

Census areas approximate postal ZIP codes. Some delivery codes have no area.
Land area determines display order only. Never select a split ZIP's first
district on a visitor's behalf.
