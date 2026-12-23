On 21 December 2026 there were about 86,200 people in prison in England and Wales, and about 2,900 usable places to spare. In September 2024, when the prison population peaked, there were about 700. This dataset gives the number of people in prison and the usable places week by week since 2010, with yearly averages back to 1900.

"People in prison" includes those on remand, [18% of the total](https://www.gov.uk/government/statistics/offender-management-statistics-quarterly-april-to-june-2026) in September 2026, about two-thirds of them still awaiting trial.

Updated weekly, after the Ministry of Justice's Monday bulletin (see Upkeep).

## What stands out

- **The most people in prison was in September 2024.** On Monday 9 September prisons held about 88,900, the highest figure in this weekly series. The next day an early release scheme began, letting some prisoners out after 40% of their sentence instead of half. The Ministry counted [1,889 releases on the first day](https://www.gov.uk/government/publications/estimated-progression-model-tranche-release-volumes/estimated-progression-model-tranche-release-volumes). A week later the population was down by about 2,200.
- **September 2024 wasn't the tightest week.** About 560 places were spare in October 2023, 580 in March 2024 and only 270 in March 2014. But in 2014 the Ministry held back 2,000 places as a margin, against about 1,350 in late 2023 and 2024. Add the margin back and the tightest week was in October 2023, four days before an [earlier release scheme](https://www.gov.uk/government/publications/end-of-custody-supervised-licence-ecsl-data-england-and-wales) began.
- **In 2026 the number has moved between about 85,700 and 87,800.** It fell by about 1,100 in the two weeks around Easter. The Ministry [links the April fall](https://www.gov.uk/government/statistics/offender-management-statistics-quarterly-april-to-june-2026) to new rules for people recalled to prison after release.
- **About 3,450 are women, or 4%.** In 1900 it was 17%. Prisons for boys aged 15 to 17 held about 250 people, down from 460 in October 2023.
- **The prison population has almost doubled since 1993.** It averaged about 44,600 that year and 87,300 in 2025, the highest yearly average since 1900. These are counts, not rates: the country's population has grown too.

## Data

- `data/weekly.csv`: one row per week since January 2010, with people in prison, usable places, spare places and the margin. It splits men and boys from women throughout, and shows boys' prisons and each group's places from October 2023.
- `data/yearly.csv`: average number of people in prison in each year since 1900, by sex.
- `data/fridays_2023_2024.csv`: the Friday figures first published for the year to October 2024, which the weekly file shows on Mondays.

## Caveats

- **"Usable" is a judgement.** The Ministry defines Useable Operational Capacity as "the sum of all establishments’ operational capacity less the Operating Margin". The margin covers places that can't be filled on a given day, because prisoners must be kept apart by sex, age or security category. It was 2,000 for most of the 2010s, rose to 3,000 in May 2020 and is now 1,490. When it changes, so do the spare places, with no cell opened or closed.
- **Fridays, then Mondays.** Figures are for Fridays up to 20 October 2023 and Mondays after that. The Ministry moved its bulletin to Mondays in October 2024, [saying](https://www.gov.uk/government/publications/prison-population-figures-2024) that numbers now often drop on a Friday and rise again over the weekend. It later gave Monday figures for the year before, which we use. Those Mondays average about 300 more people than the Fridays before them.
- **Some rows come from later bulletins**, which repeat the figures from 12 months before. They fill all of 2010, seven other weeks with no bulletin on gov.uk, and the Mondays from October 2023 to October 2024. Another 30 weeks, mostly at Easter, Christmas and bank holidays, are missing.
- **Who is counted has changed slightly.** Until July 2021 the totals seem to include immigration removal centres run by the prison service, at most about 1,450 people. Secure children's homes and training centres are not included. The bulletins since April 2011 don't say how people held in police cells are treated.
- **Figures are as first published.** Usable capacity for 2 April 2010 looks over 1,000 too low, but it is what the source says.

## Source and licence

Source: Ministry of Justice and HM Prison and Probation Service, [weekly prison population bulletins](https://www.gov.uk/government/publications/prison-population-weekly-estate-figures-2026), about 800 files listed in [`archive/bulletins.csv`](https://github.com/datasets/england-wales-prison-population/blob/main/archive/bulletins.csv), and the annual tables in [Offender management statistics quarterly](https://www.gov.uk/government/collections/offender-management-statistics-quarterly) (June 2020 edition for years to 2014, 2026 edition since). Spare places and percentages are our sums.

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The gov.uk pages say: "All content is available under the Open Government Licence v3.0, except where otherwise stated".

See also [US Prison Population since 1925](https://datahub.io/core/us-prison-population).

## Upkeep

Living: a [GitHub Actions workflow](https://github.com/datasets/england-wales-prison-population/blob/main/.github/workflows/update.yml) looks for a new bulletin every Monday, Tuesday and Thursday. Yearly figures come out each July. The build stops if the layout changes, the parts don't add up, more than two weeks in a row are missing, or a figure repeated in a later bulletin is far from the first. To refresh by hand, run `scripts/fetch.py` and then `scripts/build.py` (Python 3, standard library only).
