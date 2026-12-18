# Abstracts in English for reports/v4 (publication 2, item Т-20)

Translation of each report's own summary (question and short answer, or status line). No new claims are added. Where a report says its result is not verified against external data, the abstract says so. Auditors are off until 21:00 on 08.12.2026, so every item is marked "awaits audit" in the journal. Figures are copied from the reports; the reports and their CSV files govern.

Files without a section structure (fig/README.md, viz/README.md) are not abstracted.

## arenda.md (12.8a): flat landlord by ownership form

The report compares the burden of an individual, a sole proprietor (simplified or general regime) and an LLP (simplified declaration or general regime) renting out a flat. For a 10 million tenge flat rented for 600,000 tenge a year, the burden is 11.9% of rent for an individual and 16.7% for an LLP on the simplified declaration, rising to 43.0% for an LLP on the general regime and 56.6% for a sole proprietor on the general regime. For a 160 million tenge flat, an individual pays 19.0%. The result is not checked against market data (item 12.8b).

## avtoperevozchik.md (12.12): cross-border carrier, zero rate, fuel VAT, vehicle tax

For a trip of 1,000,000 tenge without VAT, export, import and transit carriage is taxed at the zero rate, so the 80,000 tenge input VAT remains as an excess to be refunded. A domestic leg is taxed at 16%, and the customer pays 1,160,000 tenge instead of 1,000,000 for the same load and route (finding N4.12-1). A truck with 30 million tenge of annual revenue accumulates an excess of 2,400,000 tenge a year at the zero rate. The result is not verified: there are no data on revenues, costs or refund periods, and the EAEU norms are not in sources/.

## emtr.md (12.T6): effective tax rates on investment, Kazakhstan

The report computes marginal (EMTR) and average (EATR) effective tax rates with the Devereux-Griffith method, as presented by Hanappi (2018), using the Tax Code parameters through the core nk/. Under the general regime, buildings and machinery face 14.5-14.6%, below the median of the 36 countries in the Hanappi table. The method was checked on Slovakia 2015: 24 of 27 figures matched to 0.1 percentage points. Debt and acquired R&D were not reproduced; the reasons are in docs/v4/metodika.md.

## etalon.md (12.T10b-v): official tax-authority examples as benchmarks

The question is whether published examples of tax-authority forms (2018-2022, under the 2017 Code) can serve as benchmarks for the model. One example was entered: form 910.00 for 2019 (sole proprietor, 24 employees, income 55,000,000 tenge), whose four lines the core reproduces from the 2017 text. There is no benchmark under the 2025 Code, because the rate changed from 3% to 4% and the employee adjustment was removed (finding N4.T10-1). No official examples with figures were found for forms 100.00, 200.00, 220.00 or 300.00. The social-tax lines of the example are not verified, because the 2019 edition of the Social Code is not in the sources.

## fari.md (12.T7): IMF FARI method, typical oil, gold and copper field

Status: the method is not verified, because the published figures of the original were not reproduced, and the Kazakhstan calculation is not checked against data. For oil under base assumptions, the model gives state taxes larger than the project's whole pre-tax cash flow (AETR 126%), because the 2027 extraction tax in art. 778 applies to gross revenue. The finding depends on assumptions F-14 to F-18, which have no source. For gold at 2,800 dollars an ounce, the state's share is about 37% under the report's assumptions.

## it_hub.md (12.10): IT company with foreign clients, Astana Hub participant

For sales of 100,000,000 tenge a year, an Astana Hub participant pays 12.2% of the price, against 26.5% on the general regime and 20.3% on the simplified regime. Its corporate income tax is reduced by 100% (art. 739 p. 1) and its VAT is exempt (art. 474 p. 34). Maintenance of software is supplied at the buyer's location and carries no VAT, while custom development is not in the list, and the burden is 36.8% of the price, including 13,793,103 tenge of VAT (findings N4.10-1 and N4.10-2, choice R4.10-1). The result is not verified: there are no data on the cost structure or the form shares of IT companies.

## marketplace.md (12.6a): seller to individuals, resident and foreign internet company

For the same sale to an individual, the report compares the tax payable by a self-employed person, a sole proprietor, an LLP (both regimes) and a foreign company. A foreign company pays VAT from the first tenge: 13.8% of the price under option B of choice R4.6-1 (16% under option A). A resident seller pays between 3.5% and 34.5% of the price, depending on its form and turnover. The calculation excludes costs, and external data on marketplace shares and commissions were not used.

## maslihaty_net_sverka.md (12.V8): check of "NO" rows in the regional council rate map

Of 36 "NO" rows in the council model, 31 were correct. Five were wrong: the rate was written in words or as "50%", and the model did not find the number, so their flags were corrected to "yes". Of the four unrecognised decisions, the Ayagoz land-tax decision (G25FE30523M) was not added, because it needs a breakdown by settlement. The Ridder decision (G25VD00338M) applies from 01.01.2027, so it does not apply in 2026.

## maslihaty_proverka.md (12.V8b): council rates for the simplified declaration (art. 726)

All 60 decisions in the model that carry a number under art. 726 were checked against the text published on cdb.kz on 07.12.2026. Of these, 57 matched the model completely (value, date and number); three have caveats. The land tax (art. 582) and the property tax (art. 602) were not checked, because their texts are not openly available. A regional map is therefore not built, and item 12.V8b remains partial.

