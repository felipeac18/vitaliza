"""Paleta da marca e tema Altair da Vitaliza."""
import altair as alt

C = {"vital": "#00C389", "vital_strong": "#007653", "vital_soft": "#D6F6E9", "pulso": "#FF5A47", "sol": "#FFC83D",
     "asfalto": "#0D1B2A", "ink": "#0D1B2A", "muted": "#4A5A68", "line": "#DCE3DF", "surface": "#F3F6F4",
     "raised": "#FFFFFF", "retencao": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9", "neutro": "#8A939C"}


def registrar():
    """Registra e ativa o tema Altair da marca."""
    @alt.theme.register("vitaliza", enable=True)
    def _tema():
        return alt.theme.ThemeConfig({"config": {
            "background": "transparent", "font": "Archivo",
            "title": {"font": "Archivo", "fontSize": 16, "fontWeight": 700, "color": C["ink"], "anchor": "start",
                      "subtitleColor": C["muted"], "subtitleFontSize": 13, "subtitlePadding": 4, "offset": 12},
            "axis": {"labelColor": C["muted"], "titleColor": C["muted"], "labelFontSize": 12, "titleFontSize": 12,
                     "gridColor": "#E8EEEA", "domainColor": C["line"], "tickColor": C["line"], "labelLimit": 260},
            "legend": {"labelColor": C["ink"], "titleColor": C["muted"], "labelFontSize": 12, "orient": "bottom"},
            "view": {"stroke": None},
            "locale": {"number": {"decimal": ",", "thousands": ".", "grouping": [3], "currency": ["R$ ", ""]}}}})
