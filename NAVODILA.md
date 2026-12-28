# SRAKA – navodila

SRAKA iz risb DWG, tudi Inventorjevih, naredi navaden DXF, ki ga odpre vsak program.

## Prvi zagon

1. Prenesi `SRAKA.zip` in ga ves razpakiraj, na primer na namizje. Iz samega ZIP-a ne dela.
2. V mapi `SRAKA` zaženi **SRAKA.exe**. Ničesar ni treba namestiti.
3. Če Windows pokaže moder napis »Windows je zaščitil vaš računalnik«, klikni **Več informacij** in **Vseeno zaženi**.
   Napis se pokaže, ker program nima plačanega digitalnega podpisa.

## Pretvarjanje

1. V okno povleci risbe DWG ali celo mapo z njimi. Vzame tudi risbe iz podmap.
2. Pri **Ciljna mapa** izberi, kam gredo DXF. SRAKA si mapo zapomni.
3. Klikni **Pretvori**. Risbe gredo na vrsto ena za drugo. **Ustavi** ustavi takoj; risba, ki se je pretvarjala, spet čaka.
4. Na koncu klikni **Odpri ciljno mapo**.

| Datoteka | Kaj je v njej |
|---|---|
| `ime.dxf` | list, kot je na papirju; več listov je drug ob drugem |
| `ime_1-1.dxf` | vsak Inventorjev pogled v pravi velikosti [mm], z imenom |

Navadna risba DWG, brez Inventorjevih pogledov, da samo prvo datoteko. Izvirna risba ostane nespremenjena.

## Kaj pomeni stanje

| Stanje | Pomen |
|---|---|
| Pretvorjeno | vse je v redu |
| Pretvorjeno, preveri | DXF je narejen, a je nekaj treba pogledati. Podrobnosti se pokažejo, ko z miško počakaš na stanju. |
| Ni uspelo | DXF ni narejen; razlog piše spodaj |

## Pozor pri dolgih kosih

Dolg kos je na risbi včasih narisan z izpuščenim kosom. V datoteki `_1-1` je potem **prekratek** in ima ob imenu napis `BROKEN VIEW, TOO SHORT`.
Po njem ne meri in ne reži. SRAKA takega pogleda **ne prepozna vedno**, zato dolge kose vedno primerjaj z risbo.

## Imena datotek

- Če isto risbo pretvoriš še enkrat, se njen stari DXF zamenja.
- Če je v ciljni mapi že datoteka z istim imenom, ki ni iz te risbe, ostane, kot je. Nova dobi številko: `ime (2).dxf`.
