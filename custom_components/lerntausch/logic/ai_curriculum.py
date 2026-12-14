# ruff: noqa: E501 -- one line per Fach and grade band reads best as data
"""
Compact curriculum hints for the task generator, per Fach and class.

A local language model cannot look anything up, so the generator hands it the
frame a German school year sets: the competence areas of the KMK
Bildungsstandards (Primarstufe, Mittlerer Schulabschluss) and the usual topics
of the grades, condensed to one line per Fach and grade band. They are a
**frame**, not a Lehrplan of one Land: the parent's free text names the Land,
the textbook chapter or the topic of the week, and wins.

The hints are written in German on purpose: they describe the German school
system; the generator asks for the tasks in the language the parent picked.
"""

from __future__ import annotations

__all__ = ["GENERATOR_LANGUAGES", "GENERATOR_SUBJECTS", "curriculum_hint", "language_name"]

#: The Faches the generator offers, by key (the panel translates the keys).
GENERATOR_SUBJECTS: tuple[str, ...] = (
    "math", "german", "english", "french", "latin", "spanish",
    "science", "biology", "physics", "chemistry", "geography", "history",
)

#: The languages the generator can write tasks in: code -> English name.
GENERATOR_LANGUAGES: dict[str, str] = {
    "de": "German", "en": "English", "fr": "French", "es": "Spanish", "it": "Italian",
    "nl": "Dutch", "pl": "Polish", "tr": "Turkish", "uk": "Ukrainian", "ar": "Arabic",
}

