# MIND · Replication materials

**Aslan Tukiyev**<br>
Professor, Department of Public Law, Maqsut Narikbayev University<br>
Candidate of Legal Sciences, academic title of Docent (Associate Professor)

*The Tax Code of the Republic of Kazakhstan as an Executable Model. Formal Verification of 7,938 Provisions and Applied Studies of the Tax Burden.* Revision 5, December 2026.

[Russian guide](README.md) · [Certificate index](CERTIFICATES.md) · [Machine-readable index](certificates.csv) · [Certificate volume, Russian](2_Том_В_сертификаты/Prilozhenie_V_sertifikaty.pdf) · [English manuscript](4_Модель_и_проверки/publikaciya1/red5/en/statya_red5_en.md)

Select **Code → Download ZIP**, extract the archive and open [index.html](index.html#en) in a browser to search by ID or keyword. The language switch changes the Appendix A text and displays the matching page in the respective MIND report layout. The identifiers use Cyrillic Н, corresponding to N in the English paper. Follow the page link to the certificate volume, then compare the cited legal text, Lean file and any listed audit record. There are 534 entries and 513 distinct proof files. Some findings share a proof. The mathematical claim and its legal interpretation require separate review.

## Working with the data

- [Model](4_Модель_и_проверки/nk/), [independent implementation](4_Модель_и_проверки/indep/), [tests](4_Модель_и_проверки/tests/) and [Lean proofs](4_Модель_и_проверки/lean/).
- [Source texts](4_Модель_и_проверки/sources/), [external data sources](4_Модель_и_проверки/docs/v4/istochniki.csv) and [assumptions](4_Модель_и_проверки/docs/v4/dopushcheniya.csv).
- [Synthetic population](4_Модель_и_проверки/data/population/) and [calibration](4_Модель_и_проверки/data/calibration/). The base sample covers 2,000 households and 1,000 entities. The additional sample contains 1,200 households and 800 entities. Count distinct hh_id values in the household files.
- [Stage 11 report](4_Модель_и_проверки/reports/v3/itog.md), [applied studies](4_Модель_и_проверки/reports/v4/) and [calculation outputs](4_Модель_и_проверки/data/results/).

Run `python3 verify.py` from the repository root with Python 3.10 or later. It checks the delivered files against SHA-256 hashes, resolves index paths and counts population identifiers. This does not test the underlying scientific claims or run the model.

The author's instructions for [Part I](4_Модель_и_проверки/README_REPRODUCE.md) and [Part II](4_Модель_и_проверки/README_REPRODUCE_v4.md) assume the model subdirectory as the working directory. This snapshot lacks the original development history, the Catala package, external methodology documents and six test files cited in the volume. The final CSV column lists the missing tests. The external source for Н4.T4-1 is chapter 8 of the World Bank B-READY Methodology Handbook, second edition. The browser check retains the supplied .js.txt suffix.

© 2026 Aslan Tukiyev. See the [author’s licence notice](LICENSE.md) and [MIT licence for code](4_Модель_и_проверки/LICENSE). The archive adds guides, indexes and integrity checks. The supplied research files retain their original contents.
