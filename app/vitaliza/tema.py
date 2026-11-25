"""Tokens da marca Vitaliza usados em Python (a CSS vive em `custom.css`; os valores seguem `Marca Vitaliza/vitaliza.css`)."""

# tema claro ("mesa de controle"): marca + cores de dado (nunca misturar com persona)
C = {"vital": "#00C389", "vital_strong": "#007653", "vital_soft": "#D6F6E9", "pulso": "#FF5A47", "sol": "#FFC83D",
     "asfalto": "#0D1B2A", "ink": "#0D1B2A", "muted": "#4A5A68", "line": "#DCE3DF", "surface": "#F5F8F6",
     "raised": "#FFFFFF", "retencao": "#00876A", "risco": "#C43B15", "valor": "#3A5BD9", "neutro": "#8A939C"}

# palco escuro (só o painel do pelotão): contrastes medidos sobre #0B1622 (DIRECAO_DE_ARTE §2.2)
PALCO = {"fundo": "#0B1622", "painel": "#13212F", "borda": "#24364A", "texto": "#EEF3F1", "texto2": "#A9B8C4",
         "vital": "#1FD69B", "sol": "#FFD25E", "pulso": "#FF7563", "valor": "#7C96FF", "neutro": "#7F93A3", "apagado": "#5C7183"}

# faixa de risco (tercis do score dentro do público) -> (texto, fundo)
FAIXA = {"alta": ("#C43B15", "#FBE7E1"), "média": ("#7A5600", "#FFF3D6"), "baixa": ("#00876A", "#DDF3EA")}
