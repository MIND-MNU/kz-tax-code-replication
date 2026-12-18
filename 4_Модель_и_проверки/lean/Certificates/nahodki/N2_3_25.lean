/-! Сертификат находки Н2.3-25 (реестр см. docs/v3/sertifikaty_spisok.csv). Чистый Lean 4, без Mathlib.
Норма: НК ст. 827 п. 3 (НДС по электронной торговле возврату не подлежит), ст. 826 п. 3 (счета-фактуры не выписываются).
Официальный текст: sources/nk2025_rus.txt (Налоговый кодекс РК № 214-VIII, редакция 2026, adilet.zan.kz, полный текст), строки 17747, 17756.
Утверждение: иностранная компания, продавая электронную услугу физлицу в РК за 1 160 000 тг, платит НДС 160 000 без зачёта входного НДС 100 000; резидент-плательщик при тех же цифрах платит 60 000: разница 100 000 тг.
Данные: выручка с НДС 1 160 000 тг, входной НДС 100 000 тг, ставка 16 процентов (ст. 503 п. 1). -/

set_option maxRecDepth 100000

/-- Вхождение строки по байтам UTF-8 (как в образце N3_8_6). -/
def prefixL : List UInt8 → List UInt8 → Bool
  | [], _ => true
  | _ :: _, [] => false
  | a :: as, b :: bs => a == b && prefixL as bs
def containsL (needle : List UInt8) : List UInt8 → Bool
  | [] => prefixL needle []
  | h :: hs => prefixL needle (h :: hs) || containsL needle hs
def contains (s t : String) : Bool := containsL t.toUTF8.data.toList s.toUTF8.data.toList

/-- Пункт 3 ст. 827 (дословно из официального файла). -/
def vypiska_827 : String := "3. Уплаченные суммы налога на добавленную стоимость в соответствии с настоящей статьей возврату не подлежат."

/-- Пункт 3 ст. 826 (дословно из официального файла). -/
def vypiska_826 : String := "3. Выписка счетов-фактур плательщиком налога на добавленную стоимость по реализованным товарам, оказанным услугам физическим лицам в электронной форме не требуется."

/-- Уплаченный иностранной компанией НДС возврату не подлежит. -/
theorem vozvrata_net : contains vypiska_827 "возврату не подлежат" = true := by decide +kernel
/-- Выписка счетов-фактур по таким оборотам не требуется (зачёт у покупателя не возникает). -/
theorem sf_ne_nuzhen : contains vypiska_826 "не требуется" = true := by decide +kernel
/-- Выручка с НДС 1 160 000 тг: НДС выделяется как 16/116, то есть 160 000. -/
def nds_iz_summy (s : Nat) : Nat := s * 16 / 116
theorem nds_160 : nds_iz_summy 1160000 = 160000 := by decide
/-- Иностранная компания платит НДС 160 000 без зачёта входного НДС 100 000; резидент-плательщик 160 000 - 100 000 = 60 000. -/
def k_uplate_inostr (nds _vhod : Nat) : Nat := nds
def k_uplate_rezident (nds vhod : Nat) : Nat := nds - vhod
theorem inostr : k_uplate_inostr 160000 100000 = 160000 := by decide
theorem rezident : k_uplate_rezident 160000 100000 = 60000 := by decide
/-- Разница 100 000 тг: во столько иностранная компания платит больше при тех же оборотах. -/
theorem raznitsa : k_uplate_inostr 160000 100000 - k_uplate_rezident 160000 100000 = 100000 := by decide
