# Fact sheet (excluded from DataHub sync)
Downloaded 2026-12-23: 802 weekly bulletins, 2011-01-07 to 2026-12-21, one file each, found through the gov.uk Content API. No single official file with a long weekly run was found. Yearly averages: Table A1.2 of the June 2020 annual tables (1900 to 2019) and Table 1.A.3 of the 2026 annual tables (2015 to 2025); the newer edition wins; the five overlapping years agree to within 15.
Latest, 2026-12-21: population 86,160, usable capacity 89,086, spare 2,926, margin 1,490, women 3,452 (4.0%), youth estate 246 (464 on 2023-10-23).
Highest: 88,893 on 2024-09-09 (spare 726); 86,684 on 2024-09-16 (-2,209, the largest one-week fall). The Friday bulletin of 2024-09-06 said 88,521.
Lowest spare: 265 on 2014-03-07 (margin 2,000; 2,265 with it added back). With the margin added back the lowest is 1,897 on 2023-10-13 (557 + 1,340); 2024-09-09 gives 2,076.
2026 range: 85,704 (04-27) to 87,751 (03-16). 87,292 on 03-30, 86,191 on 04-13 (-1,101); Easter Sunday was 5 April.
Yearly average: 1900 17,435 (17.1% women), 1918 9,199 (lowest), 1993 44,552, 2025 87,279 (x1.96, highest; 2024 was 87,256).
Operating margin: 2,000 to 2020-05-01; 3,000 from 2020-05-15; 2,750, 2,500, 2,250 in steps from 2021-12-03; 2,000 from 2022-09-02; steps down from 2023-03-31 to 1,340 on 2023-09-29; 1,350 from 2023-11-03; 1,640 from 2025-07-28; 1,490 from 2026-11-09.

Release schemes, dates and causes as the Ministry gives them:
- End of Custody Supervised Licence: "its introduction on 17 October 2023" (ECSL data page, gov.uk).
- SDS40: data on releases "between 10 September 2024 and 31 March 2025" (SDS40 page); certain prisoners "with a 50% conditional release point to be released at the 40% point" (OMSQ January to March 2026); 1,889 released on day one of the first tranche (progression model report).
- April 2026: from 31 March 2026 the 56-day fixed-term recall change "resulted in tranches of releases", with "an associated drop of around 1,600 in the month-end prison population between March and April 2026" (OMSQ April to June 2026, statistician's comment). The same comment says the 31 December population is "usually lower than at other times of the year given factors such as court closures over the Christmas period".
- Remand: 15,921 of 87,712 on 30 September 2026 (18%), of whom 10,427 (65%) untried (same bulletin).
- Friday to Monday: explanatory notes of the ad hoc release of July to October 2024, on the 2024 page. First Monday bulletin: 2024-10-21.

Checks: 5,956 figures repeated in a later bulletin; all match but 12, listed in REVISED in scripts/build.py. The weekly figures average within 1% of the yearly table in every year from 2010 to 2025.
Corrected: a bulletin headed 5 November 2011 (a Saturday) is dated 4 November, as the bulletin of 2 November 2012 has it. Youth capacity for 13 November 2023 printed 154, set to 600, which makes the parts add up. Left blank: men on 3 September 2010 (parts did not add up).
Kept as published: bulletin sub-totals that don't quite add up (removal centres, some weeks of 2011, 2014, 2021); usable capacity 85,210 on 2010-04-02, between 86,637 and 86,928. One gov.uk link is titled 8 January 2015 but the file is for 8 January 2016.
Totals already included removal centres before April 2011: 85,454 on 2011-03-25 (not split) and 85,447 on 2011-04-01, of whom 525 in removal centres; this is our inference. Largest removal centre count: 1,451 on 2015-02-13.

```
python3 - <<'E'
import csv
R=lambda n:list(csv.DictReader(open(f'data/{n}.csv')))
W=R('weekly');Y={r['year']:r for r in R('yearly')};n=lambda r,k:int(r[k]);D={r['date']:r for r in W}
s=lambda r:(r['date'],n(r,'population'),n(r,'usable_capacity'),n(r,'spare_places'),r['operating_margin'],n(r,'female'),r['youth_estate'])
print('rows',len(W),'latest',s(W[-1]),'women %.1f%%'%(100*n(W[-1],'female')/n(W[-1],'population')))
print('highest',s(max(W,key=lambda r:n(r,'population'))),'a week later',s(D['2024-09-16']))
print('fewest spare',s(min(W,key=lambda r:n(r,'spare_places'))))
print('fewest with margin added back',min((n(r,'spare_places')+n(r,'operating_margin'),r['date']) for r in W if r['operating_margin']))
v=[(n(r,'population'),r['date']) for r in W if r['date']>'2026'];print('2026 low, high',min(v),max(v),'Easter',s(D['2026-03-30']),s(D['2026-04-13']))
print('youth first',next(s(r) for r in W if r['youth_estate']),'removal centres most',max((int(r['removal_centre_population'] or 0),r['date']) for r in W))
print('yearly',[(y,Y[y]['population'],Y[y]['female_percent']) for y in('1900','1918','1993','2024','2025')],'low',min((n(r,'population'),y) for y,r in Y.items()),'high',max((n(r,'population'),y) for y,r in Y.items()))
print('from later bulletins',sum(r['from_later_bulletin']=='yes' for r in W),'; Friday 6 Sept 2024',[r['population'] for r in R('fridays_2023_2024') if r['date']=='2024-09-06'])
E
```
