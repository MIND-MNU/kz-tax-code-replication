R, T = "nk/subsoil/royalty.py", "tests/test_royalty.py"
RULES = {
 ("790", "1"): ("код", f"{R} is_payer, chapter_active (глава с 1.1.2027); {T}", ""),
 ("790", "2"): ("код", f"{R} is_payer (sells_minerals), royalty; {T}", ""),
 ("790", "3"): ("код", f"{R} confirmed_by_lab; {T}", "перечень лабораторий и порядок подтверждения: акт уполномоченного органа, не в sources"),
 ("791", "1"): ("код", f"{R} is_payer; {T}", "граница 31.12.2026: Н2-4-22"),
 ("791", "2"): ("код", f"{R} is_payer (artisan_license, uranium_production_contract); {T}", ""),
 ("792",): ("код", f"{R} royalty, product_value (физический объём реализованного по каждому попутному ПИ); {T}", ""),
 ("793", "1"): ("код", f"{R} product_value; {T}", ""),
 ("793", "2"): ("код", f"{R} product_value (exchange_price); {T}", ""),
 ("793", "3"): ("отсылка", "дата реализации по МСФО и бухгалтерскому законодательству: входом", "дата определяет период, сумма не меняется"),
 ("793", "4"): ("код", f"{R} correction_period; {T}", ""),
 ("794",): ("код", f"{R} RATES, royalty; {T}", ""),
 ("795",): ("код", f"{R} payment_due (период - квартал); {T}", ""),
 ("796",): ("код", f"{R} payment_due; {T}", ""),
 ("797",): ("код", f"{R} return_due; {T}", ""),
}
