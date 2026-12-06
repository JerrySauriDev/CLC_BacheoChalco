# Cuando la calle cuesta: La ciencia de datos en el impacto social
# Bacheo Inteligente | UNRC - Unidad Académica Chalco
# Licenciatura en Ciencias de Datos para Negocios | Edición académica V6.0
# Punto de entrada: configura la página y conecta la interfaz con los módulos del proyecto.

import streamlit as st

# Configuración de la página
st.set_page_config(
    page_title = "Cuando la calle cuesta | Chalco",
    page_icon = "🛣️",
    layout = "wide", # Para que la aplicación ocupe todo el ancho de la ventana
    initial_sidebar_state = "collapsed", # Para que la barra lateral esté colapsada al inicio
)

from bacheo.ui.estilos import CSS 
from bacheo.ui.portal import iniciar_portal

st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True) # Se aplica el CSS personalizado para la aplicación
iniciar_portal() # Se inicia el portal de la aplicación