# (first class, last class, hint)
_HINTS: dict[str, tuple[tuple[int, int, str], ...]] = {
    "math": (
        (1, 2, "Zahlenraum bis 20 bzw. 100, Plus und Minus, Verdoppeln/Halbieren, Formen, Geld und Uhr."),
        (3, 4, "Zahlenraum bis 1000/1 Million, Einmaleins, schriftliche Rechenverfahren, Größen (Länge, Gewicht, Zeit), Sachaufgaben."),
        (5, 6, "Natürliche Zahlen, Teilbarkeit, Brüche und Dezimalzahlen, Größen und Einheiten, Flächen und Umfang, Winkel."),
        (7, 8, "Prozent- und Zinsrechnung, rationale Zahlen, Terme und Gleichungen, Zuordnungen, Dreiecke, Wahrscheinlichkeit."),
        (9, 10, "Lineare und quadratische Funktionen, Gleichungssysteme, Potenzen und Wurzeln, Pythagoras, Körper, Trigonometrie."),
        (11, 12, "Analysis (Ableitung, Integral), Vektoren und analytische Geometrie, Stochastik."),
    ),
    "german": (
        (1, 2, "Buchstaben und Laute, Silben, Groß- und Kleinschreibung, einfache Wörter richtig schreiben."),
        (3, 4, "Wortarten (Nomen, Verb, Adjektiv), Zeitformen, Satzglieder Subjekt/Prädikat, Rechtschreibstrategien, Wortfamilien."),
        (5, 6, "Wortarten, Satzglieder, Zeitformen, Kommasetzung bei Aufzählungen, Groß-/Kleinschreibung, das/dass."),
        (7, 8, "Aktiv/Passiv, Konjunktiv, Haupt- und Nebensätze, Kommaregeln, Fremdwörter, literarische Begriffe."),
        (9, 12, "Satzbau und Zeichensetzung, rhetorische Mittel, Epochen und Gattungen, Fachbegriffe der Textanalyse."),
    ),
    "english": (
        (1, 4, "Grundwortschatz (Farben, Zahlen, Tiere, Familie, Schule), einfache Sätze."),
        (5, 6, "GER A1: Wortschatz Alltag, simple present/past, Fragen mit do/does, Plural, Possessivbegleiter."),
        (7, 8, "GER A2: present perfect, going-to-future, Steigerung, if-Sätze Typ 1, unregelmäßige Verben."),
        (9, 12, "GER B1/B2: Passiv, indirekte Rede, if-Sätze Typ 2/3, Relativsätze, Wortschatz zu Gesellschaft und Medien."),
    ),
    "french": (
        (5, 7, "GER A1: Begrüßung, Zahlen, Familie, être/avoir, Verben auf -er, Artikel, Verneinung."),
        (8, 10, "GER A2/B1: passé composé, futur composé, Objektpronomen, unregelmäßige Verben, imparfait."),
        (11, 12, "GER B1/B2: subjonctif, Relativpronomen, Landeskunde."),
    ),
    "latin": (
        (5, 7, "Deklinationen (a-, o-, konsonantische), Konjugationen im Präsens/Perfekt, Grundwortschatz."),
        (8, 12, "AcI, Partizipien, Ablativus absolutus, Konjunktiv, Stilmittel, römische Geschichte und Kultur."),
    ),
    "spanish": (
        (6, 8, "GER A1: Begrüßung, Zahlen, ser/estar, regelmäßige Verben, Artikel, Fragewörter."),
        (9, 12, "GER A2/B1: pretérito indefinido/imperfecto, Pronomen, subjuntivo, Landeskunde."),
    ),
    "science": (
        (1, 4, "Sachunterricht: Pflanzen und Tiere, Körper und Gesundheit, Wetter und Jahreszeiten, Wasser, Verkehr, Heimat."),
        (5, 12, "Naturwissenschaften: Stoffe und Eigenschaften, Energie, Lebewesen, Ökosysteme, einfache Experimente."),
    ),
    "biology": (
        (5, 6, "Säugetiere, Vögel, Pflanzenbau, Sinnesorgane, Ernährung, Angepasstheit."),
        (7, 10, "Zelle, Fotosynthese, Ökosysteme, Mensch (Organe, Immunsystem), Genetik, Evolution."),
        (11, 12, "Molekulargenetik, Neurobiologie, Stoffwechsel, Ökologie, Evolution."),
    ),
    "physics": (
        (5, 7, "Magnetismus, Licht und Schatten, Temperatur, einfache Stromkreise, Schall."),
        (8, 10, "Mechanik (Kraft, Geschwindigkeit, Energie), Elektrizitätslehre (Ohmsches Gesetz), Optik, Atome."),
        (11, 12, "Felder, Schwingungen und Wellen, Quantenphysik, Relativität."),
    ),
    "chemistry": (
        (7, 8, "Stoffe und Stoffeigenschaften, Trennverfahren, chemische Reaktion, Elemente und Verbindungen."),
        (9, 10, "Atombau, Periodensystem, Ionen- und Elektronenpaarbindung, Säuren und Basen, Redox."),
        (11, 12, "Organische Chemie, Gleichgewichte, Kinetik, Elektrochemie."),
    ),
    "geography": (
        (3, 4, "Himmelsrichtungen, Karten lesen, Bundesländer, Heimatregion."),
        (5, 6, "Deutschland und Europa (Länder, Hauptstädte, Flüsse, Gebirge), Gradnetz, Kontinente und Ozeane."),
        (7, 10, "Klimazonen, Naturräume der Erde, Plattentektonik, Bevölkerung, Wirtschaftsräume, Globalisierung."),
        (11, 12, "Raumanalyse, Stadtentwicklung, Ressourcen, nachhaltige Entwicklung."),
    ),
    "history": (
        (5, 6, "Ur- und Frühgeschichte, Ägypten, Griechenland, Römisches Reich."),
        (7, 8, "Mittelalter, Entdeckungen, Reformation, Absolutismus, Französische Revolution."),
        (9, 10, "Industrialisierung, Kaiserreich, Erster Weltkrieg, Weimarer Republik, NS-Zeit, Zweiter Weltkrieg, deutsche Teilung und Einheit."),
        (11, 12, "Moderne Weltgeschichte, Europa nach 1945, Demokratie und Diktatur im Vergleich."),
    ),
}


def curriculum_hint(subject: str, grade: int) -> str:
    """Return the hint of a Fach for one class, or an empty string."""
    for first, last, hint in _HINTS.get(subject, ()):
        if first <= grade <= last:
            return hint
    return ""


def language_name(code: str) -> str:
    """Return the English name of a language code (the code itself when unknown)."""
    return GENERATOR_LANGUAGES.get(code, code)
