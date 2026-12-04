GDR Patent Research – Progress Update (03.12.2026)

## 1. Recent Progress in Data Cleaning

I have mainly focused on improving geographical coverage, dealing with ambiguous locations, and improving the matching between historical and modern administrative boundaries.

Based on the historical place-name dictionary and matching rules developed earlier, I have carried out the following work:

- Used the expanded historical place-name dictionary to match patent records that could not be geographically identified before.

- Extracted geographical information from enterprise names such as VEBs, while considering that a Kombinat may have several production locations.

- For inventors and applicants with missing addresses, used geographical information from other patent records with the same names.

- For records with multiple possible locations, if all candidate locations belong to the same county or district, I retain their common administrative unit. If no common administrative unit can be identified, the records remain unresolved.

- Further separated the geographical information of inventors, applicants or patent holders, and Rechtsträger to avoid assigning addresses to the wrong parties.

I currently use the historical administrative boundaries as of 31 December 1989 as the reference for place-name matching and administrative checks. I have also selected 31 December 2025 as the common reference date for modern German administrative boundaries.

In addition, I have retained information on the sources of geographical information, matching levels, and candidate locations so that the reliability of the matching results can be checked later.

## 2. Latest Geographical Matching Results

After further data cleaning and matching, the geographical coverage of all 281,852 patent publication records is as follows:

| Geographical coverage | Any party | Inventors | Applicants or holders | Both groups located |
|----|----|----|----|----|
| Germany – Municipality level | 175,761 | 134,879 | 151,762 | 110,880 |
| GDR – Municipality level | 163,269 | 126,403 | 140,352 | 103,486 |
| GDR – County level or finer | 163,418 | 126,546 | 140,466 | 103,594 |
| GDR – Bezirk level or finer | 164,098 | 127,275 | 140,915 | 104,092 |

## 3. Sample Selection and Data Structure

Based on our previous discussion, I plan to retain all patent records with at least one geographically identified GDR inventor, even if other inventors or applicants are located in West Germany or other countries.

The current dataset is organised at the patent publication level, with separate geographical information for inventors and applicants or patent holders.

However, I still cannot guarantee an accurate one-to-one match between every inventor's name and address. In addition, since I do not currently have reliable patent family identifiers, the following analysis will be based on patent publication records rather than individual inventions or patent families.

### 3.1 Matching Historical and Modern Administrative Boundaries

To convert historical geographical information into a common modern German administrative system, I currently use two matching approaches. Both use 31 December 2025 as the reference date for modern administrative boundaries.

**Approach 1: Fine-level Matching**

The aim is to retain the original geographical information at the finest possible level.

- If a GDR municipality can be identified, it is matched to the corresponding modern municipality.

- If only a historical county or urban district can be identified, I try to match it to the corresponding modern county or district.

- If a historical administrative unit corresponds to several modern administrative units and a unique location cannot be identified, I retain the candidate locations rather than force a match.

This approach aims to preserve as much of the original geographical information as possible.

**Approach 2: County-level Matching**

The aim is to convert all geographical information to modern county-level administrative units, without retaining municipalities as the final geographical level.

- For records with an identified GDR municipality, I first identify its historical county and then establish the corresponding modern county-level administrative unit.

- For records with only a historical county or urban district, I try to establish a direct match to a modern county-level unit.

- If a historical county corresponds to several modern counties, I use the original municipality information to identify the correct modern county. If a unique match is still not possible, the record remains unresolved.

This approach is mainly intended to provide a common geographical unit for panel data analysis.

### 3.2 Data File Structure

Based on the type of party and the geographical matching approach, I have organised the data into four files:

| File name | Description |
|----|----|
| `applicant holder_county_to_modern_2025-12-31.csv` | Applicants or holders – modern county-level matching |
| `applicant holder_fine_to_modern_2025-12-31.csv` | Applicants or holders – finest available geographical level |
| `inventor_county_to_modern_2025-12-31.csv` | Inventors – modern county-level matching |
| `inventor_fine_to_modern_2025-12-31.csv` | Inventors – finest available geographical level |

In this way, I hope to preserve the original geographical information while providing a common spatial unit for the following empirical analysis.

The historical administrative information will also be retained for geographical checks, analysis of historical administrative boundaries, and robustness checks.

## 4. Research Questions

After completing the conversion to modern administrative boundaries, I plan to analyse the spatial distribution of innovation and its changes over time, mainly using common modern German administrative boundaries.

I currently consider three main research questions and one optional research question.

### RQ1: Spatial Distribution of Innovation in the GDR and Its Changes over Time

In which regions was patent activity in the GDR mainly concentrated? How did innovation activity and the relative importance of different regions change over time? Did innovation become increasingly concentrated in a small number of regions, or did it spread to other regions?

### RQ2: Regional Technological Specialisation

Did different regions develop different patterns of technological specialisation? Did these patterns change over time?

I plan to use IPC classifications to compare the technological structure of individual regions with that of the GDR as a whole.

### RQ3: Geographical Differences between Inventors and Applicants

