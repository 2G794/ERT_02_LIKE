1\. Data Cleaning and Structuring

The first step was **data cleaning and structuring**. The original dataset contained 286,478 patent records. I filtered the data by application date, covering the period from 1 January 1950 to 2 October 1990, just before German reunification. This resulted in 281,852 patents. Records outside this period or with invalid dates were stored separately rather than deleted, in case some had been incorrectly excluded due to errors in the original dates.

Since personal names, organisation names and addresses were mixed together in the same cells, I wrote Python scripts to separate them and distinguish individuals from organisations. I also tried to maintain the correct relationship between each name and its address. For example, if only two out of three inventors have identifiable addresses, the missing address is left empty rather than incorrectly assigned.

## 2. Data Validation and OCR 

The second step was **data validation and OCR**. During the cleaning process, I found spelling errors, incorrect dates and missing information in the original dataset. These problems could not be solved simply by standardising the data format.

I therefore retrieved searchable patent texts (textpdf) from DEPATISnet and compared six core fields with the original dataset: patent title, application date, publication date, inventors, applicants or patent holders, and main IPC classification.

| Comparison results                   | Patents     |
|--------------------------------------|-------------|
| All six fields matched               | 153,198     |
| Only the title differed              | 122,941     |
| The title and other fields differed  | 3,211       |
| Other fields differed                | 2,502       |
| **Total**                            | **281,852** |

For 276,139 patents, all five non-title fields matched. The remaining 5,713 patents had discrepancies in at least one non-title field. For these patents, I performed new OCR recognition using the original scanned documents.

Older German patent documents are particularly difficult to process because of historical fonts, Roman numerals in dates, different document layouts and text spread across multiple lines. I therefore developed specific extraction rules based on text positions, German labels and the surrounding context.

This resulted in a three-source cross-validation system using the original dataset, textpdf and newly generated OCR results. When discrepancies occurred, I compared the different sources and manually checked the original scanned documents where necessary, rather than automatically assuming that agreement between two sources meant that the information was correct.

## 3. Historical Geographical Database 

The third step was **historical geographical matching**, which has been the most time-consuming part of the project so far.

Many administrative boundaries, municipality names and administrative affiliations changed before and after German reunification. Therefore, modern German geographical data cannot be directly used to identify historical patent locations.

To address this problem, I built a historical geographical database covering both East and West Germany. It includes municipalities, localities, districts, historical place names, administrative codes and available records of administrative changes.

I use the administrative boundaries at the end of 1989 as a common geographical reference, while also keeping the administrative affiliation at the time of the patent application wherever possible.

For example, a municipality might have belonged to one district in 1955 but to another district in 1989. These two administrative affiliations are recorded separately.

This allows me to preserve historical information while comparing innovation activities across different years using consistent geographical units.

## 4. Geographical Extraction Rules and OCR Correction

In practice, I found that simply matching keywords against a geographical dictionary generated many incorrect results. Company names may contain city names, German surnames may also be place names, and historical documents often contain abbreviations, spelling mistakes and OCR errors.

I therefore separated geographical extraction from name recognition. Instead of relying on previously extracted names, I first identify potential geographical information directly from the original text and then use the surrounding context to determine its meaning and affiliation.

I used 2,000 patents in eight rounds of iterative testing. The first 1,000 patents were used to develop and refine the rules, while the remaining 1,000 were used for out-of-sample testing and further adjustments. So far, I have developed 38 extraction rules.

Some of the main rules include:

- **Country identification:** Identify country or regional codes such as DD, BRD, DE, US and CH to narrow down the geographical search.

- **Distinguishing personal names from place names:** Check whether additional words in personal names are part of a compound name or a middle name before treating them as locations. For example, Peter in Hans Peter should not automatically be recognised as a place name.

- **Distinguishing company names from addresses:** A city appearing in a company name does not necessarily indicate its actual location. Additional address information, postal codes or contextual evidence is needed.

- **Distinguishing actual locations from reference cities:** For example, in Heckershausen bei Kassel, Heckershausen is the actual location, while Kassel serves as a geographical reference.

- **Prioritising exact matching:** First match place names against the historical dictionary without changing any letters. Spelling correction and fuzzy matching are only applied when exact matching fails.

- **Resolving ambiguous place names:** Use country information, postal codes, historical administrative affiliations and nearby cities to distinguish places with identical names.

- **Considering historical administrative changes:** If a place no longer exists in the 1989 database, check whether it previously existed, was renamed or was merged into another municipality.

- **Keeping uncertain results:** When several locations are possible but there is insufficient evidence, retain the candidates and original text for further investigation.

I also found that many OCR errors repeatedly appeared across different patents, including incorrectly recognised German characters, confused letters, broken words and incorrectly merged words.

