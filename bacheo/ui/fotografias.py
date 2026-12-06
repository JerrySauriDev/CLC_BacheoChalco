"""Captura opcional de fotografías desde galería o cámara.
No guarda ni publica imágenes por sí mismo.
"""
import streamlit as st

def elegir_fotografia(clave: str, *, titulo: str = 'Fotografía (opcional)'):
    """Ofrece archivo o cámara sin saturar el formulario en teléfono."""
    modo = st.pills(
        titulo,
        ['Sin foto', 'Subir foto', 'Tomar foto'],
        default='Sin foto', selection_mode='single',
        key=f'{clave}_modo',
        help='Puedes continuar sin fotografía. La imagen requiere revisión antes de publicarse.',
    )
    foto = None
    if modo == 'Subir foto':
        foto = st.file_uploader(
            'Elegir imagen de la galería o del equipo',
            type=['jpg', 'jpeg', 'png', 'webp'],
            key=f'{clave}_archivo',
            help='JPG, PNG o WEBP. Máximo 6 MB.',
        )
    elif modo == 'Tomar foto':
        foto = st.camera_input(
            'Tomar fotografía',
            key=f'{clave}_camara',
            help='Selecciona manualmente la cámara frontal o trasera si tu navegador ofrece esa opción.',
        )
    if foto is not None:
        if len(foto.getvalue()) > 6 * 1024 * 1024:
            st.error('La fotografía supera el límite de 6 MB. Elige otra imagen antes de guardar.')
            return foto
        st.image(foto, width=260, caption='Vista previa; todavía no se ha guardado.')
    return foto