Are there systematic differences between the geographical distribution of inventors and that of applicants or patent holders? Were inventors and applicants of the same patent usually located in the same region? Were different forms of enterprise organisation associated with these geographical differences?

### RQ4 (Optional Research Question): Cross-regional Innovation Activity

How many patent records involve inventors located in different regions? Did cross-regional innovation activity change over time? Were geographical distance and historical administrative boundaries related to cross-regional innovation links?

For now, I consider this an optional research question because some inventor addresses are still missing, and it is not always possible to establish an accurate one-to-one match between inventor names and addresses.

In particular, for patents involving multiple inventors, if only some of their locations can be identified, the actual level of cross-regional innovation activity may be underestimated. In addition, geographical information obtained by matching parties with the same names may affect the accuracy of the identified cross-regional links.

## 5. Empirical Strategy

I plan to use modern German county-level administrative boundaries as of 31 December 2025 as the main spatial unit and patent application year as the main time variable to construct panel data.

For patent records involving multiple regions, I plan to use both participation counting and fractional counting.

For the three main research questions, I currently consider the following methods.

### RQ1: Spatial Distribution and Changes over Time

I plan to use maps, annual patent counts, and regional patent shares to show the spatial distribution of innovation activity and its changes over time.

I also plan to use the Herfindahl–Hirschman Index (HHI), the Gini coefficient, and regional rank correlations to examine the spatial concentration of innovation activity and the persistence of major innovation centres.

### RQ2: Regional Technological Specialisation

I plan to construct a county–technology–year panel dataset based on IPC classifications.

I will use Revealed Technological Advantage (RTA), technological concentration, and technological diversification indicators to examine regional technological structures and their changes over time.

I also consider using a Poisson Pseudo-Maximum Likelihood (PPML) model with regional and year fixed effects to examine the relationship between regional technological specialisation, diversification, and subsequent innovation activity.

### RQ3: Geographical Differences between Inventors and Applicants

I plan to calculate regional patent counts, regional patent shares, and spatial concentration separately for inventors and applicants or patent holders.

I will also compare the geographical overlap between inventors and applicants within the same patent records.

Furthermore, I consider using a Logit model to examine whether different forms of enterprise organisation, such as VEBs, Kombinate, and other types of applicants, are associated with geographical separation between inventors and applicants.

## 6. Preliminary Considerations for Robustness Checks

Considering the remaining missing geographical information, differences in matching accuracy, and the conversion of historical administrative boundaries, I plan to carry out the following robustness checks:

- **Geographical matching confidence:** Compare a sample with high-confidence geographical matches with an extended sample that includes additional matching results. This will help examine the influence of matching parties with the same names, fuzzy matching, and geographical information extracted from enterprise names.

- **Administrative levels:** Compare the modern county-level sample obtained directly from municipality-level information with an extended sample that also includes matches based on historical counties. Where possible, I will also compare results based on historical and modern administrative boundaries.

- **Patent counting methods:** Compare the results obtained using participation counting and fractional counting.

- **Time variables:** Compare the results based on patent application year and publication year.

- **Technology classifications:** Compare the results of technological specialisation analysis using different levels of IPC classifications.

## 7. Current Questions and Next Steps

There are still several questions on which I would appreciate your advice.

### First, matching parties with the same names but different locations.

For some inventors and applicants with missing addresses, I can find parties with the same names in other patent records. However, these parties may be associated with several different geographical locations.

If all candidate locations belong to the same county or Bezirk, I currently prefer to retain their common administrative unit. However, if the candidate locations are in different regions, I am still unsure how to deal with these records.

Should I exclude records for which a unique geographical location cannot be identified, or could I use additional information such as location frequency, patent application year, or technology field to improve the matching?

Would it also be reasonable to consider probabilistic matching and include these records in an extended sample?

### Second, records that can only be identified at the Bezirk level.

For some patent records, I can only identify the historical GDR Bezirk, but not the historical county or municipality.

Since a historical Bezirk usually covers several modern counties, these records cannot be directly matched to a unique modern county.

I currently prefer to retain their historical Bezirk information but exclude them from the main empirical analysis at the modern county level.

Do you think this is an appropriate approach, or should I consider other ways to use this information?

### Third, the use of historical population data.

When analysing the spatial distribution of innovation activity, differences in regional population size may be an important factor affecting patent counts.

Therefore, I am also considering whether it is necessary to include historical population data to calculate patents per capita or to account for regional population size in the empirical models.

However, it is still unclear whether annual population data covering the period from 1950 to 1990 can be obtained and converted to common modern administrative boundaries.

Do you think population data are necessary for this research?

### Fourth, next week's Empirical Strategy presentation.

For next week's presentation, I plan to focus on the three main research questions and explain the data structure, variable construction, analytical methods, model specifications, and possible robustness checks in more detail.

I would like to ask whether this content and structure meet your expectations.

Should next week's presentation mainly focus on the empirical research design, or should I also provide some preliminary descriptive statistics, maps, or regression results?

In addition, do you think the robustness checks I currently consider are appropriate, or are there any other issues that I should pay particular attention to?