To reduce repetitive manual work, I grouped 18,736 relevant records into 5,716 unique text fragments and developed 6,072 context-specific correction mappings.

Once a recurring error has been identified and confirmed, the corresponding correction can be applied to other records with the same context. However, the same text fragment may require different corrections depending on whether it appears in a personal name, company name or address.

## 5. Current Results — 

At this stage, I have established a structured dataset containing 281,852 patents, with one row per patent publication number. Further geographical processing of the 276,139 patents in the two-source dataset has produced 1,189,226 individual and organisational records.

The current country identification rate is approximately 74.6%, the city identification rate is 38.3%, and 35.6% of patents have been matched to a municipality code (AGS).

| Indicator                     | Patents  | Share  |
|-------------------------------|----------|--------|
| Country identified            | 205,923  | 74.57% |
| At least one city identified  | 105,772  | 38.30% |
| AGS identified                | 98,207   | 35.56% |

However, since my research mainly focuses on innovation activities within Germany, calculating the city identification rate using all 276,139 patents does not fully reflect the geographical coverage relevant to my research.

After excluding 100,023 patents for which only the country was identified and no further review was considered necessary, 176,116 patents remain relevant for further investigation.

Among these, 100,255 patents (56.93%) have at least one identified German city, including locations in East Germany (DD), West Germany (BRD) and Germany (DE).

For the remaining 75,861 patents (43.07%), no city or country has been identified in 70,168 cases. Another 176 patents have only country information and still require further review. For 5,517 patents, cities have been identified, but it has not yet been confirmed whether any of them are located in Germany.

| Remaining problems                                  | Patents    |
|-----------------------------------------------------|------------|
| No city or country identified                       | 70,168     |
| Only country identified, further review required    | 176        |
| City identified, but German location not confirmed  | 5,517      |
| **Total**                                           | **75,861** |

Among these 5,517 patents, 210 contain both German and foreign country information, meaning that the relationship between the identified cities and countries still needs to be checked.

## 6. Current Problems and Next Steps 

I will gradually upload the corresponding datasets, Python scripts, extraction rules and intermediate results to GitHub so that the entire data-processing workflow can be tracked and reproduced.

However, the current geographical identification rate is still lower than I expected. I am continuing to improve it by analysing the structure of the original text fields, expanding the historical geographical database, refining context-based extraction rules and improving fuzzy matching methods.

My next step is to distinguish between two situations. In the first case, geographical information is present in the original text but has not been successfully identified because of spelling errors, OCR errors or limitations in the current extraction rules. In the second case, the original text itself does not contain address information.

For the first group, geographical coverage could potentially be improved through better extraction rules and fuzzy matching. For the second group, it may be necessary to return to the original scanned patent documents and perform targeted OCR.

Apart from geographical identification, there are still some issues regarding the reliability of the original data. Given the size of the dataset, performing OCR and manually checking more than 280,000 original patent PDFs individually is not particularly realistic in terms of time and computational costs. Therefore, my current classification and validation procedure is mainly based on the comparison between the original dataset and textpdf. I selected the 5,713 patents with discrepancies in non-title fields, which were considered more likely to contain errors, for additional OCR, rule development and cross-validation.

However, during subsequent data processing and sample checks, I found that some patents previously classified as consistent across the two sources still contained incorrect dates. This suggests that the original dataset and textpdf may share the same recognition errors. Agreement between the two sources therefore does not necessarily guarantee data accuracy.

Another problem is that patent documents from different periods do not follow a consistent layout or use standardised date labels. For example, some patents use codes (44) and (45) to indicate different publication or issue events. Some contain multiple dates, while earlier patent documents do not always use a standard numbering system.

To address these issues, I developed a set of date extraction rules. When code (44) is available, I prioritise the corresponding date. If two dates are associated with code (44), I select the earlier one. If code (44) is unavailable, I check code (45) and specific German date labels, such as “Tag der Ausgabe der Patentschrift”. For application dates, I use labels such as “Anmeldetag” or “Patentiert in der DDR ab” in earlier patent documents.

However, I cannot yet guarantee that these rules work correctly for patent documents from all periods and with all types of layouts. It is also difficult to determine individually whether similar errors exist in the remaining 276,139 patents.

Therefore, in addition to improving geographical identification, I would like to further investigate potential systematic errors in the original dataset through sampling across different periods, detecting abnormal dates, checking the logical relationship between application and publication dates, and performing targeted OCR on specific document layouts. This should also help me estimate the actual error rate of the dataset.

The main challenge at this stage is finding a reasonable balance between the size of the dataset, processing costs, data coverage and accuracy. I do not want to increase the identification rate at the cost of introducing more incorrect matches. I also need to assess whether the current data quality is sufficient for the subsequent empirical analysis.