## medicina.md (12.11): clinic VAT, exemption and reduced rate

For a clinic with 100 million tenge of revenue, the exemption for services paid under mandatory health insurance (art. 474 p. 28) is never worse than taxation: any excess input VAT is carried forward, not refunded (art. 510 p. 1). The break-even share of costs with VAT is 29.8% in 2026 and 56.8% in 2027, above which taxation and exemption give the same result. The reduced rate is 5% in 2026 and 10% from 2027 (art. 503 p. 2). The result is not verified: there are no lists of drugs and medical products, and no data on clinic cost structure or the share of mandatory insurance in revenue.

## mezhdunarodnye_testy.md (stage 12.T): international tests

The report collects international tests as they are completed. Section 12.T3 uses the OECD Taxing Wages data for 38 countries and eight household types. The OECD method was checked by reproducing the published components to a tolerance of 1e-4, which checks the definition, not our calculation. Other sections (12.T9, 12.T4, 12.T5, 12.T3b, 12.T2, 12.T8 partial, 12.T7, 12.T11 partial) are described in the report itself, and this abstract does not summarise them.

## ndsimport.md (12.2a): VAT on imports and refund to importers, schemes

For an import of 1,000,000 tenge without VAT (input VAT 160,000 tenge, cost of money 16%), the cost of money depends on the scheme. Equipment on the list costs nothing; raw materials from third countries sold in Kazakhstan cost 7,294 tenge over 104 days; export under the general refund procedure costs 11,993 tenge over 171 days; the simplified refund costs 8,066 tenge over 115 days. The calculation is on the core (nk/applied/impvat, 10 tests). Facts and sectors (items 12.2b and 12.2c) were still in progress.

## pererabotchik.md (12.5): processor with imported raw materials

The model assumes raw materials of 1,200,000,000 tenge a year in monthly shipments, import VAT of 192,000,000 tenge, a cost of money of 16% and a mark-up of 30%. The frozen balance is the cost of money divided by the rate, and the average term is the frozen balance times 365 divided by all import VAT. The calculation is on the core (nk/applied/pererabotchik, 7 tests) and reflects comment G4-30 on the calendar and the simplified procedure. There are no market data, so the conclusion is not verified.

## selhoz.md (12.4): agricultural producer burden by legal form

The report compares a grain, meat or milk producer as a peasant farm on the special regime, a farm on the general regime, an LLP on the general regime, an agricultural cooperative and an LLP on the simplified regime. Prices, cost shares and wages are assumptions, so the conclusion is not verified. For grain with 100 million tenge of revenue and three workers, the peasant farm on the special regime bears 13.25% of revenue (13,251 tenge per tonne). In the default variant the net VAT burden is negative, because the additional credit under art. 490 p. 4 exceeds the other taxes.

## stroitelstvo.md (12.7): construction contractor on a state contract

For a contract of 100,000,000 tenge without VAT, with 12 monthly acts and 50% of costs carrying VAT, the contractor accrues 16,000,000 tenge, offsets 6,800,000 and owes 9,200,000 tenge. An advance does not create turnover, because turnover arises on the date of the act (art. 460 p. 3). The quarterly payment deadline (art. 506) produces a cash gap when acts fall in the later months of a quarter. The result is not verified: there are no data on the payment terms of state customers or on the contractors' cost structure.

## vozvrat_otrasli.md (12.3): VAT refund to exporters of metals, oil and gas, uranium, chemicals

Status: not done. Open sources contain no breakdown of VAT refunds by these sectors, only totals for all sectors. The total refunded to exporters in 2019-2024 is 4,666.4 billion tenge, and for 2024 it is 1,216 billion tenge (press citing the tax authority, 14.04.2025). No sector calculation has been made, because there is no sector figure to put into the model.

## zerno.md (12.1.4): grain and flour export, combined effect and order of measures

The calculation is on the core nk/ with assumptions on routes, prices, flows, elasticity and shares of the gain. The assumptions are not checked against sources, so the conclusion is "not verified". The direction and order of effects are stable across the sensitivity table, but the absolute figures are not. Shortening the VAT refund from 180 to 30 days is a small measure, about 118 tenge per tonne, on the existing flow of 6.8 million tonnes a year.

## zerno_zagranica.md (12.1.3): infrastructure abroad for grain exports

Net present value before taxes is taken as an assumption, and taxes are not calculated in this item. A Kazakhstan resident investor pays 20% corporate income tax on income from a foreign object, with credit for foreign tax under art. 346. Transhipment fees are deducted at once, and the capital cost is recovered through depreciation later. After this tax, renting gains more than buying, and the conclusion "renting is better" does not change.

## zoloto.md (12.9): medium-sized gold producer

Example: 50,000 ounces, costs of 1,600 dollars an ounce, exchange rate 500 tenge. At a price of 2,800 dollars, the subsoil tax is 5.25 billion tenge and corporate income tax 4.95 billion, 14.6% of revenue in total. The extraction tax rate is a step function applied to the whole value (art. 781 p. 1 p. 3), so a price rise of 0.01 dollars cuts net profit by 279.8 million tenge (finding N4.9-1). After 2026 the royalty does not depend on price: 7% for metal, 10% for concentrate, 13% for ore. All prices, costs and volumes are assumptions, so the conclusion is not verified.
