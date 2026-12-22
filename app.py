"""Lokalny analizator katalogów produktów. Uruchom przez streamlit run app.py."""
import csv
import io
import xml.etree.ElementTree as ET
from hashlib import sha256

import pandas as pd

DEMO = """SKU;Produkt;Kategoria;Cena;Stan
0001; Kubek 300 ml ;Ceramika;39,90;15
0002;Talerz;Ceramika;49,00;0
0001;Kubek 300 ml;Ceramika;39,90;15
0003;Dzbanek;;129,90;4
0004;Lniana serweta;Tekstylia;25,00;
0005;Bieżnik;Tekstylia;;8
0006;Świeca sojowa; ;59,90;7
0002;Talerz;Ceramika;49,00;0
"""
SEPS = {"Auto": None, "Średnik": ";", "Przecinek": ",", "Tabulator": "\t", "Kreska |": "|"}


def read_catalog(data, encoding="utf-8-sig", sep=None):
    text = data.decode(encoding)
    if any(ord(c) < 32 and c not in "\r\n\t" or c in "\ufffe\uffff" for c in text):
        raise ValueError("Niedozwolone znaki. Sprawdź kodowanie pliku.")
    if sep is None:
        try:
            sep = csv.Sniffer().sniff(text[:16384], delimiters=";,\t|").delimiter
        except csv.Error:
            sep = max(";,\t|", key=lambda s: len(next(csv.reader(io.StringIO(text), delimiter=s), [])))
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=sep, strict=True)
    header = [s.strip() for s in next(reader, [])]
    if not header or not all(header) or len(set(header)) != len(header):
        raise ValueError("Pierwszy wiersz musi zawierać unikalne, niepuste nazwy kolumn.")
    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"Wiersz kończący się w linii {reader.line_num} ma "
                             f"{len(row)} pól zamiast {len(header)}. Sprawdź separator.")
        rows.append(row)
    if not rows:
        raise ValueError("Brak danych pod nagłówkiem.")
    return pd.DataFrame(rows, columns=header, dtype="string"), sep


def clean(df, trim=True, dedup=True, columns=(), replacement="Brak danych"):
    work = df.apply(lambda col: col.str.strip()) if trim else df.copy()
    work = work.replace(r"^\s*$", pd.NA, regex=True)
    mask = work.duplicated() if dedup else pd.Series(False, index=df.index)
    kept = work.loc[~mask].copy()
    counts = kept.isna().sum()
    for col in columns:
        kept[col] = kept[col].fillna(replacement)
    report = pd.DataFrame({"Kolumna": df.columns, "Puste po usunięciu kopii": counts.values,
                           "Uzupełnione": (counts - kept.isna().sum()).values,
                           "Puste na końcu": kept.isna().sum().values,
                           "Unikalne wartości": kept.nunique().values})
    return kept.reset_index(drop=True), df.loc[mask], report


def export(df, fmt, sep):
    if fmt == "CSV":
        return df.to_csv(index=False, sep=sep, lineterminator="\r\n").encode("utf-8-sig")
    if fmt == "JSON":
        return df.to_json(orient="records", force_ascii=False, indent=2).encode()
    root = ET.Element("products")
    for row in df.itertuples(index=False, name=None):
        product = ET.SubElement(root, "product")
        for key, value in zip(df.columns, row):
            field = ET.SubElement(product, "field", name=key)
            if pd.notna(value):
                field.text = value
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    import streamlit as st

    st.set_page_config(page_title="Katalog · CSV Cleaner", page_icon="📦", layout="wide")
    st.caption("E-COMMERCE   /   CSV CLEANER")
    st.title("Porządki w katalogu produktów")
    st.write("Wczytaj eksport ze sklepu, sprawdź zmiany i pobierz gotowy katalog.")
    source, settings = st.columns([2, 1])
    with source:
        upload = st.file_uploader("Plik z produktami", type=["csv"])
        if upload is None:
            st.caption("Poniżej widzisz dane demonstracyjne. Wgraj CSV, aby zastąpić przykład.")
            st.download_button("Pobierz przykład CSV", DEMO.encode("utf-8-sig"), "produkty.csv", "text/csv")
    with settings:
        delimiter = st.selectbox("Separator", list(SEPS), disabled=upload is None)
        encoding = st.selectbox("Kodowanie", ["UTF-8", "Windows-1250", "ISO-8859-2"],
                                disabled=upload is None)
    data = DEMO.encode() if upload is None else upload.getvalue()
    codec = {"UTF-8": "utf-8-sig", "Windows-1250": "cp1250", "ISO-8859-2": "iso8859-2"}
    try:
        df, sep = read_catalog(data, codec[encoding] if upload else "utf-8-sig",
                               SEPS[delimiter] if upload else ";")
    except UnicodeDecodeError:
        st.error("Nie udało się odczytać znaków. Wybierz inne kodowanie.")
        return
    except (ValueError, csv.Error) as err:
        st.error(f"Błąd CSV — {err}")
        return
    if len(df.columns) == 1:
        st.warning("Wykryto jedną kolumnę. Sprawdź separator przed eksportem.")
    name = next(label for label, char in SEPS.items() if char == sep)
    st.caption(f"{len(df)} wierszy  ·  {len(df.columns)} kolumn  ·  {name}")
    with st.container(border=True):
        st.subheader("Reguły czyszczenia")
        left, right = st.columns(2)
        with left:
            trim = st.checkbox("Usuń spacje na brzegach pól", True)
            dedup = st.checkbox("Usuń identyczne wiersze", True)
            st.caption("Zostaje pierwsze wystąpienie. Różne warianty tego samego SKU zostają.")
        with right:
            columns = st.multiselect("Uzupełnij braki w kolumnach", df.columns.tolist(),
                                     default=["Kategoria"] if upload is None else [],
                                     key=sha256(data).hexdigest()+encoding+delimiter+str(upload is None))
            value = st.text_input("Wartość zastępcza", "Brak danych", disabled=not columns).strip()
            if columns and not value:
                st.warning("Wpisz wartość zastępczą lub odznacz kolumny.")
                return
    result, removed, report = clean(df, trim, dedup, columns, value)
    for box, label, count in zip(st.columns(4),
                                 ["Wiersze po zmianach", "Usunięte kopie", "Uzupełnione pola", "Pozostałe braki"],
                                 [len(result), len(removed), report["Uzupełnione"].sum(), result.isna().sum().sum()]):
        box.metric(label, int(count), border=True)
    for tab, frame in zip(st.tabs(["Po zmianach", "Oryginał", "Usunięte kopie", "Statystyki kolumn"]),
                          [result, df, removed, report]):
        with tab:
            if frame.empty:
                st.caption("Nie usunięto żadnego wiersza.")
            else:
                st.dataframe(frame.head(500), hide_index=True, width="stretch")
                if len(frame) > 500:
                    st.caption("Podgląd obejmuje pierwsze 500 pozycji. Eksport zawiera cały wynik.")
    st.subheader("Eksport katalogu")
    fmt = st.radio("Format pliku", ["CSV", "JSON", "XML"], horizontal=True)
    mime = {"CSV": "text/csv", "JSON": "application/json", "XML": "application/xml"}
    st.download_button(f"Pobierz {fmt}", export(result, fmt, sep),
                       "produkty_clean."+fmt.lower(), mime[fmt], type="primary")
    st.caption("CSV zachowuje separator wejściowy. W arkuszu importuj SKU i EAN jako tekst.")


if __name__ == "__main__":
    main()
